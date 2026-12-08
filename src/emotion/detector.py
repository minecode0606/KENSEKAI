from collections import Counter
from threading import Condition, Event, Lock, Thread
from time import monotonic

ROUTES = ('happy', 'sad', 'anxious')
LABELS = {'happy': '기쁨', 'sad': '슬픔', 'anxious': '불안'}
# Fear is a game proxy, not a clinical anxiety measurement.
MAPPING = {'happiness': 'happy', 'surprise': 'happy',
           'sadness': 'sad', 'contempt': 'sad',
           'fear': 'anxious', 'anger': 'anxious'}


def dominant(counts, minimum=3):
    total = sum(counts.get(k, 0) for k in ROUTES)
    if total < minimum:
        return None
    ranked = sorted(ROUTES, key=lambda k: counts.get(k, 0), reverse=True)
    return ranked[0] if counts.get(ranked[0], 0) > counts.get(ranked[1], 0) else None


class EmotionDetector:
    PREVIEW_FPS = 30
    READ_TIMEOUT = 2.5

    def __init__(self, enabled=False, camera_index=0, interval=0.10, threshold=0.30):
        self.enabled = enabled
        self.camera_index = camera_index
        self.interval = interval
        self.threshold = threshold
        self.lock = Lock()
        self.frame_ready = Condition(self.lock)
        self.stop_flag = Event()
        self.thread = None
        self.stage = Counter()
        self.total = Counter()
        self.generation = 0
        self.active = False
        self.collect_total = True
        self.status = 'loading' if enabled else 'manual'
        self.latest = None
        self.preview = None
        self.pending_frame = None
        self.error = None

    def start(self):
        if self.enabled and self.thread is None:
            self.thread = Thread(target=self._run, daemon=True)
            self.thread.start()

    def stop(self):
        self._request_stop()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=0.5)

    def _request_stop(self):
        with self.frame_ready:
            self.stop_flag.set()
            self.preview = None
            self.pending_frame = None
            self.frame_ready.notify_all()

    def pause(self):
        with self.lock:
            self.active = False
            self.generation += 1
            self.latest = None
            self.pending_frame = None

    def reset_stage(self, active=True, collect_total=True):
        with self.lock:
            self.stage.clear()
            self.active = active
            self.collect_total = collect_total
            self.latest = None
            self.pending_frame = None
            self.generation += 1

    def resume(self):
        with self.lock:
            self.active = True
            self.pending_frame = None
            self.generation += 1

    def snapshot(self, overall=False):
        with self.lock:
            return dict(self.total if overall else self.stage)

    def preview_frame(self):
        with self.lock:
            return self.preview

    def latest_result(self):
        with self.lock:
            return self.latest

    def record(self, label, confidence, generation=None):
        key = MAPPING.get(str(label).lower())
        with self.lock:
            if not self.active or self.stop_flag.is_set() or (generation is not None and generation != self.generation):
                return
            self.latest = (str(label), float(confidence))
            if key and confidence >= self.threshold:
                self.stage[key] += 1
                if self.collect_total:
                    self.total[key] += 1

    def _run(self):
        cap = None
        analysis_thread = None
        try:
            import cv2
            from emotiefflib.facial_analysis import EmotiEffLibRecognizer
            # Model
            fer = EmotiEffLibRecognizer(engine='onnx', model_name='enet_b0_8_best_vgaf')
            detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            if detector.empty():
                raise RuntimeError('Face detector unavailable')
            if self.stop_flag.is_set():
                return
            # Camera
            cap = cv2.VideoCapture(self.camera_index)
            if not cap.isOpened():
                raise RuntimeError('Cannot open camera')
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, self.PREVIEW_FPS)
            self.status = 'ready'
            analysis_thread = Thread(target=self._analyze, args=(cv2, detector, fer), daemon=True)
            analysis_thread.start()
            last_frame_at = monotonic()
            frame_interval = 1 / self.PREVIEW_FPS
            while not self.stop_flag.is_set():
                started = monotonic()
                with self.lock:
                    generation = self.generation
                ret, frame = cap.read()
                if not ret:
                    if monotonic() - last_frame_at >= self.READ_TIMEOUT:
                        raise RuntimeError('Camera read failed')
                else:
                    last_frame_at = monotonic()
                    frame = cv2.flip(frame, 1)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    preview = (rgb.shape[1], rgb.shape[0], rgb.tobytes())
                    with self.frame_ready:
                        if self.stop_flag.is_set():
                            break
                        self.preview = preview
                        if self.active and generation == self.generation:
                            # While inference is busy, keep only the newest frame.
                            self.pending_frame = (generation, rgb)
                            self.frame_ready.notify()
                self.stop_flag.wait(max(0.0, frame_interval - (monotonic() - started)))
        except Exception as exc:
            self.error = str(exc)
            self.status = 'error'
        finally:
            self._request_stop()
            if cap is not None:
                cap.release()
            if analysis_thread is not None and analysis_thread.is_alive():
                analysis_thread.join(timeout=0.5)
            if self.status != 'error':
                self.status = 'stopped'

    def _analyze(self, cv2, detector, recognizer):
        try:
            while True:
                with self.frame_ready:
                    self.frame_ready.wait_for(lambda: self.pending_frame is not None or self.stop_flag.is_set())
                    if self.stop_flag.is_set():
                        return
                    generation, rgb = self.pending_frame
                    self.pending_frame = None

                started = monotonic()
                gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
                faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
                # Single player only; ignore multiple faces.
                if len(faces) == 1:
                    x, y, width, height = faces[0]
                    face = rgb[y:y + height, x:x + width]
                    emotions, scores = recognizer.predict_emotions(face, logits=False)
                    self.record(emotions[0], float(scores[0].max()), generation)
                else:
                    with self.lock:
                        if generation == self.generation:
                            self.latest = None
                self.stop_flag.wait(max(0.0, self.interval - (monotonic() - started)))
        except Exception as exc:
            self.error = str(exc)
            self.status = 'error'
            self._request_stop()
