import pygame
from config import ASSETS
 
SOUND = ASSETS / 'sound'
 
SFX_TEXT = {
    '찰칵!': 'shutter',
    '짝!': 'highfive',
    '삐삐삐!': 'beep',
    '오류가 발생했습니다.': 'error',
    '정답입니다.': 'correct',
    '동아리연합회에 합격했습니다!': 'fanfare',
    '부스 운영 결과 — 성공': 'fanfare',
    '부스 운영 결과 — 실패': 'wrong',
    '답변 시간이 종료되었습니다.': 'wrong',
    '메시지를 전송했습니다.': 'notify',
}
SFX_PART = {
    '알림이 도착했습니다': 'notify',
    '연락처를 획득했습니다': 'notify',
    '채팅방에 초대되었습니다': 'notify',
}
SFX_MAXTIME = {'shutter': 600}
BGM_START = {'band_song': 17.0}
 
 
def bgm_for(script, node_id):
    name = script.removesuffix('.json')
    if name == 'welcome':
        return 'exam' if 26 <= node_id <= 34 else 'title'
    if name.startswith('campus_tour_'):
        if name == 'campus_tour_happy' and 128 <= node_id <= 130:
            return 'band_song'
        return 'tour_' + name.removeprefix('campus_tour_')
    if name == 'club_interview':
        return 'title' if node_id >= 880 else 'interview'
    if name.startswith('festival_'):
        return 'tour_' + name.removeprefix('festival_')
    if name.startswith('ending_'):
        return 'end_' + name.removeprefix('ending_')
    return None
 
 
def sfx_for(text):
    if text in SFX_TEXT:
        return SFX_TEXT[text]
    for part, name in SFX_PART.items():
        if part in text:
            return name
    return None
 
 
class Sound:
    BGM_VOLUME = 0.45
    SFX_VOLUME = 0.8
 
    def __init__(self):
        self.enabled = True
        self.current = None
        self.cache = {}
        self.tick_channel = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error as error:
            print('Sound disabled:', error)
            self.enabled = False
 
    def bgm(self, name):
        if not self.enabled or not name or name == self.current:
            return
        path = SOUND / 'bgm' / f'{name}.mp3'
        if not path.exists():
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(self.BGM_VOLUME)
            start = BGM_START.get(name, 0)
            pygame.mixer.music.play(-1, start=start, fade_ms=0 if start else 800)
            self.current = name
        except pygame.error as error:
            print('BGM error:', error)
 
    def load(self, name):
        if name not in self.cache:
            path = SOUND / 'sfx' / f'{name}.mp3'
            sound = None
            if path.exists():
                try:
                    sound = pygame.mixer.Sound(str(path))
                    sound.set_volume(self.SFX_VOLUME)
                except pygame.error as error:
                    print('SFX error:', error)
            self.cache[name] = sound
        return self.cache[name]

    def sfx(self, name, loops=0):
        if not self.enabled or not name:
            return None
        sound = self.load(name)
        if not sound:
            return None
        return sound.play(loops=loops, maxtime = SFX_MAXTIME.get(name, 0))
 
    def start_tick(self):
        if self.tick_channel is None:
            self.tick_channel = self.sfx('tick', loops=-1)
 
    def stop_tick(self):
        if self.tick_channel is not None:
            self.tick_channel.stop()
            self.tick_channel = None
 
    def on_node(self, script, node, forward=True):
        try:
            node_id = int(node['ID'])
        except (KeyError, ValueError):
            return
        self.bgm(bgm_for(script, node_id))
        if node.get('time_limit'):
            self.start_tick()
        else:
            self.stop_tick()
        if forward:
            self.sfx(sfx_for(node.get('text', '')))
 
 
class SceneWatcher:
    def __init__(self, sound):
        self.sound = sound
        self.scene = None
        self.node_id = None
        self.history = 0
        self.minigame = None
        self.answered = 0
        self.correct = 0
 
    def update(self, scene):
        story = getattr(scene, 'story', None)
        if story is None:
            self.scene = scene
            self.sound.stop_tick()
            return
        if scene is not self.scene:
            self.scene = scene
            self.node_id = None
            self.history = 0
        if story.current_id != self.node_id:
            forward = self.node_id is None or len(story.history) >= self.history
            self.node_id = story.current_id
            self.sound.on_node(scene.script, story.current, forward)
        self.history = len(story.history)
        self.watch_minigame(getattr(scene, 'minigame', None))
 
    def watch_minigame(self, game):
        if game is not self.minigame:
            self.minigame = game
            self.answered = self.correct = 0
        if game is None:
            return
        if game.index > self.answered:
            self.sound.sfx('correct' if game.correct > self.correct else 'wrong')
            self.answered, self.correct = game.index, game.correct
 