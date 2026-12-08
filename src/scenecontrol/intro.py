import pygame, os
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONT = os.path.join(BASE, "assets", "fonts", "malgun.ttf")

class Intro:
    def __init__(self, controller):
        self.controller = controller
        self.font = pygame.font.Font(FONT, 48)
        self.step = "title"
        self.name = ""

    def event(self, e):
        if self.step == "title" and e.type == pygame.MOUSEBUTTONDOWN:
            self.step = "name"
        elif self.step == "name" and e.type == pygame.KEYDOWN:
            if e.key == pygame.K_RETURN and self.name:
                self.controller.player_name = self.name
                self.step = "dialogue"
            elif e.key == pygame.K_BACKSPACE:
                self.name = self.name[-1]
        elif self.step == "name" and e.type == pygame.TEXTINPUT:
            self.name += e.text

    def draw(self, screen):
        screen.fill((20, 30, 60))
        if self.step == "title":
            text = "클릭해서 시작"
        elif self.step == "name":
            text = "이름: " + self.name
        else:
            text = f"{self.name}, KENTECH에 온 걸 환영해!"
        screen.blit(self.font.render(text, True, (255, 255, 255)), (100, 320))