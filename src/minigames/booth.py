import random
from time import monotonic
import pygame

PANEL = pygame.Rect(170, 80, 940, 560)
DONE_BUTTON = pygame.Rect(470, 480, 340, 60)
INK = (31, 43, 58)
SUB = (100, 118, 136)
GOOD = (46, 150, 96)
BAD = (196, 72, 64)


class Booth:
    DURATION = 30
    MAX_TASKS = 6
    TITLE = ''
    HELP = ''
    TIMERS = ()

    def __init__(self, route):
        self.route = route
        self._deadline = monotonic() + self.DURATION
        self.index = self.correct = 0
        self.combo = 0
        self.feedback = ''
        self.feedback_ok = True
        self.done = False
        self.confirm = False

    @property
    def deadline(self):
        return self._deadline

    @deadline.setter
    def deadline(self, value):
        self.shift(value - self._deadline)

    def shift(self, delta):
        self._deadline += delta
        for name in self.TIMERS:
            if getattr(self, name) is not None:
                setattr(self, name, getattr(self, name) + delta)

    @property
    def remaining(self):
        return max(0, self._deadline - monotonic())

    @property
    def score(self):
        return self.correct * 100 // self.MAX_TASKS

    def result(self, ok, message):
        self.index += 1
        self.correct += int(ok)
        self.combo = self.combo + 1 if ok else 0
        self.feedback = message + (f'  {self.combo}연속!' if ok and self.combo >= 3 else '')
        self.feedback_ok = ok

    def update(self):
        if not self.done:
            self.tick(monotonic())
        self.done = self.done or self.remaining <= 0 or self.index >= self.MAX_TASKS

    def tick(self, now):
        pass

    def handle_event(self, event):
        self.update()
        if self.done:
            if (event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)) or (
                    event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and DONE_BUTTON.collidepoint(event.pos)):
                self.confirm = True
            return
        self.on_event(event, monotonic())
        self.update()

    def on_event(self, event, now):
        pass

    def draw(self, r, mouse):
        r.shade(alpha=165)
        pygame.draw.rect(r.surface, (248, 251, 253), PANEL, border_radius=20)
        r.text(self.TITLE, (640, 122), 33, bold=True, center=True)
        if self.done:
            r.text('부스 운영 시간이 끝났습니다.', (640, 300), 40, bold=True, center=True)
            r.text('스토리 엔딩은 누적 표정 판정으로 결정됩니다.', (640, 402), 23, center=True)
            r.button(DONE_BUTTON, '스토리 계속', mouse, primary=True)
            return
        r.text(f'남은 시간 {self.remaining:.1f}초   |   {self.index}/{self.MAX_TASKS}', (245, 165), 22)
        help_image = r.font(18).render(self.HELP, True, SUB)
        r.surface.blit(help_image, help_image.get_rect(topright=(1035, 168)))
        pygame.draw.rect(r.surface, (210, 224, 235), (245, 200, 790, 9), border_radius=4)
        pygame.draw.rect(r.surface, (30, 118, 165), (245, 200, int(790 * self.remaining / self.DURATION), 9), border_radius=4)
        self.draw_game(r, mouse, monotonic())
        r.text(self.feedback, (245, 578), 21, GOOD if self.feedback_ok else BAD, True)

    def draw_game(self, r, mouse, now):
        pass


