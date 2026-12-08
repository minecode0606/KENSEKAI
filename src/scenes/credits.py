  import pygame
from emotion.detector import LABELS

TITLES = {'happy': '우리의 가장 빛나는 순간', 'sad': '끝나지 않았으면 하는 이야기', 'anxious': '완벽하지 못했던 하루'}
NAMES = {'han_seo_yoon': '한서윤', 'jung_so_eun': '정소은', 'yoon_ha_ram': '윤하람', 'namgung_rin': '남궁린', 'park_ji_an': '박지안', 'moon_ga_eul': '문가을'}


class CreditsScene:
    HOME = pygame.Rect(480, 600, 320, 58)

    def __init__(self, app):
        self.app = app
        self.elapsed = 0

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
            self.app.change_scene('title')
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.HOME.collidepoint(event.pos):
            self.app.change_scene('title')

    def update(self, dt):
        self.elapsed += dt

    def draw(self, r, mouse):
        state = self.app.state
        r.surface.fill((14, 23, 38))
        white = (245, 249, 255)
        pale = (170, 202, 227)
        r.text('THE END', (640, 75), 27, pale, True, center=True)
        r.text(TITLES[state['final_emotion']], (640, 135), 44, white, True, center=True)
        route = '  →  '.join(LABELS[state[k]] for k in ('campus_tour_emotion','festival_emotion','final_emotion'))
        r.text(route, (640, 201), 24, pale, center=True)
        if state.get('selected_character'):
            r.text('고백 엔딩 · ' + NAMES[state['selected_character']], (640, 248), 26, white, center=True)
        r.text(f"입학시험 {state['exam_score']}점   |   부스 운영 {state['booth_score']}점", (640, 305), 25, white, center=True)
        r.text('KENTECH VISUAL NOVEL', (640, 390), 28, white, True, center=True)
        r.text('Story & Characters  ·  KENTECH 캠퍼스 스토리', (640, 435), 22, pale, center=True)
        r.text('Emotion Recognition  ·  EmotiEffLib / OpenCV', (640, 471), 22, pale, center=True)
        r.text('플레이해 주셔서 감사합니다.', (640, 540), 28, white, center=True)
        r.button(self.HOME, '타이틀로 돌아가기', mouse, primary=True)
