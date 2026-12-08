 import random
from time import monotonic
import pygame

TASKS = {
    'happy': [('새 참가자가 도착했습니다!', 0), ('미니게임을 진행해 주세요!', 1), ('성공한 참가자에게 상품을 주세요!', 2)],
    'sad': [('새 방문객을 안내해 주세요!', 0), ('사진 촬영을 도와주세요!', 1), ('편지지와 소품을 보충해 주세요!', 2)],
    'anxious': [('대기 줄을 정리해 주세요!', 0), ('퍼즐 게임을 진행해 주세요!', 1), ('상품을 지급해 주세요!', 2), ('프로그램 오류! 대체 문제지를 사용하세요!', 3)],
}
BUTTONS = {
    'happy': ['참가자 안내', '게임 진행', '상품 지급'],
    'sad': ['방문객 안내', '사진 촬영 보조', '편지지 및 소품 관리'],
    'anxious': ['방문객 안내', '게임 진행', '상품 지급', '대체 게임 실행'],
}


class BoothGame:
    DURATION = 25
    MAX_TASKS = 10

    def __init__(self, route):
        self.route = route
        self.labels = BUTTONS[route]
        self.tasks = random.choices(TASKS[route], k=self.MAX_TASKS)
        self.rects = [pygame.Rect(245, 270 + i*67, 790, 55) for i in range(len(self.labels))]
        self.deadline = monotonic() + self.DURATION
        self.index = self.correct = 0
        self.feedback = ''
        self.done = False
        self.confirm = False

    @property
    def remaining(self):
        return max(0, self.deadline - monotonic())

    @property
    def score(self):
        return self.correct * 100 // self.MAX_TASKS

    def update(self):
        self.done = self.done or self.remaining <= 0 or self.index >= len(self.tasks)

    def choose(self, i):
        self.update()
        if self.done or not 0 <= i < len(self.labels):
            return
        correct = self.tasks[self.index][1] == i
        self.correct += int(correct)
        self.feedback = '정확합니다!' if correct else '다음 요청에 집중해 주세요.'
        self.index += 1
        self.update()

    def handle_event(self, event):
        self.update()
        if self.done:
            if (event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)) or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and pygame.Rect(470, 480, 340, 60).collidepoint(event.pos)):
                self.confirm = True
            return
        if event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_4:
            self.choose(event.key - pygame.K_1)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    self.choose(i)
                    break

    def draw(self, r, mouse):
        r.shade(alpha=165)
        pygame.draw.rect(r.surface, (248, 251, 253), (170, 80, 940, 560), border_radius=20)
        r.text('환원제 부스 운영 미니게임', (640, 125), 35, bold=True, center=True)
        if self.done:
            r.text(f'운영 점수  {self.score} / 100', (640, 263), 45, bold=True, center=True)
            r.text(f'정확한 대응 {self.correct} / {self.MAX_TASKS}회', (640, 339), 27, center=True)
            r.text('스토리 엔딩은 누적 표정 판정으로 결정됩니다.', (640, 402), 23, center=True)
            r.button((470, 480, 340, 60), '스토리 계속', mouse, primary=True)
            return
        r.text(f'남은 시간 {self.remaining:.1f}초   |   요청 {self.index+1}/{self.MAX_TASKS}   |   점수 {self.score}', (245, 177), 23)
        pygame.draw.rect(r.surface, (210, 224, 235), (245, 214, 790, 9), border_radius=4)
        pygame.draw.rect(r.surface, (30, 118, 165), (245, 214, int(790*self.remaining/self.DURATION), 9), border_radius=4)
        r.text(self.tasks[self.index][0], (640, 247), 25, bold=True, center=True)
        for i, rect in enumerate(self.rects):
            r.button(rect, f'{i+1}. {self.labels[i]}', mouse)
        r.text(self.feedback or '요청에 맞는 행동을 선택하세요.', (245, 570), 21)
