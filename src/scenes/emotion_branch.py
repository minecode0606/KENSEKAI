import pygame

from emotion.detector import LABELS, MAPPING, ROUTES, dominant
from scenes.exit_confirm import ExitConfirm


class EmotionBranchScene:
    USE = pygame.Rect(725, 402, 410, 55)
    RETAKE = pygame.Rect(725, 470, 410, 55)
    ORIGINAL = pygame.Rect(725, 538, 410, 48)
    OPTIONS = [pygame.Rect(725, 474 + i * 52, 410, 46) for i in range(3)]
    RETAKE_SECONDS = 5
    TITLES = {'campus_tour_emotion': '캠퍼스 투어', 'festival_emotion': '환원제', 'final_emotion': '최종 엔딩'}
    COLORS = {'happy': (220, 143, 47), 'sad': (78, 135, 193), 'anxious': (143, 113, 184)}

    def __init__(self, app, key, destination, counts, route):
        self.app, self.key, self.destination = app, key, destination
        self.counts, self.route = dict(counts), route
        self.measuring = False
        self.elapsed = 0.0
        self.retake_counts = None
        self.retake_route = None
        self.exit_confirm = ExitConfirm(app)

    def choose(self, route, source):
        if source == 'remeasure':
            self.app.state['emotion_counts'][self.key] = dict(self.retake_counts)
        self.app.set_route(self.key, self.destination, route, source)

    @property
    def can_retake(self):
        detector = self.app.detector
        return detector.enabled and detector.status not in ('error', 'stopped')

    def start_retake(self):
        if self.can_retake:
            self.app.detector.reset_stage(active=True, collect_total=False)
            self.measuring = True
            self.elapsed = 0.0
            self.retake_counts = self.retake_route = None

    def handle_event(self, event):
        if self.exit_confirm.open:
            answer = self.exit_confirm.handle_event(event)
            if answer == 'yes':
                self.app.change_scene('title')
            elif answer == 'no':
                self.exit_confirm.close()
                if self.measuring:
                    self.app.detector.resume()
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.measuring:
                self.app.detector.pause()
            self.exit_confirm.show()
            return
        if self.measuring:
            return
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE) and (self.retake_route or self.route):
                self.choose(self.retake_route or self.route, 'remeasure' if self.retake_route else 'camera')
            elif event.key == pygame.K_r:
                self.start_retake()
            elif not (self.retake_route or self.route) and pygame.K_1 <= event.key <= pygame.K_3:
                self.choose(ROUTES[event.key - pygame.K_1], 'manual')
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            selected = self.retake_route or self.route
            if selected and self.USE.collidepoint(event.pos):
                self.choose(selected, 'remeasure' if self.retake_route else 'camera')
            elif selected and self.RETAKE.collidepoint(event.pos):
                self.start_retake()
            elif self.retake_route and self.route and self.ORIGINAL.collidepoint(event.pos):
                self.choose(self.route, 'camera')
            elif not selected:
                for route, rect in zip(ROUTES, self.OPTIONS):
                    if rect.collidepoint(event.pos):
                        self.choose(route, 'manual')
                        return
                if self.USE.collidepoint(event.pos):
                    self.start_retake()

    def update(self, dt):
        if self.exit_confirm.open:
            return
        detector = self.app.detector
        if not detector.enabled:
            self.measuring = False
            self.route = self.retake_route = None
        elif self.measuring:
            if detector.status in ('error', 'stopped'):
                detector.pause()
                self.measuring = False
            elif detector.status == 'ready':
                self.elapsed += dt
                if self.elapsed >= self.RETAKE_SECONDS:
                    detector.pause()
                    self.retake_counts = detector.snapshot()
                    self.retake_route = dominant(self.retake_counts)
                    self.measuring = False

    def draw(self, r, mouse):
        ending = self.destination == 'ending'
        r.background('assets/background/schoolfront.jpeg')
        r.shade(alpha=205)
        pygame.draw.rect(r.surface, (247, 250, 253), (70, 54, 1140, 612), border_radius=24)
        r.text('YOUR STORY, YOUR MOMENT', (112, 91), 18, (83, 144, 174), True)
        r.text(self.TITLES[self.key] + ' · 감정 분기', (110, 125), 38, (29, 54, 75), True)
        r.text('측정한 감정을 확인하고 다음 이야기를 선택해요', (112, 181), 21, (102, 124, 141))
        frame_rect = pygame.Rect(110, 237, 540, 360)
        pygame.draw.rect(r.surface, (28, 42, 56), frame_rect, border_radius=16)
        detector = self.app.detector
        show_preview = ending or self.measuring
        preview = None
        if show_preview and detector.enabled and detector.status == 'ready':
            preview = detector.preview_frame()
        if preview:
            width, height, pixels = preview
            image = pygame.image.frombytes(pixels, (width, height), 'RGB')
            target = image.get_rect().fit(frame_rect.inflate(-8, -8))
            target.center = frame_rect.center
            r.surface.blit(pygame.transform.smoothscale(image, target.size), target)
        else:
            if not detector.enabled:
                camera_message = '카메라가 꺼져 있어요'
            elif not self.can_retake:
                camera_message = '카메라를 사용할 수 없어요'
            elif show_preview:
                camera_message = '카메라 연결 중'
            else:
                camera_message = '다시 측정할 때 카메라가 표시됩니다'
            r.text(camera_message, frame_rect.center, 21, (208, 223, 232), center=True)
        r.text('영상은 저장하거나 전송하지 않습니다', (110, 614), 17, (111, 133, 150))
        record_label = '시험·면접 누적 기록' if ending else '기존 기록'
        if ending and self.route and (self.measuring or self.retake_route):
            record_label += f'  ·  {LABELS[self.route]}'
        r.text(record_label, (725, 240), 20, (112, 133, 151), True)
        summary = '  ·  '.join(f'{LABELS[k]} {self.counts.get(k, 0)}' for k in ROUTES)
        r.text(summary, (725, 273), 20, (88, 108, 125))
        selected = self.retake_route or self.route
        if self.measuring:
            r.text('표정을 지어 주세요', (725, 328), 30, (46, 73, 93), True)
            latest = detector.latest_result()
            status = '얼굴을 한 명만 보여 주세요'
            if latest:
                label, confidence = latest
                route = MAPPING.get(label.lower())
                result = LABELS[route] if route and confidence >= detector.threshold else '집계 제외'
                status = f'{result}  ·  {label} {confidence:.0%}'
            r.text(status, (725, 383), 21, (80, 107, 125))
            remaining = max(0, self.RETAKE_SECONDS - self.elapsed)
            progress = '모델 준비 중' if detector.status == 'loading' else f'측정 중 {remaining:.1f}초'
            r.text(progress, (725, 425), 21, (80, 107, 125))
        elif selected:
            source = '누적 감정' if ending else '측정된 감정'
            if self.retake_route:
                source = '새로 측정한 감정'
            r.text(f'{source}  ·  {LABELS[selected]}', (725, 327), 31, self.COLORS[selected], True)
            if self.retake_counts is not None and not self.retake_route:
                r.text('재측정 결과가 부족해 기존 결과를 표시합니다.', (725, 375), 17, (150, 90, 75))
            use_label = '이 감정으로 엔딩 보기' if ending else '이 감정으로 계속하기'
            r.button(self.USE, use_label, mouse, primary=True)
            r.button(self.RETAKE, '다시 표정 측정하기  (R)', mouse, enabled=self.can_retake)
            if self.retake_route and self.route:
                label = LABELS[self.route]
                original = f'누적 감정으로 엔딩 보기 ({label})' if ending else f'기존 감정 {label}으로 계속'
                r.button(self.ORIGINAL, original, mouse)
        else:
            r.text('측정 결과가 부족합니다', (725, 327), 28, (46, 73, 93), True)
            help_text = '다시 측정하거나 직접 선택해 주세요.' if self.can_retake else '원하는 감정을 직접 선택해 주세요.'
            r.text(help_text, (725, 367), 19, (102, 124, 141))
            if self.can_retake:
                r.button(self.USE, '다시 표정 측정하기  (R)', mouse, primary=True)
            for i, (route, rect) in enumerate(zip(ROUTES, self.OPTIONS)):
                r.button(rect, f'{i+1}. {LABELS[route]}', mouse)
        r.text('ESC 타이틀로  ·  F8 카메라 끄기', (860, 621), 17, (112, 133, 151))
        if self.exit_confirm.open:
            self.exit_confirm.draw(r, mouse)
