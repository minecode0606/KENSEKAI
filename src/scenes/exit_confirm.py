from time import monotonic
import pygame


class ExitConfirm:
    PANEL = pygame.Rect(390, 245, 500, 230)
    YES = pygame.Rect(430, 390, 200, 56)
    NO = pygame.Rect(650, 390, 200, 56)

    def __init__(self, app):
        self.app = app
        self.opened_at = None

    @property
    def open(self):
        return self.opened_at is not None

    def show(self):
        if not self.open:
            self.opened_at = monotonic()

    def close(self):
        paused = monotonic() - self.opened_at if self.open else 0.0
        self.opened_at = None
        return paused

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_y, pygame.K_RETURN, pygame.K_KP_ENTER):
                return 'yes'
            if event.key in (pygame.K_n, pygame.K_ESCAPE):
                return 'no'
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.YES.collidepoint(event.pos):
                return 'yes'
            if self.NO.collidepoint(event.pos):
                return 'no'
        return None

    def draw(self, r, mouse):
        r.shade(alpha=170)
        pygame.draw.rect(r.surface, (248, 251, 253), self.PANEL, border_radius=18)
        r.text('타이틀로 돌아갈까요?', (self.PANEL.centerx, 300), 30, (29, 54, 75), True, center=True)
        r.text('지금까지의 진행은 저장되지 않습니다.', (self.PANEL.centerx, 345), 20, (112, 133, 151), center=True)
        r.button(self.YES, '돌아가기 (Y)', mouse, primary=True)
        r.button(self.NO, '계속하기 (N)', mouse)