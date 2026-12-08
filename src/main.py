import pygame
from scenecontrol.controller import Controller
from scenecontrol.intro import Intro

pygame.init()
screen = pygame.display.set_mode((1280, 720))
clock = pygame.time.Clock()
ctrl = Controller()
ctrl.change(Intro(ctrl))

running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False
        ctrl.scene.event(e)
    ctrl.scene.draw(screen)
    pygame.display.flip()
    clock.tick(60)
pygame.quit()