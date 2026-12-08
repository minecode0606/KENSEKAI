import pygame
from config import HEIGHT, WIDTH


class TitleScene:
    CAMERA = pygame.Rect(76, 411, 470, 60)
    MANUAL = pygame.Rect(76, 484, 470, 56)
    QUIT = pygame.Rect(76, 562, 174, 46)
    PORTRAIT = 'assets/character/han_seo_yoon/greeting.png'

    def __init__(self, app):
        self.app = app
        ramp = pygame.Surface((WIDTH, 1), pygame.SRCALPHA)
        for x in range(WIDTH):
            fade = min(1, max(0, (x - 500) / 560))
            ramp.set_at((x, 0), (10, 23, 41, round(231 - 157 * fade)))
        self.scrim = pygame.transform.scale(ramp, (WIDTH, HEIGHT))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                self.app.new_game(camera=True)
            elif event.key in (pygame.K_2, pygame.K_RETURN, pygame.K_SPACE):
                self.app.new_game(camera=False)
            elif event.key == pygame.K_ESCAPE:
                self.app.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.CAMERA.collidepoint(event.pos):
                self.app.new_game(camera=True)
            elif self.MANUAL.collidepoint(event.pos):
                self.app.new_game(camera=False)
            elif self.QUIT.collidepoint(event.pos):
                self.app.running = False

    def update(self, dt):
        pass

    @staticmethod
    def draw_action(r, rect, label, shortcut, mouse, primary=False):
        hover = rect.collidepoint(mouse)
        if primary:
            fill = (166, 232, 246) if hover else (126, 212, 234)
            border, ink, key_fill = (173, 232, 247), (14, 41, 58), (191, 238, 248)
        else:
            fill = (38, 67, 91) if hover else (24, 45, 65)
            border, ink, key_fill = (90, 127, 149), (236, 245, 250), (41, 65, 87)
        pygame.draw.rect(r.surface, fill, rect, border_radius=12)
        pygame.draw.rect(r.surface, border, rect, width=1, border_radius=12)

        key_width = r.font(15, True).size(shortcut)[0] + 20
        key = pygame.Rect(rect.right - key_width - 12, rect.centery - 13, key_width, 26)
        pygame.draw.rect(r.surface, key_fill, key, border_radius=7)
        r.text(shortcut, key.center, 15, ink, True, center=True)
        label_top = rect.centery - r.font(22, True).get_height() // 2
        r.text(label, (rect.x + 18, label_top), 22, ink, True)

    def draw(self, r, mouse):
        r.background('assets/background/schoolfront.jpeg')
        r.surface.blit(self.scrim, (0, 0))
        portrait = r.image(self.PORTRAIT)
        height = HEIGHT - 25
        width = round(portrait.get_width() * height / portrait.get_height())
        portrait = r.image(self.PORTRAIT, (width, height))
        r.surface.blit(portrait, portrait.get_rect(midbottom=(WIDTH - 311, HEIGHT)))

        ice = (155, 222, 241)
        white = (247, 250, 253)
        r.text('KENSEKAI', (76, 64), 26, ice, True)
        r.text('어쩌다 켄텍에 입학했는데', (73, 122), 47, white, True)
        r.text('연구도 대외활동도', (73, 184), 56, ice, True)
        r.text('만렙을 찍어버린 건에 대하여', (73, 257), 47, white, True)
        r.text('~엣, 연애까지도?!?!~', (76, 333), 31, (255, 204, 162), True)

        self.draw_action(r, self.CAMERA, '카메라 사용에 동의하고 시작', '1', mouse, primary=True)
        self.draw_action(r, self.MANUAL, '직접 선택 모드', '2 / Enter', mouse)
        self.draw_action(r, self.QUIT, '게임 종료', 'Esc', mouse)
