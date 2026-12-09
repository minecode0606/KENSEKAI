from time import monotonic
import pygame
from config import SCRIPT, WIDTH, HEIGHT, TEXT_SPEED
from engine.story import StoryPlayer
from minigames.booth import BoothGame
from scenes.exit_confirm import ExitConfirm


class StoryScene:
    BACK = pygame.Rect(38, 18, 105, 44)
    HOME = pygame.Rect(153, 18, 120, 44)
    NEXT = pygame.Rect(1092, 18, 150, 44)
    NUMBERS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4)
    KEYPAD = (pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4)
    script = None
    questions = {}

    def __init__(self, app):
        self.app = app
        self.story = StoryPlayer(SCRIPT / self.script, state=app.state)
        self.answers = {}
        self.minigame = None
        self.fade_start = None
        self.exit_confirm = ExitConfirm(app)
        self.measuring_paused = False
        self.skip_markers()
        self.enter_node()

    @property
    def node(self):
        return self.story.current

    @property
    def text(self):
        return self.node['text'].replace('[점수]', str(self.app.state.get('exam_score', 0)))

    @property
    def question(self):
        return self.questions.get(self.story.current_id)

    @property
    def is_choice(self):
        return self.node['role'] == '선택지' and self.node.get('event') != 'conditional_branch'

    @property
    def options(self):
        return self.question[2] if self.question else self.text.splitlines() if self.is_choice else []

    @property
    def option_rects(self):
        return [pygame.Rect(190, 240 + i*88, 900, 72) for i in range(len(self.options))]

    def enter_node(self, reveal=False):
        self.reveal = len(self.text) if reveal else 0.0
        self.deadline = monotonic() + self.node['time_limit'] if self.node.get('time_limit') else None
        self.fade_start = None
        detector = self.app.detector
        node_id = int(self.story.current_id)
        measuring = ((self.script == 'welcome.json' and 27 <= node_id <= 30) or
                     (self.script == 'club_interview.json' and 692 <= node_id <= 850))
        if detector and measuring != detector.active:
            detector.resume() if measuring else detector.pause()

    @staticmethod
    def is_marker(node):
        return node['role'] == '시스템' and node['text'].startswith('[')

    def skip_markers(self):
        moved = True
        while moved and self.is_marker(self.node):
            moved = self.story.advance()
        return moved

    def move(self, choice=None, timeout=False, checkpoint=False):
        if self.story.advance(choice=choice, timeout=timeout) and self.skip_markers():
            if checkpoint:
                self.story.checkpoint()
            self.enter_node()
        else:
            self.app.on_story_complete(self.app.scene_name)

    def advance(self):
        if self.minigame or self.fade_start is not None or self.options:
            return
        if self.reveal < len(self.text):
            self.reveal = len(self.text)
            return
        event = self.node.get('event')
        if event == 'booth_minigame':
            self.minigame = BoothGame(self.app.state['festival_emotion'])
        elif event == 'fade_out':
            self.fade_start = monotonic()
        else:
            self.move()

    def choose(self, index):
        if not 0 <= index < len(self.options):
            return
        if self.deadline is not None and monotonic() >= self.deadline:
            self.move(timeout=True, checkpoint=True)
            return
        if self.question:
            self.answers[self.story.current_id] = index
            self.app.state['exam_score'] = sum(self.questions[k][4] for k, i in self.answers.items() if i == self.questions[k][3])
            self.move(checkpoint=True)
        else:
            self.move(choice=index, checkpoint=self.deadline is not None)

    def back(self):
        if self.deadline is None and self.fade_start is None and not self.minigame and self.story.back():
            while self.is_marker(self.node) and self.story.back():
                pass
            self.enter_node(reveal=True)

    def resume_after_confirm(self):
        paused = self.exit_confirm.close()
        if self.deadline is not None:
            self.deadline += paused
        if self.fade_start is not None:
            self.fade_start += paused
        if self.minigame:
            self.minigame.deadline += paused
        if self.measuring_paused:
            self.app.detector.resume()
            self.measuring_paused = False

    def ask_exit(self):
        detector = self.app.detector
        self.measuring_paused = bool(detector and detector.active)
        if self.measuring_paused:
            detector.pause()
        self.exit_confirm.show()

    def handle_event(self, event):
        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and
                self.app.detector and self.app.detector.active and
                pygame.Rect(965, 75, 275, 35).collidepoint(event.pos)):
            self.app.show_camera = not self.app.show_camera
            return
        if self.exit_confirm.open:
            answer = self.exit_confirm.handle_event(event)
            if answer == 'yes':
                self.app.change_scene('title')
            elif answer == 'no':
                self.resume_after_confirm()
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.ask_exit()
            return
        if self.fade_start is not None:
            return
        if self.minigame:
            self.minigame.handle_event(event)
            return
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_BACKSPACE):
                self.back()
            elif self.options and event.key in self.NUMBERS + self.KEYPAD:
                self.choose((self.NUMBERS if event.key in self.NUMBERS else self.KEYPAD).index(event.key))
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_RIGHT):
                self.advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.HOME.collidepoint(event.pos):
                self.ask_exit()
            elif self.BACK.collidepoint(event.pos):
                self.back()
            elif self.options:
                for i, rect in enumerate(self.option_rects):
                    if rect.collidepoint(event.pos):
                        self.choose(i)
                        break
            else:
                self.advance()

    def update(self, dt):
        if self.exit_confirm.open:
            return
        if self.minigame:
            self.minigame.update()
            if self.minigame.confirm:
                self.app.state['booth_score'] = self.minigame.score
                self.minigame = None
                self.move(checkpoint=True)
            return
        if self.fade_start is not None:
            if monotonic() - self.fade_start >= 1.5:
                self.move()
            return
        if self.deadline is not None and monotonic() >= self.deadline:
            self.move(timeout=True, checkpoint=True)
            return
        self.reveal = min(len(self.text), self.reveal + TEXT_SPEED * dt)

    def draw_options(self, r, mouse):
        r.shade(alpha=145)
        pygame.draw.rect(r.surface, (248,251,253), (140, 115, 1000, 445), border_radius=18)
        title = '입학시험 · ' + self.question[0] if self.question else '선택해 주세요'
        r.text(title, (190, 145), 29, bold=True)
        if self.question:
            r.paragraph(self.question[1], 190, 190, 900, 25)
        if self.question and self.deadline is not None:
            r.text(f'남은 시간 {max(0, self.deadline-monotonic()):.1f}초', (900, 520), 24, (180,64,58), True)
        elif self.deadline is not None:
            r.text(f'남은 시간 {max(0, self.deadline-monotonic()):.1f}초', (190, 190), 24, (180,64,58), True)
        for i, (rect, option) in enumerate(zip(self.option_rects, self.options)):
            hover = rect.collidepoint(mouse)
            pygame.draw.rect(r.surface, (220,239,250) if hover else (235,244,250), rect, border_radius=10)
            pygame.draw.rect(r.surface, (136,184,207), rect, 1, border_radius=10)
            label = f'{i+1}. {option}' if self.question else option
            lines = r.wrap(label, 23, rect.w-44)
            y = rect.centery - len(lines)*r.font(23).get_linesize()//2
            for line in lines:
                r.text(line, (rect.x+22, y), 23)
                y += r.font(23).get_linesize()
        r.text('마우스 또는 숫자 키로 선택', (190, 526), 18)

    def draw(self, r, mouse):
        event = self.node.get('event')
        if event in ('group_photo_cg', 'confession_ending_cg'):
            r.ending_art(event, self.app.state, self.node)
        else:
            r.frame(self.node)
        if self.minigame:
            self.minigame.draw(r, mouse)
            if self.exit_confirm.open:
                self.exit_confirm.draw(r, mouse)
            return
        if self.options:
            self.draw_options(r, mouse)
        else:
            r.dialogue(self.node, value=self.text, visible=int(self.reveal))
        r.button(self.BACK, '이전', mouse, enabled=bool(self.story.history) and self.deadline is None)
        r.button(self.HOME, '타이틀', mouse)
        r.button(self.NEXT, '다음', mouse, primary=True, enabled=not self.options)
        self.app.draw_camera_status(r)
        if self.fade_start is not None:
            r.shade(alpha=min(255, int((monotonic()-self.fade_start)/1.5*255)), color=(0,0,0))
 
