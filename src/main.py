import argparse
import pygame
from config import WIDTH, HEIGHT, FPS, GAME_TITLE
from engine.renderer import Renderer
from engine.sound import Sound, SceneWatcher
from emotion.detector import EmotionDetector, dominant
from scenes.emotion_branch import EmotionBranchScene
from scenes.title import TitleScene
from scenes.welcome import WelcomeScene
from scenes.campus_tour import CampusTourScene
from scenes.club_interview import ClubInterviewScene
from scenes.festival import FestivalScene
from scenes.ending import EndingScene
from scenes.credits import CreditsScene

BOOTH_PASS = 6
 
class Game:
    def __init__(self, camera_index=0):
        pygame.init()
        self.window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption(GAME_TITLE)
        self.clock = pygame.time.Clock()
        self.renderer = Renderer()
        self.sound = Sound()
        self.watcher = SceneWatcher(self.sound)
        self.running = True
        self.state = {}
        self.camera_index = camera_index
        self.detector = None
        self.show_camera = True
        # Register new scene modules here.
        self.scenes = {
            'title': TitleScene,
            'welcome': WelcomeScene,
            'campus_tour': CampusTourScene,
            'club_interview': ClubInterviewScene,
            'festival': FestivalScene,
            'ending': EndingScene,
            'credits': CreditsScene,
        }
        self.change_scene('title')
 
    def new_game(self, camera=False):
        self.stop_camera()
        self.state = {
            'exam_score': 0, 'booth_score': 0, 'booth_correct': 0,
            'campus_tour_emotion': None, 'festival_emotion': None,
            'final_emotion': None, 'selected_character': None,
            'route_sources': {}, 'emotion_counts': {},
        }
        self.detector = EmotionDetector(enabled=camera, camera_index=self.camera_index)
        self.detector.start()
        self.change_scene('welcome')
 
    def stop_camera(self):
        if self.detector:
            self.detector.stop()
            self.detector = None
 
    def change_scene(self, name):
        if name in ('title', 'credits'):
            self.stop_camera()
        self.scene_name = name
        self.scene = self.scenes[name](self)
        if name == 'title':
            self.sound.bgm('title')
 
    def select_route(self, key, destination, overall=False):
        self.detector.pause()
        counts = self.detector.snapshot(overall=overall)
        self.state['emotion_counts'][key] = counts
        route = dominant(counts) if self.detector.enabled else None
        self.scene_name = 'emotion_branch'
        self.scene = EmotionBranchScene(self, key, destination, counts, route)
 
    def set_route(self, key, destination, route, source):
        if key == 'final_emotion' and route == 'anxious' and self.state.get('booth_correct', 0) >= BOOTH_PASS:
            route = 'happy'
        self.state[key] = route
        self.state['route_sources'][key] = source
        if destination == 'ending':
            self.stop_camera()
        else:
            self.detector.reset_stage(active=False)
        self.change_scene(destination)
 
    def on_story_complete(self, name):
        # The three checkpoints are independent from the exam and booth scores.
        if name == 'welcome':
            self.select_route('campus_tour_emotion', 'campus_tour')
        elif name == 'campus_tour':
            # Second checkpoint uses interview samples only. Overall counts persist.
            self.detector.reset_stage(active=False)
            self.change_scene('club_interview')
        elif name == 'club_interview':
            self.select_route('festival_emotion', 'festival')
        elif name == 'festival':
            self.select_route('final_emotion', 'ending', overall=True)
        elif name == 'ending':
            self.change_scene('credits')
        else:
            raise ValueError(f'Unknown completion: {name}')
        # Add future transitions here.
 
    def draw_camera_status(self, r):
        detector = self.detector
        if detector is None or not detector.active:
            return
        r.shade((965, 75, 275, 35), alpha=200)
        pygame.draw.rect(r.surface, (235, 244, 250), (976, 84, 16, 16), 2)
        if self.show_camera:
            pygame.draw.line(r.surface, (115, 218, 180), (979, 91), (983, 96), 2)
            pygame.draw.line(r.surface, (115, 218, 180), (983, 96), (990, 86), 2)
        r.text('카메라 표시', (1000, 82), 18, (235, 244, 250))
        if detector.error:
            # Technical error in terminal; keep in-game notice short.
            if getattr(self, '_last_camera_error', None) != detector.error:
                self._last_camera_error = detector.error
                print('Emotion detector:', detector.error)
        if self.show_camera:
            r.shade((965, 110, 275, 230), alpha=210)
            preview = detector.preview_frame() if detector.enabled else None
            if preview:
                width, height, pixels = preview
                image = pygame.image.frombytes(pixels, (width, height), 'RGB')
                image = pygame.transform.smoothscale(image, (216, 162))
                r.surface.blit(image, (995, 116))
            else:
                status = {'loading': '모델 준비 중', 'error': '카메라 오류', 'manual': '직접 선택 모드'}.get(detector.status, '카메라 대기 중')
                r.text(status, (1102, 185), 18, (230, 242, 252), center=True)
            latest = detector.latest_result()
            text = f'{latest[0]}  {latest[1]:.0%}' if latest else '얼굴을 한 명만 보여 주세요'
            r.text(text, (978, 286), 17, (230, 242, 252))
            r.text(f'유효 표본 {sum(detector.snapshot().values())}회 · F8 끄기', (978, 313), 16, (230, 242, 252))
 
    def disable_camera(self):
        if self.detector and self.detector.enabled:
            old = self.detector
            old.pause()
            old.stop()
            # Explicit opt-out: do not reuse earlier samples for future routing.
            self.detector = EmotionDetector(enabled=False)
            if isinstance(self.scene, EmotionBranchScene):
                self.scene.route = None
                self.scene.retake_route = None
                self.scene.measuring = False
 
    def viewport(self):
        w, h = self.window.get_size()
        scale = min(w/WIDTH, h/HEIGHT)
        sw, sh = max(1,round(WIDTH*scale)), max(1,round(HEIGHT*scale))
        return pygame.Rect((w-sw)//2,(h-sh)//2,sw,sh)
 
    def logical_pos(self, pos):
        rect = self.viewport()
        return (int((pos[0]-rect.x)*WIDTH/rect.w), int((pos[1]-rect.y)*HEIGHT/rect.h))
 
    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS)/1000.0, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break
                if event.type == pygame.VIDEORESIZE:
                    self.window = pygame.display.get_surface()
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_F8:
                    self.disable_camera()
                    continue
                if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                    if event.type == pygame.MOUSEBUTTONDOWN and not self.viewport().collidepoint(event.pos):
                        continue
                    data = event.dict.copy()
                    data['pos'] = self.logical_pos(event.pos)
                    event = pygame.event.Event(event.type, data)
                previous_scene = self.scene
                self.scene.handle_event(event)
                if not self.running or previous_scene is not self.scene:
                    break
            if not self.running:
                break
            self.scene.update(dt)
            self.watcher.update(self.scene)
            self.scene.draw(self.renderer, self.logical_pos(pygame.mouse.get_pos()))
            viewport = self.viewport()
            self.window.fill((0,0,0))
            self.window.blit(pygame.transform.smoothscale(self.renderer.surface, viewport.size), viewport.topleft)
            pygame.display.flip()
 
 
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--camera', type=int, default=0, help='Camera device index')
    args = parser.parse_args()
    app = None
    try:
        app = Game(camera_index=args.camera)
        app.run()
    finally:
        if app:
            app.stop_camera()
        pygame.quit()
 
 
if __name__ == '__main__':
    main()
