import os
from pathlib import Path
from time import monotonic
import pygame
from config import ROOT, ASSETS, WIDTH, HEIGHT


class Renderer:
    CG_FADE = 0.7

    def __init__(self):
        self.surface = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.images = {}
        self.fonts = {}
        self.boxes = {}
        self.font_paths = {False: self.find_font(False), True: self.find_font(True)}
        self.cg_key = None
        self.cg_start = 0
        self.cg_from = None
        self.cg_art = {}

    @staticmethod
    def find_font(bold):
        local = 'Pretendard-Bold.otf' if bold else 'Pretendard-Regular.otf'
        candidates = [
            ASSETS / 'fonts' / local,
            ASSETS / 'font' / local,
            Path('/System/Library/Fonts/AppleSDGothicNeo.ttc'),
            Path('/System/Library/Fonts/Supplemental/AppleGothic.ttf'),
            Path('/Library/Fonts/Arial Unicode.ttf'),
            Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / local,
            Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
        ]
        for path in candidates:
            if path.is_file():
                return str(path)
        for name in ('Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans CJK KR', 'Nanum Gothic', 'NanumSquare', 'UnDotum', 'Arial Unicode MS'):
            path = pygame.font.match_font(name, bold=bold)
            if path:
                return path
        raise RuntimeError('Korean font not found. Copy your original assets/fonts folder into the project.')

    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            font = pygame.font.Font(self.font_paths[bold], size)
            if bold and self.font_paths[True] == self.font_paths[False]:
                font.set_bold(True)
            self.fonts[key] = font
        return self.fonts[key]

    def text(self, value, pos, size=26, color=(31, 43, 58), bold=False, center=False):
        image = self.font(size, bold).render(str(value), True, color)
        rect = image.get_rect(center=pos) if center else image.get_rect(topleft=pos)
        self.surface.blit(image, rect)
        return rect

    def wrap(self, value, size, max_width, bold=False):
        font = self.font(size, bold)
        lines = []
        for paragraph in value.split('\n'):
            line = ''
            for char in paragraph:
                if line and font.size(line + char)[0] > max_width:
                    lines.append(line.rstrip())
                    line = char.lstrip()
                else:
                    line += char
            lines.append(line.rstrip())
        return lines

    def paragraph(self, value, x, y, width, size=27, color=(31,43,58), gap=8, limit=None):
        # Wrap full text before revealing characters
        remaining = limit
        for line in self.wrap(value, size, width):
            shown = line if remaining is None else line[:max(0, remaining)]
            self.text(shown, (x, y), size, color)
            y += self.font(size).get_linesize() + gap
            if remaining is not None:
                remaining -= len(line)
                if remaining <= 0:
                    break

    def image(self, path, size=None):
        key = (str(path), size)
        if key not in self.images:
            source = ROOT / path
            if not source.is_file():
                raise FileNotFoundError(source)
            if size is not None:
                base = self.image(path)
                img = pygame.transform.smoothscale(base, size)
            else:
                img = pygame.image.load(str(source)).convert_alpha()
            self.images[key] = img
        return self.images[key]

    def background(self, path):
        self.surface.fill((24, 36, 48))
        if path:
            self.surface.blit(self.image(path, (WIDTH, HEIGHT)), (0, 0))

    def character(self, path, center_x=WIDTH//2):
        if not path:
            return
        img = self.image(path)
        height = 750
        width = round(img.get_width() * height / img.get_height())
        sprite = self.image(path, (width, height))
        self.surface.blit(sprite, sprite.get_rect(midtop=(center_x, 60)))

    def shade(self, rect=None, alpha=120, color=(10, 20, 34)):
        rect = pygame.Rect(rect or (0, 0, WIDTH, HEIGHT))
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        layer.fill((*color, alpha))
        self.surface.blit(layer, rect.topleft)

    def button(self, rect, label, mouse, primary=False, enabled=True):
        rect = pygame.Rect(rect)
        hover = enabled and rect.collidepoint(mouse)
        color = (30, 118, 165) if primary else (242, 248, 252)
        ink = (255,255,255) if primary else (27,54,76)
        if not enabled:
            color, ink = (199, 208, 217), (110, 123, 137)
        elif hover:
            color = (49, 151, 197) if primary else (220, 239, 250)
        pygame.draw.rect(self.surface, color, rect, border_radius=12)
        pygame.draw.rect(self.surface, (136, 184, 207), rect, width=1, border_radius=12)
        self.text(label, rect.center, 23, ink, True, center=True)
        return rect

    def dialogue(self, node, value=None, visible=None):
        if node.get('event') == 'fade_out' or node['text'].endswith('CG 출력') or self.cg_busy():
            return
        role = node['role']
        value = node['text'] if value is None else value
        system = role in ('내레이션', '시스템', '시험지', '선택지', '편지')
        path = node.get('dialogue_box')
        if not path or path == 'name_tag':
            path = 'assets/prompt/system.png' if system else 'assets/prompt/speak.png'
        system = path.endswith('system.png')
        # The provided PNGs have large transparent margins.
        if path not in self.boxes:
            image = self.image(path)
            # Crop to the visible artwork in the supplied 1672x941 images.
            y0, y1 = (300, 630) if system else (267, 660)
            y0 = round(y0 * image.get_height() / 941)
            y1 = round(y1 * image.get_height() / 941)
            cropped = image.subsurface((0,y0,image.get_width(),y1-y0)).copy()
            self.boxes[path] = pygame.transform.smoothscale(cropped, (1120, 156 if system else 178))
        panel = self.boxes[path]
        rect = panel.get_rect(midbottom=(WIDTH // 2, HEIGHT - 16))
        self.surface.blit(panel, rect)
        if not system:
            self.text(role, (rect.x + 66, rect.y + 22), 23, (23, 62, 90), True)
        else:
            self.text(role, (rect.x + 45, rect.y + 19), 18, (76, 103, 120), True)
        body_y = rect.y + (47 if system else 67)
        self.paragraph(value, rect.x + 48, body_y, rect.width - 120, 24, gap=5, limit=visible)

    def frame(self, node):
        if node.get('event') == 'fade_out' and self.cg_key in self.cg_art:
            self.surface.blit(self.cg_art[self.cg_key], (0, 0))
            return
        self.cg_key = None
        self.background(node.get('background'))
        self.character(node.get('character_figure'))
        if node.get('phone'):
            self.phone(node['phone'])

    PHONE_MESSAGE = '선배님들, 오늘 정말 죄송했습니다.'
    ALBUM = ('studentroom', 'insidestore', 'caffee', 'threedprinter', 'classroom', 'schoolfront')

    def phone(self, state):
        self.shade(alpha=120)
        body = pygame.Rect(496, 20, 288, 496)
        screen = body.inflate(-20, -20)
        pygame.draw.rect(self.surface, (24, 26, 30), body, border_radius=34)
        if state == 'off':
            pygame.draw.rect(self.surface, (8, 9, 11), screen, border_radius=24)
            return
        pygame.draw.rect(self.surface, (248, 249, 251), screen, border_radius=24)
        clip = self.surface.get_clip()
        self.surface.set_clip(screen)
        header = pygame.Rect(screen.x, screen.y, screen.w, 54)
        pygame.draw.rect(self.surface, (255, 255, 255), header)
        pygame.draw.line(self.surface, (225, 229, 235), header.bottomleft, header.bottomright)
        if state == 'album':
            self.text('사진첩', (header.x + 20, header.y + 15), 20, (30, 36, 44), True)
            size = (screen.w - 36) // 2
            for i, name in enumerate(self.ALBUM):
                x = screen.x + 12 + (i % 2) * (size + 12)
                y = header.bottom + 12 + (i // 2) * (size * 3 // 4 + 12)
                rect = pygame.Rect(x, y, size, size * 3 // 4)
                self.surface.blit(self.image(f'assets/background/{name}.jpeg', rect.size), rect)
            self.surface.set_clip(clip)
            return
        chat = pygame.Rect(screen.x, header.bottom, screen.w, screen.h - 54 - 52)
        pygame.draw.rect(self.surface, (196, 212, 228), chat)
        self.text('‹', (header.x + 14, header.y + 8), 28, (30, 36, 44))
        self.text('환원제 준비팀', (header.x + 40, header.y + 15), 20, (30, 36, 44), True)
        self.text('3', (header.x + 174, header.y + 18), 17, (120, 130, 142))
        day = pygame.Rect(0, 0, 112, 26)
        day.center = (screen.centerx, chat.y + 30)
        pygame.draw.rect(self.surface, (172, 190, 208), day, border_radius=13)
        self.text('환원제 당일', day.center, 15, (255, 255, 255), center=True)
        if state in ('sent', 'read'):
            lines = self.wrap(self.PHONE_MESSAGE, 17, 150)
            height = len(lines) * self.font(17).get_linesize() + 18
            bubble = pygame.Rect(0, 0, 176, height)
            bubble.topright = (chat.right - 14, chat.y + 64)
            pygame.draw.rect(self.surface, (255, 232, 120), bubble, border_radius=14)
            y = bubble.y + 9
            for line in lines:
                self.text(line, (bubble.x + 13, y), 17, (30, 36, 44))
                y += self.font(17).get_linesize()
            self.text('오후 9:12', (bubble.x - 64, bubble.bottom - 18), 13, (90, 104, 120))
            if state == 'sent':
                self.text('2', (bubble.x - 16, bubble.bottom - 36), 14, (226, 160, 20), True)
        bar = pygame.Rect(screen.x, chat.bottom, screen.w, 52)
        pygame.draw.rect(self.surface, (255, 255, 255), bar)
        field = pygame.Rect(bar.x + 12, bar.y + 9, bar.w - 64, 34)
        pygame.draw.rect(self.surface, (241, 243, 246), field, border_radius=17)
        if state == 'typing':
            text = self.PHONE_MESSAGE
            while self.font(15).size(text)[0] > field.w - 24:
                text = '…' + text[2:].lstrip(', ')
            self.text(text, (field.x + 12, field.y + 7), 15, (30, 36, 44))
        else:
            self.text('메시지 입력', (field.x + 12, field.y + 7), 15, (150, 158, 168))
        send = pygame.Rect(0, 0, 34, 34)
        send.midright = (bar.right - 12, bar.centery)
        pygame.draw.circle(self.surface, (255, 220, 70) if state == 'typing' else (226, 230, 236), send.center, 17)
        self.text('↑', send.center, 18, (30, 36, 44), True, center=True)
        self.surface.set_clip(clip)

    def cg_busy(self):
        return self.cg_key is not None and monotonic() - self.cg_start < self.CG_FADE * 2

    def ending_art(self, event, state, node):
        pairs = {'happy': ('han_seo_yoon','jung_so_eun'), 'sad': ('yoon_ha_ram','namgung_rin'), 'anxious': ('park_ji_an','moon_ga_eul')}
        if event == 'group_photo_cg':
            key = state['festival_emotion']
            characters = pairs[key]
            path = f'assets/cg/group_{key}.png'
        else:
            key = state['selected_character']
            characters = (key,)
            path = f'assets/cg/confession_{key}.png'
        if self.cg_key != path:
            self.cg_from = self.surface.copy()
            if path not in self.cg_art:
                self.cg_art[path] = self.make_cg(event, path, characters, node)
            self.cg_key = path
            self.cg_start = monotonic()
        elapsed = monotonic() - self.cg_start
        if elapsed < self.CG_FADE:
            self.surface.blit(self.cg_from, (0, 0))
            self.shade(alpha=int(255 * elapsed / self.CG_FADE), color=(0, 0, 0))
            return
        self.surface.blit(self.cg_art[path], (0, 0))
        if elapsed < self.CG_FADE * 2:
            self.shade(alpha=int(255 * (2 - elapsed / self.CG_FADE)), color=(0, 0, 0))

    def make_cg(self, event, path, characters, node):
        screen = self.surface
        self.surface = pygame.Surface((WIDTH, HEIGHT)).convert()
        if (ROOT / path).is_file():
            self.background(path)
        else:
            self.background(node.get('background'))
            for character, x in zip(characters, (425, 855) if len(characters)==2 else (640,)):
                self.character(f'assets/character/{character}/happy.png', center_x=x)
        art = self.surface
        self.surface = screen
        if event != 'group_photo_cg':
            return art
        photo = pygame.Surface((WIDTH, HEIGHT)).convert()
        photo.fill((0, 0, 0))
        area = pygame.Rect(0, 0, 840, 472)
        area.center = (WIDTH // 2, 286)
        pygame.draw.rect(photo, (250, 250, 247), area.inflate(28, 28), border_radius=4)
        photo.blit(pygame.transform.smoothscale(art, area.size), area)
        return photo