class LightBooth(Booth):
    TITLE = '게임 부스 반응 속도 게임'
    HELP = '불이 켜진 버튼을 클릭하거나 숫자 키 (1~3)'
    TIMERS = ('popped', 'next_pop')
    UP = 2.0

    def __init__(self, route):
        super().__init__(route)
        self.hole = None
        self.popped = None
        self.next_pop = monotonic() + 0.8

    def hole_rect(self, i):
        rect = pygame.Rect(0, 0, 170, 170)
        rect.center = (400 + i * 240, 400)
        return rect

    def tick(self, now):
        if self.hole is not None and now - self.popped > self.UP:
            self.hole = self.popped = None
            self.result(False, '불이 꺼져 버렸어요.')
            self.next_pop = now + 0.7
        if self.hole is None and self.next_pop is not None and now >= self.next_pop and self.index < self.MAX_TASKS:
            self.hole = random.randrange(3)
            self.popped = now
            self.next_pop = None

    def hit(self, i, now):
        if self.hole is None or i != self.hole:
            return
        self.hole = self.popped = None
        self.result(True, '딩동! 성공이에요!')
        self.next_pop = now + 0.7

    def on_event(self, event, now):
        if event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_3:
            self.hit(event.key - pygame.K_1, now)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(3):
                if self.hole_rect(i).collidepoint(event.pos):
                    self.hit(i, now)
                    break

    def draw_game(self, r, mouse, now):
        for i in range(3):
            rect = self.hole_rect(i)
            lit = self.hole == i
            pygame.draw.circle(r.surface, (205, 214, 224), (rect.centerx, rect.centery + 8), rect.w // 2)
            pygame.draw.circle(r.surface, (255, 204, 64) if lit else (232, 237, 243), rect.center, rect.w // 2)
            pygame.draw.circle(r.surface, (226, 160, 20) if lit else (190, 202, 214), rect.center, rect.w // 2, 4)
            r.text('지금!' if lit else str(i + 1), rect.center, 34 if lit else 30, INK if lit else SUB, True, center=True)
        if self.hole is not None:
            left = max(0.0, 1 - (now - self.popped) / self.UP)
            bar = pygame.Rect(440, 250, 400, 8)
            pygame.draw.rect(r.surface, (225, 230, 236), bar, border_radius=4)
            pygame.draw.rect(r.surface, GOOD if left > 0.35 else BAD, (bar.x, bar.y, int(bar.w * left), bar.h), border_radius=4)


class PhotoBooth(Booth):
    TITLE = '포토 부스 사진 촬영'
    HELP = '표시가 초록 구간에 왔을 때 Space 또는 셔터'
    POSES = ['브이!', '하트!', '점프!', '어깨동무!', '김치~']
    TIMERS = ('started', 'shot_at')
    BAR = pygame.Rect(300, 452, 680, 24)
    SHUTTER = pygame.Rect(540, 494, 200, 54)
    VIEW = pygame.Rect(300, 228, 680, 206)

    def __init__(self, route):
        super().__init__(route)
        self.shot_at = None
        self.frozen = 0.0
        self.new_shot(monotonic())

    def new_shot(self, now):
        self.started = now
        width = 0.3
        self.zone = (random.uniform(0.1, 0.9 - width), width)
        self.speed = 0.55
        self.pose = random.choice(self.POSES)

    def marker(self, now):
        phase = ((now - self.started) * self.speed) % 2
        return phase if phase < 1 else 2 - phase

    def shoot(self, now):
        if self.shot_at is not None:
            return
        start, width = self.zone
        ok = start <= self.marker(now) <= start + width
        self.result(ok, '최고의 순간을 담았어요!' if ok else '눈을 감은 사진이 찍혔어요.')
        self.shot_at = now
        self.frozen = self.marker(now)

    def tick(self, now):
        if self.shot_at is not None and now - self.shot_at > 0.55:
            self.shot_at = None
            self.new_shot(now)

    def on_event(self, event, now):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_1):
            self.shoot(now)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and (
                self.SHUTTER.collidepoint(event.pos) or self.VIEW.collidepoint(event.pos)):
            self.shoot(now)

    def draw_game(self, r, mouse, now):
        pygame.draw.rect(r.surface, (44, 48, 58), self.VIEW, border_radius=10)
        r.text(self.pose, self.VIEW.center, 40, (255, 255, 255), True, center=True)
        corner = 26
        for cx, cy, dx, dy in ((0, 0, 1, 1), (1, 0, -1, 1), (0, 1, 1, -1), (1, 1, -1, -1)):
            x = self.VIEW.x + 12 + cx * (self.VIEW.w - 24)
            y = self.VIEW.y + 12 + cy * (self.VIEW.h - 24)
            pygame.draw.line(r.surface, (255, 255, 255), (x, y), (x + dx * corner, y), 3)
            pygame.draw.line(r.surface, (255, 255, 255), (x, y), (x, y + dy * corner), 3)
        if self.shot_at is not None and now - self.shot_at < 0.18:
            flash = pygame.Surface(self.VIEW.size, pygame.SRCALPHA)
            flash.fill((255, 255, 255, 200))
            r.surface.blit(flash, self.VIEW.topleft)
        pygame.draw.rect(r.surface, (225, 230, 236), self.BAR, border_radius=8)
        start, width = self.zone
        zone = pygame.Rect(self.BAR.x + int(self.BAR.w * start), self.BAR.y, int(self.BAR.w * width), self.BAR.h)
        pygame.draw.rect(r.surface, (150, 214, 170), zone, border_radius=8)
        value = self.frozen if self.shot_at is not None else self.marker(now)
        x = self.BAR.x + int(self.BAR.w * value)
        pygame.draw.rect(r.surface, INK, (x - 3, self.BAR.y - 6, 6, self.BAR.h + 12), border_radius=3)
        r.button(self.SHUTTER, '셔터 (Space)', mouse, primary=True)


class GradingBooth(Booth):
    TITLE = '대체 문제지 채점'
    HELP = '맞으면 O (1), 틀리면 X (2)'
    O_BUTTON = pygame.Rect(390, 470, 230, 64)
    X_BUTTON = pygame.Rect(660, 470, 230, 64)

    def __init__(self, route):
        super().__init__(route)
        self.sheets = []
        for _ in range(self.MAX_TASKS):
            a, b = random.randint(1, 9), random.randint(1, 9)
            right = random.random() < 0.5
            answer = a + b if right else a + b + random.choice((-2, -1, 1, 2))
            self.sheets.append((f'{a} + {b} = {answer}', right))

    def grade(self, mark):
        if self.index >= self.MAX_TASKS:
            return
        right = self.sheets[self.index][1]
        if mark == right:
            self.result(True, '정확하게 채점했어요!')
        else:
            self.result(False, '채점이 틀렸어요. 침착하게!')

    def on_event(self, event, now):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_1, pygame.K_o, pygame.K_LEFT):
                self.grade(True)
            elif event.key in (pygame.K_2, pygame.K_x, pygame.K_RIGHT):
                self.grade(False)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.O_BUTTON.collidepoint(event.pos):
                self.grade(True)
            elif self.X_BUTTON.collidepoint(event.pos):
                self.grade(False)

    def draw_game(self, r, mouse, now):
        paper = pygame.Rect(440, 230, 400, 215)
        pygame.draw.rect(r.surface, (255, 253, 244), paper, border_radius=6)
        pygame.draw.rect(r.surface, (210, 200, 170), paper, 2, border_radius=6)
        r.text(f'퍼즐 문제지  {min(self.index + 1, self.MAX_TASKS)}번', (paper.x + 22, paper.y + 16), 19, SUB, True)
        for y in range(paper.y + 60, paper.bottom - 10, 30):
            pygame.draw.line(r.surface, (232, 226, 206), (paper.x + 16, y), (paper.right - 16, y))
        if self.index < self.MAX_TASKS:
            r.text(self.sheets[self.index][0], (paper.centerx, paper.centery + 18), 44, INK, True, center=True)
        r.button(self.O_BUTTON, 'O  맞음 (1)', mouse, primary=True)
        r.button(self.X_BUTTON, 'X  틀림 (2)', mouse)


GAMES = {'happy': LightBooth, 'sad': PhotoBooth, 'anxious': GradingBooth}


def BoothGame(route):
    return GAMES.get(route, LightBooth)(route)
