# -*- coding: utf-8 -*-
"""KAWEX v0.33 - Pinch Zoom + Solid Playhead
Top bar = one row. MENU opens/closes the Playlist.
The < button inside the Playlist opens/closes the hidden second panel.
ADD -> INSTRUMENT -> DRUM MACHINE / SAMPLER.

Run on Android (Pydroid 3) or desktop with Kivy installed.
UI prototype - mixer controls store channel state; no audio engine connected.
"""

import re
import time
import json
from kivy.app import App
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.core.text import Label as CoreLabel
from kivy.effects.scroll import ScrollEffect
from kivy.graphics import StencilPush, StencilUse, StencilUnUse, StencilPop, Color, Rectangle, Line, Ellipse, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.slider import Slider
from kivy.uix.widget import Widget
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.filechooser import FileChooserIconView
import os
import wave
import struct
import traceback

TRACK_DRUMS = "DRM"
TRACK_INSTRUMENT = "INS"
TRACK_AUDIO = "AUD"
TRACK_SAMPLER = "SMP"
TRACK_GROUP = "GRP"
TRACK_FOLDER = "FLD"
TRACK_FX = "FX"
TRACK_AUX = "AUX"
TRACK_DRUMMACHINE = "DMC"
TRACK_SAMPLER2 = "SM2"

TRACK_NAMES = {
    TRACK_DRUMS: "Drums",
    TRACK_INSTRUMENT: "Instrument",
    TRACK_AUDIO: "Audio",
    TRACK_SAMPLER: "Sampler",
    TRACK_GROUP: "Group",
    TRACK_FOLDER: "Folder",
    TRACK_FX: "Effects",
    TRACK_AUX: "Aux",
    TRACK_DRUMMACHINE: "DrumMachine",
    TRACK_SAMPLER2: "Sampler",
}

TRACK_COLORS = {
    TRACK_DRUMS: (.42, .47, .53, 1),
    TRACK_INSTRUMENT: (.38, .48, .58, 1),
    TRACK_AUDIO: (.48, .51, .55, 1),
    TRACK_SAMPLER: (.52, .41, .58, 1),
    TRACK_GROUP: (.43, .50, .50, 1),
    TRACK_FOLDER: (.30, .36, .44, 1),
    TRACK_FX: (.48, .43, .53, 1),
    TRACK_AUX: (.53, .50, .43, 1),
    TRACK_DRUMMACHINE: (.45, .40, .60, 1),
    TRACK_SAMPLER2: (.52, .41, .58, 1),
}

# Expanded channel palette (36 colors) shared by the channel color panels.
CHANNEL_PALETTE = [
    (.88, .20, .24, 1), (.95, .34, .18, 1), (.98, .52, .16, 1),
    (.92, .70, .18, 1), (.78, .78, .20, 1), (.54, .76, .22, 1),
    (.30, .72, .30, 1), (.14, .66, .43, 1), (.08, .62, .57, 1),
    (.08, .62, .72, 1), (.12, .55, .82, 1), (.20, .43, .88, 1),
    (.32, .34, .88, 1), (.48, .30, .84, 1), (.64, .28, .78, 1),
    (.78, .25, .66, 1), (.88, .28, .52, 1), (.72, .42, .34, 1),
    (.62, .48, .36, 1), (.50, .52, .42, 1), (.38, .58, .54, 1),
    (.36, .52, .64, 1), (.40, .46, .62, 1), (.52, .44, .64, 1),
    (.68, .42, .60, 1), (.82, .48, .52, 1), (.95, .62, .58, 1),
    (.95, .78, .62, 1), (.88, .86, .62, 1), (.68, .82, .62, 1),
    (.52, .78, .72, 1), (.52, .72, .84, 1), (.62, .68, .84, 1),
    (.72, .68, .82, 1), (.78, .78, .82, 1), (.48, .52, .58, 1),
    (.32, .36, .42, 1), (.20, .23, .28, 1),
]

# KAWEX v0.32 - modern charcoal / gunmetal interface palette.
# Keeps the original DAW layout while improving contrast and visual hierarchy.
Window.clearcolor = (0.035, 0.039, 0.043, 1)

BG = (0.035, 0.039, 0.043, 1)             # deep neutral charcoal workspace
PANEL_DARK = (0.055, 0.059, 0.063, 1)     # recessed graphite panels
PANEL_LIGHT = (0.145, 0.153, 0.161, 1)    # raised gunmetal controls
GRID = (0.245, 0.255, 0.265, 1)          # quiet metallic separators
TEXT = (0.91, 0.92, 0.93, 1)             # soft silver-white text
MUTED = (0.59, 0.61, 0.63, 1)            # secondary labels
GREEN = (0.36, 0.43, 0.47, 1)            # restrained steel highlight
RED = (0.68, 0.19, 0.22, 1)              # softened record / warning red
GUIDE = (0.43, 0.49, 0.53, 1)
GUIDE_SEL = (0.70, 0.75, 0.78, 1)

BARS = 128
BASE_TIMELINE_W = dp(12000)
ROW_H = dp(58)
RULER_H = dp(28)
ROW_SPACING = dp(2)



def track_type_label(track_type):
    return {
        TRACK_DRUMS: 'DRM', TRACK_DRUMMACHINE: 'DRM',
        TRACK_INSTRUMENT: 'Ins', TRACK_SAMPLER: 'Ins', TRACK_SAMPLER2: 'Ins',
        TRACK_AUDIO: 'Aud', TRACK_FX: 'FX', TRACK_GROUP: 'GRP',
        TRACK_FOLDER: 'GRP', TRACK_AUX: 'AUX'
    }.get(track_type, 'Ins')

def label(text, size=12, color=TEXT, **kwargs):
    kwargs.setdefault('halign', 'center')
    kwargs.setdefault('valign', 'middle')
    kwargs.setdefault('shorten', True)
    widget = Label(text=text, font_size=dp(size), color=color, **kwargs)
    widget.bind(size=lambda w, value: setattr(w, 'text_size', value))
    return widget


def frame(widget, color=(0.27, 0.32, 0.36, 1), width=0.8):
    with widget.canvas.after:
        Color(*color)
        widget._outline = Line(rectangle=(widget.x, widget.y,
                                          widget.width, widget.height),
                               width=width)

    def update(w, *_):
        w._outline.rectangle = (w.x, w.y, w.width, w.height)

    widget.bind(pos=update, size=update)
    return widget


class KAWEXButton(Button):
    """Android-safe button: custom vector icon and restrained surface."""
    def __init__(self, **kwargs):
        self.flat_style = kwargs.pop('flat_style', False)
        self._icon_kind = self._pick_icon(kwargs.get('text', ''))
        kwargs['text'] = ''
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_down', '')
        kwargs.setdefault('background_color', PANEL_LIGHT)
        kwargs.setdefault('color', TEXT)
        kwargs.setdefault('halign', 'center')
        kwargs.setdefault('valign', 'middle')
        kwargs.setdefault('padding', (0, 0))
        super().__init__(**kwargs)
        self.bind(pos=self._redraw_skin, size=self._redraw_skin,
                  background_color=self._redraw_skin, state=self._redraw_skin,
                  text=self._text_changed)
        self._redraw_skin()

    @staticmethod
    def _pick_icon(text):
        t = ' '.join(str(text).split()).lower()
        if t in ('', '●', 'color'): return 'blank'
        exact = {
            'play':'play', 'start':'play', '▶':'play', 'stop':'stop', '■':'stop',
            'rew':'rewind', '<<':'rewind', 'back':'rewind', 'loop':'loop',
            'sel':'select', 'select':'select', 'draw':'pencil', 'pencil':'pencil',
            'split':'knife', 'split note':'knife', 'auto split':'auto_split',
            'auto-split':'auto_split', 'autosplit':'auto_split',
            'move':'move', 'move x':'move_x', 'move h':'move_x', 'move_h':'move_x',
            'move y':'move_y', 'move v':'move_y', 'move_v':'move_y',
            'trim':'trim', 'trim left':'trim', 'trim right':'trim',
            'length':'length', 'velocity':'velocity', 'erase':'eraser',
            'copy':'copy', 'paste':'paste', 'dup':'duplicate', 'duplicate':'duplicate',
            'del':'delete', 'delete':'delete', 'delete marker':'delete', 'x':'delete', '×':'delete',
            'clear':'broom', 'clear steps':'broom', 'undo':'undo', 'redo':'redo',
            'fit':'fit', 'fit view':'fit', 'full':'fullscreen', 'fullscreen':'fullscreen',
            'full screen':'fullscreen', 'maximize':'fullscreen', 'exit':'exit_full',
            'snap':'magnet', 'snap on':'magnet', 'snap off':'magnet',
            'view lock':'lock', 'view free':'unlock',
            'zoom+':'zoom_in', 'v+':'zoom_in', 'zoom-':'zoom_out', 'v-':'zoom_out',
            'octave-':'octave_down',
            'm':'mute', 'mute':'mute', 'muted':'mute', 's':'solo', 'solo':'solo',
            'm/s':'mute_solo', 'mute/solo':'mute_solo', 'reset':'mute_solo',
            'r':'record', 'rec':'record', 'record':'record', 'record arm':'record',
            'w':'write', 'write':'write', '*':'snow', 'freeze':'snow',
            'add':'add', '+':'add', 'accept':'check', 'done':'check', 'apply':'check',
            'cancel':'close', 'close':'close',
            'load':'load', 'open':'open_panel', 'open sampler':'sampler', 'browser':'folder',
            'resize':'resize', '↕':'resize', 'single':'single', 'multi':'multi',
            'instrument':'synth', 'ins':'synth', 'inst':'synth',
            'drums':'drums', 'drum machine':'drums', 'drm':'drums',
            'audio':'wave', 'aud':'wave', 'fx':'fx', 'aux':'route',
            'group track':'group', 'group':'group', 'grp':'group',
            'folder track':'folder', 'folder':'folder', 'sampler':'sampler',
            'rack':'rack', 'piano roll':'keyboard', 'controller':'pads', 'mixer':'faders',
            'marker':'flag', 'keys':'keyboard', 'pads':'pads',
            'menu':'menu', 'playlist':'menu', 'follow':'target', 'auto follow':'target', '◎':'target',
            'meter':'meter', 'mtr':'meter', 'presets':'star', 'pre':'star',
            'tools':'sliders', 'panel':'sliders', 'right panel':'sliders',
            'default color':'color_reset', 'change color':'color',
            'show color palette':'eye', 'hide color palette':'eye_off',
        }
        if t in exact: return exact[t]
        if t.startswith(('input', 'in ')): return 'input'
        if t.startswith(('output', 'out ')): return 'output'
        if t.startswith('step '): return 'steps'
        if t.startswith('triplet'): return 'triplet'
        if t.startswith('loop '): return 'loop'
        if t.startswith('reverse '): return 'rewind'
        number = re.fullmatch(r'(\d+/\d+|\d+)( grid)?', t)
        if number: return 'num:' + number.group(1)
        if t in ('+ empty', '＋ empty'): return 'slot_empty'
        if t.startswith('✓ '): return 'check'
        if t.startswith('+ '): return 'add'
        if 'bpm' in t: return 'metronome'
        return 'control'

    def _text_changed(self, *_):
        # Dynamic state captions are converted to their semantic icon and never rendered as text.
        if getattr(self, '_clearing_button_caption', False):
            return
        caption = str(self.text).strip()
        if caption:
            self._icon_kind = self._pick_icon(caption)
            self._clearing_button_caption = True
            self.text = ''
            self._clearing_button_caption = False
        self._redraw_skin()

    def _draw_extra_icon(self, k, cx, cy, r):
        """New and corrected icons. Returns True when it has drawn k."""
        def L(*p, w=1.15, close=False):
            Line(points=[v for i in range(0, len(p), 2)
                         for v in (cx + p[i] * r, cy + p[i+1] * r)], width=w, close=close)
        def box(x, y, bw, bh):
            L(x, y, x+bw, y, x+bw, y+bh, x, y+bh, close=True)
        def ring(x, y, rad):
            Line(circle=(cx + x*r, cy + y*r, rad*r), width=1.1)
        def dot(x, y, rad):
            Ellipse(pos=(cx+(x-rad)*r, cy+(y-rad)*r), size=(2*rad*r, 2*rad*r))

        if k.startswith('num:'):
            key = (k[4:], 12)
            if key not in CanvasPanel._textures:
                lab = CoreLabel(text=key[0], font_size=dp(12))
                lab.refresh()
                CanvasPanel._textures[key] = lab.texture
            tex = CanvasPanel._textures[key]
            Rectangle(texture=tex, pos=(cx-tex.width/2, cy-tex.height/2), size=tex.size)
        elif k == 'blank': pass
        elif k == 'pause':
            box(-.7,-.9,.4,1.8); box(.3,-.9,.4,1.8)
        elif k == 'forward':
            L(-1,-.8, -.1,0, -1,.8, close=True); L(0,-.8, .9,0, 0,.8, close=True)
        elif k == 'to_start':
            L(-.9,-.9, -.9,.9, w=1.5); L(.8,-.8, -.5,0, .8,.8, close=True)
        elif k in ('prev_marker', 'next_marker'):
            d = -1 if k == 'prev_marker' else 1
            L(-.7*d,-1, -.7*d,1); L(-.7*d,1, .1*d,.65, -.7*d,.3)
            L(0,-.2, .8*d,-.55, 0,-.9, close=True)
        elif k == 'save':
            L(-.9,-.9, -.9,.9, .55,.9, .9,.55, .9,-.9, close=True); box(-.45,.3,.85,.6); box(-.55,-.9,1.1,.7)
        elif k == 'click':
            dot(-.55,0,.3)
            for rad in (.55, 1.0):
                L(rad*.6,-rad*.8, rad,0, rad*.6,rad*.8)
        elif k == 'countin':
            ring(0,0,1); L(0,0, 0,.7); L(0,0, .55,0)
        elif k == 'tap':
            dot(0,.45,.28); ring(0,.45,.65); L(0,-1, 0,0, w=2)
        elif k == 'quantize':
            for x in (-.9,0,.9): L(x,-1, x,1, w=1)
            box(-.85,.2,.8,.4); box(.05,-.6,.8,.4)
        elif k == 'folder':
            L(-1,-.7, 1,-.7, 1,.35, .05,.35, -.2,.7, -1,.7, close=True)
        elif k == 'delete':
            L(-.7,.5, -.5,-1, .5,-1, .7,.5); L(-1,.55, 1,.55)
            L(-.35,.6, -.3,1, .3,1, .35,.6); L(0,.15, 0,-.65, w=1)
        elif k == 'flag':
            L(-.7,-1, -.7,1); L(-.7,.9, .9,.55, -.7,0)
        elif k == 'undo':
            L(-.85,.35, .25,.35, .8,0, .8,-.45, .25,-.8, -.35,-.8)
            L(-.4,.8, -.9,.35, -.4,-.1)
        elif k == 'redo':
            L(.85,.35, -.25,.35, -.8,0, -.8,-.45, -.25,-.8, .35,-.8)
            L(.4,.8, .9,.35, .4,-.1)
        elif k in ('zoom_in', 'zoom_out'):
            ring(-.2,.2,.72); L(.3,-.3, 1,-1, w=1.4); L(-.55,.2, .15,.2)
            if k == 'zoom_in': L(-.2,-.15, -.2,.55)
        elif k == 'target':
            ring(0,0,.7); dot(0,0,.2)
            for d in (-1, 1):
                L(d*.7,0, d*1.1,0); L(0,d*.7, 0,d*1.1)
        elif k in ('grid', 'steps'):
            if k == 'grid':
                box(-1,-1,2,2)
                for v in (-.33,.33): L(v,-1, v,1, w=1); L(-1,v, 1,v, w=1)
            else:
                for i in range(4):
                    box(-1.1+i*.58,-.3,.42,.6)
                dot(-.89,0,.14); dot(.27,0,.14)
        elif k == 'keyboard':
            box(-1,-.7,2,1.4)
            for x in (-.5,0,.5):
                L(x,-.7, x,.7, w=1)
                Rectangle(pos=(cx+(x-.14)*r, cy), size=(r*.28, r*.7))
        elif k == 'single':
            box(-.6,-.6,1.2,1.2); dot(0,0,.22)
        elif k == 'drums':
            L(-.9,.1, -.9,-.7, .9,-.7, .9,.1); L(-.9,.1, .9,.1)
            L(-1,1, -.1,.25); L(1,1, .1,.25)
        elif k == 'group':
            ring(-.55,.45,.3); ring(.55,.45,.3); ring(0,-.55,.34)
            L(-.4,.15, -.1,-.25, w=1); L(.4,.15, .1,-.25, w=1)
        elif k == 'auto_split':
            ring(-.75,-.5,.28); ring(-.75,.5,.28)
            L(-.5,-.35, .55,.6); L(-.5,.35, .55,-.6); L(.85,-.8, .85,.8, w=1)
        elif k == 'move_x':
            L(-1,0, 1,0); L(-.55,.45, -1,0, -.55,-.45); L(.55,.45, 1,0, .55,-.45)
        elif k == 'move_y':
            L(0,-1, 0,1); L(-.45,.55, 0,1, .45,.55); L(-.45,-.55, 0,-1, .45,-.55)
        elif k == 'length':
            L(-1,-.8, -1,.8); L(1,-.8, 1,.8); L(-.7,0, .7,0)
            L(-.35,.35, -.7,0, -.35,-.35); L(.35,.35, .7,0, .35,-.35)
        elif k == 'velocity':
            for x, top in ((-.75,-.1), (0,.9), (.75,.35)):
                L(x,-.9, x,top); dot(x,top,.2)
        elif k == 'eraser':
            L(-1,-.25, -.15,.7, 1,.7, .15,-.25, close=True)
            L(-1,-.25, -.6,-.75, .55,-.75, .15,-.25); L(1,.7, 1,.2, .55,-.75)
        elif k == 'broom':
            L(.9,1, .05,.05); L(-.35,.35, .4,-.3, -.15,-1, -1,-.2, close=True)
            L(-.6,-.1, -.55,-.6, w=1); L(-.2,-.4, -.3,-.8, w=1)
        elif k == 'exit_full':
            for sx, sy in ((-1,1), (1,1), (-1,-1), (1,-1)):
                L(sx*.35,sy, sx*.35,sy*.35, sx,sy*.35)
        elif k in ('lock', 'unlock'):
            box(-.75,-1,1.5,1.15); dot(0,-.4,.18)
            if k == 'lock': L(-.45,.15, -.45,.65, -.2,1, .2,1, .45,.65, .45,.15)
            else: L(-.45,.15, -.45,.65, -.2,1, .2,1, .45,.65, .45,.5)
        elif k in ('input', 'output'):
            d = 1 if k == 'input' else -1
            L(.25,1, 1,1, 1,-1, .25,-1)
            L(-1,0, .5,0)
            tip = .5 if d > 0 else -1
            L(tip-d*.45,.45, tip,0, tip-d*.45,-.45)
        elif k == 'load':
            L(-.9,-.3, -.9,-.9, .9,-.9, .9,-.3); L(0,1, 0,-.35); L(-.45,.1, 0,-.35, .45,.1)
        elif k == 'open_panel':
            L(.1,.9, -.9,.9, -.9,-.9, .9,-.9, .9,-.1); L(-.1,-.1, .9,.9); L(.3,.9, .9,.9, .9,.3)
        elif k == 'octave_down':
            L(0,.9, 0,-.6); L(-.55,-.05, 0,-.6, .55,-.05); L(-.7,-1, .7,-1)
        elif k == 'octave_up':
            L(0,-.9, 0,.6); L(-.55,.05, 0,.6, .55,.05); L(-.7,1, .7,1)
        elif k == 'rack':
            for y in (.4,-.25,-.9):
                box(-1,y,2,.5); dot(-.65,y+.25,.11)
        elif k == 'pads':
            for x in (-1,.15):
                for y in (-1,.15): box(x,y,.85,.85)
        elif k == 'color_reset':
            dot(0,0,.3); L(.9,.2, .65,.7, 0,.95, -.65,.7, -.9,0, -.65,-.7, 0,-.95, .65,-.7)
            L(.3,-1.05, .65,-.7, .35,-.35)
        elif k in ('eye', 'eye_off'):
            L(-1,0, -.5,.55, 0,.7, .5,.55, 1,0, .5,-.55, 0,-.7, -.5,-.55, close=True)
            dot(0,0,.25)
            if k == 'eye_off': L(-.9,-.9, .9,.9, w=1.5)
        elif k == 'slot_empty':
            for x in (-1,.45):
                for y in (-1,.45): L(x,y+(.55 if y<0 else 0), x,y+(0 if y<0 else .55), x+.55,y+(0 if y<0 else .55))
            L(-.4,0, .4,0); L(0,-.4, 0,.4)
        elif k == 'plug':
            L(-.4,1, -.4,.4); L(.4,1, .4,.4); L(-.75,.4, .75,.4, .55,-.25, 0,-.5, -.55,-.25, close=True); L(0,-.5, 0,-1)
        elif k == 'link':
            ring(-.45,0,.55); ring(.45,0,.55)
        elif k == 'width_s':
            box(-.3,-1,.6,2)
        elif k == 'width_m':
            box(-.65,-1,1.3,2); L(0,-.6, 0,.6, w=1)
        elif k == 'width_l':
            box(-1,-1,2,2); L(-.35,-.6, -.35,.6, w=1); L(.35,-.6, .35,.6, w=1)
        elif k == 'close':
            L(-.75,-.75, .75,.75, w=1.4); L(-.75,.75, .75,-.75, w=1.4)
        elif k == 'synth':
            box(-1,-.9,2,1.8)
            for x in (-.45,.45): ring(x,.2,.3); L(x,.2, x,.5, w=1)
            L(-.65,-.5, .65,-.5, w=1)
        elif k == 'route':
            dot(-.8,0,.22); L(-.8,0, -.15,0, .4,.65, .85,.65); L(-.15,0, .4,-.65, .85,-.65)
            dot(.85,.65,.18); dot(.85,-.65,.18)
        elif k == 'select':
            L(-.6,1, -.6,-.65, -.15,-.25, .15,-1, .5,-.85, .2,-.15, .75,-.15, close=True)
        elif k == 'mute_solo':
            L(-.9,-.2, -.9,.3, -.65,.75, -.25,1, .25,1, .65,.75, .9,.3, .9,-.2)
            box(-1,-.9,.45,.8); box(.55,-.9,.45,.8)
        elif k == 'beat':
            dot(0,0,.22)
        else:
            return False
        return True

    def _redraw_skin(self, *_):
        self.canvas.before.clear()
        self.canvas.after.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w <= 0 or h <= 0: return
        self.text_size = (w, h)
        base = self.background_color or PANEL_LIGHT
        if self.state == 'down':
            base = tuple(max(0, c * .78) for c in base[:3]) + (base[3],)
        if not self.flat_style:
            with self.canvas.before:
                Color(*base)
                RoundedRectangle(pos=(x, y), size=(w, h), radius=[dp(5)])
                Color(.36, .40, .43, .52)
                Line(rounded_rectangle=(x, y, w, h, dp(5)), width=dp(.55))
        # Icons are made only from Canvas primitives: no emoji, font glyph, or asset dependency.
        cx, cy = x + w * .5, y + h * .5
        r = min(dp(8), max(dp(4), min(w, h) * .25))
        col = (0.78, 0.83, 0.86, 1) if self.disabled is False else MUTED
        k = self._icon_kind
        with self.canvas.after:
            Color(*col)
            if self._draw_extra_icon(k, cx, cy, r):
                pass
            elif k == 'play':
                Line(points=[cx-r*.65,cy-r,cx+r,cy,cx-r*.65,cy+r,cx-r*.65,cy-r], close=True, width=1.25)
            elif k == 'stop': Rectangle(pos=(cx-r*.72,cy-r*.72),size=(r*1.44,r*1.44))
            elif k in ('record',): Ellipse(pos=(cx-r,cy-r),size=(r*2,r*2))
            elif k == 'rewind':
                Line(points=[cx+r*.8,cy-r,cx-r*.25,cy,cx+r*.8,cy+r],close=True,width=1.2)
                Line(points=[cx-r*.2,cy-r,cx-r*1.2,cy,cx-r*.2,cy+r],close=True,width=1.2)
            elif k == 'add':
                Line(points=[cx-r,cy,cx+r,cy],width=1.4); Line(points=[cx,cy-r,cx,cy+r],width=1.4)
            elif k == 'menu':
                for yy in (-.65,0,.65): Line(points=[cx-r,cy+yy*r,cx+r,cy+yy*r],width=1.25)
            elif k == 'folder':
                Line(points=[cx-r,cy-r*.55,cx-r*.15,cy-r*.55,cx+r*.05,cy-r*.25,cx+r,cy-r*.25,cx+r*.8,cy+r*.7,cx-r,cy+r*.7,cx-r,cy-r*.55],close=True,width=1.15)
            elif k == 'delete':
                Line(points=[cx-r*.75,cy+r*.55,cx+r*.75,cy+r*.55,cx+r*.55,cy-r*.8,cx-r*.55,cy-r*.8,cx-r*.75,cy+r*.55],close=True,width=1.1)
                Line(points=[cx-r,cy-r,cx+r,cy-r],width=1.2)
            elif k == 'copy':
                # Two offset sheets: the front sheet is fully visible.
                Line(rectangle=(cx-r*.72, cy-r*.72, r*1.18, r*1.38), width=1.15)
                Line(points=[cx-r*.38,cy+r*.72,cx+r*.72,cy+r*.72,
                             cx+r*.72,cy-r*.58], width=1.15)
                Line(rectangle=(cx-r*.98, cy-r*.98, r*1.18, r*1.38), width=1.15)
            elif k == 'paste':
                # Clipboard with a clipped top edge and a sheet inside.
                Line(points=[cx-r*.72,cy+r*.68,cx-r*.72,cy-r*.82,
                             cx+r*.72,cy-r*.82,cx+r*.72,cy+r*.68], width=1.2)
                Line(points=[cx-r*.34,cy+r*.78,cx-r*.22,cy+r,
                             cx+r*.22,cy+r,cx+r*.34,cy+r*.78], width=1.2)
                Line(points=[cx-r*.38,cy+r*.28,cx+r*.38,cy+r*.28], width=1)
                Line(points=[cx-r*.38,cy-r*.02,cx+r*.38,cy-r*.02], width=1)
                Line(points=[cx-r*.38,cy-r*.32,cx+r*.18,cy-r*.32], width=1)
            elif k == 'duplicate':
                # The user's specified mark: two squares with one vertical
                # separator line between them.
                side = r*1.05
                Line(rectangle=(cx-r*1.18, cy-side*.5, side, side), width=1.2)
                Line(points=[cx,cy-r*.72,cx,cy+r*.72], width=1.35)
                Line(rectangle=(cx+r*.13, cy-side*.5, side, side), width=1.2)
            elif k == 'knife':
                # One simple diagonal cutting knife; no scissors or extra marks.
                Line(points=[cx-r*.92,cy-r*.92,cx-r*.18,cy-r*.18], width=dp(2.2))
                Line(points=[cx-r*.30,cy-r*.30,cx+r*.92,cy+r*.92,
                             cx+r*.48,cy+r*.32,cx-r*.30,cy-r*.30],
                     close=True, width=1.15)
                Line(points=[cx-r*.40,cy-r*.08,cx-r*.08,cy-r*.40], width=1.15)
            elif k == 'auto_split':
                # Scissors plus the two vertical cut guides selected earlier.
                Ellipse(pos=(cx-r*.92,cy-r*.82),size=(r*.62,r*.62),width=1.15)
                Ellipse(pos=(cx-r*.92,cy+r*.20),size=(r*.62,r*.62),width=1.15)
                Line(points=[cx-r*.38,cy-r*.48,cx+r*.62,cy+r*.58],width=1.2)
                Line(points=[cx-r*.38,cy+r*.48,cx+r*.62,cy-r*.58],width=1.2)
                Line(points=[cx+r*.76,cy-r*.72,cx+r*.76,cy+r*.72],width=1.0)
                Line(points=[cx+r,cy-r*.72,cx+r,cy+r*.72],width=1.0)
            elif k == 'pencil':
                Line(points=[cx-r*.8,cy-r*.8,cx+r*.75,cy+r*.75],width=dp(2))
                Line(points=[cx-r,cy-r,cx-r*.55,cy-r*.85,cx+r*.9,cy+r*.6,cx+r*.45,cy+r],width=1)
            elif k == 'loop':
                Line(circle=(cx,cy,r*.85,25,160),width=1.2); Line(circle=(cx,cy,r*.85,205,340),width=1.2)
                Line(points=[cx-r*.9,cy+r*.2,cx-r*.65,cy+r*.8,cx-r*.25,cy+r*.55],width=1.1)
                Line(points=[cx+r*.9,cy-r*.2,cx+r*.65,cy-r*.8,cx+r*.25,cy-r*.55],width=1.1)
            elif k in ('zoom_in','zoom_out','target'):
                Ellipse(pos=(cx-r*.9,cy-r*.9),size=(r*1.45,r*1.45),width=1.2)
                Line(points=[cx+r*.35,cy-r*.35,cx+r*1.05,cy-r*1.05],width=1.4)
                if k == 'zoom_in': Line(points=[cx-r*.5,cy,cx+r*.15,cy],width=1.1); Line(points=[cx-r*.18,cy-r*.33,cx-r*.18,cy+r*.33],width=1.1)
                if k == 'zoom_out': Line(points=[cx-r*.5,cy,cx+r*.15,cy],width=1.1)
                if k == 'target': Ellipse(pos=(cx-r*.38,cy-r*.38),size=(r*.76,r*.76),width=1)
            elif k in ('fit', 'fullscreen'):
                # Four separate open L-shaped corners, one at each corner.
                for sx,sy in ((-1,1),(1,1),(-1,-1),(1,-1)):
                    Line(points=[cx+sx*r,cy+sy*r*.42,
                                 cx+sx*r,cy+sy*r,
                                 cx+sx*r*.42,cy+sy*r],width=1.35)
            elif k in ('mute','mute_solo'):
                Line(points=[cx-r,cy-r*.4,cx-r*.35,cy-r*.4,cx+r*.35,cy-r,cx+r*.35,cy+r,cx-r*.35,cy+r*.4,cx-r,cy+r*.4,cx-r,cy-r*.4],close=True,width=1)
                if k == 'mute': Line(points=[cx+r*.55,cy-r*.65,cx+r,cy+r*.65],width=1.2)
            elif k == 'solo':
                Ellipse(pos=(cx-r*.35,cy+r*.05),size=(r*.7,r*.7),width=1.1)
                Line(points=[cx-r*.7,cy-r*.85,cx+r*.7,cy-r*.85,cx+r*.45,cy-r*.1,cx-r*.45,cy-r*.1,cx-r*.7,cy-r*.85],width=1.1)
            elif k == 'color':
                Color(.88, .90, .91, 1)
                Ellipse(pos=(cx-r*.7,cy-r*.7),size=(r*1.4,r*1.4))
            elif k in ('check','close'):
                pts = [cx-r,cy,cx-r*.25,cy-r*.7,cx+r,cy+r*.75] if k == 'check' else [cx-r*.75,cy-r*.75,cx+r*.75,cy+r*.75,cx+r*.75,cy-r*.75,cx-r*.75,cy+r*.75]
                Line(points=pts,width=1.4)
            elif k in ('sliders','faders'):
                for off, yy in ((-.7,-.45),(0,.35),(.7,-.1)):
                    Line(points=[cx+off*r,cy-r,cx+off*r,cy+r],width=1)
                    Ellipse(pos=(cx+off*r-r*.22,cy+yy*r-r*.22),size=(r*.44,r*.44))
            elif k == 'panel_left':
                Line(points=[cx-r*.8,cy-r,cx+r*.8,cy-r,cx+r*.8,cy+r,cx-r*.8,cy+r,cx-r*.8,cy-r],width=1.1)
                Line(points=[cx-r*.2,cy-r,cx-r*.2,cy+r],width=1.1)
            elif k == 'meter':
                for i, hh in enumerate((.35,.75,.5,.95)):
                    Rectangle(pos=(cx-r+i*r*.55,cy-r),size=(r*.32,r*2*hh))
            elif k == 'metronome':
                Line(points=[cx-r*.75,cy-r,cx+r*.75,cy-r,cx+r*.45,cy+r,cx-r*.45,cy+r,cx-r*.75,cy-r],close=True,width=1)
                Line(points=[cx,cy+r*.55,cx+r*.4,cy-r*.5],width=1.2)
            elif k == 'magnet':
                Line(points=[cx-r*.8,cy+r*.8,cx-r*.8,cy-r*.35,cx-r*.45,cy-r*.8,cx+r*.45,cy-r*.8,cx+r*.8,cy-r*.35,cx+r*.8,cy+r*.8],width=1.3)
                Line(points=[cx-r*.8,cy-r*.15,cx-r*.25,cy-r*.15],width=1.2); Line(points=[cx+r*.25,cy-r*.15,cx+r*.8,cy-r*.15],width=1.2)
            elif k == 'select':
                # Clear mouse-pointer arrow.
                Line(points=[cx-r*.72,cy+r, cx-r*.48,cy-r, cx+r*.78,cy+r*.28,
                             cx+r*.12,cy+r*.30, cx+r*.42,cy+r, cx+r*.12,cy+r*.12,
                             cx-r*.12,cy+r*.38, cx-r*.72,cy+r], close=True, width=1.15)
            elif k == 'move':
                # Four-way movement arrows around a central axis.
                Line(points=[cx,cy-r,cx-r*.28,cy-r*.62,cx+r*.28,cy-r*.62,cx,cy-r],width=1.2)
                Line(points=[cx,cy+r,cx-r*.28,cy+r*.62,cx+r*.28,cy+r*.62,cx,cy+r],width=1.2)
                Line(points=[cx-r,cy,cx-r*.62,cy-r*.28,cx-r*.62,cy+r*.28,cx-r,cy],width=1.2)
                Line(points=[cx+r,cy,cx+r*.62,cy-r*.28,cx+r*.62,cy+r*.28,cx+r,cy],width=1.2)
                Line(points=[cx-r*.48,cy,cx+r*.48,cy,cx,cy-r*.48,cx,cy+r*.48],width=1.1)
            elif k == 'trim':
                # Razor blade / trim edge.
                Line(points=[cx-r*.72,cy-r*.52,cx+r*.62,cy-r*.52,
                             cx+r,cy,cx+r*.62,cy+r*.52,cx-r*.72,cy+r*.52,
                             cx-r*.72,cy-r*.52],close=True,width=1.2)
                Line(points=[cx-r*.35,cy-r*.34,cx-r*.35,cy+r*.34],width=1.0)
            elif k == 'undo':
                Line(points=[cx-r*.9,cy-r*.12,cx-r*.28,cy-r*.72,cx-r*.28,cy-r*.32,
                             cx+r*.35,cy-r*.32,cx+r*.82,cy+r*.10,cx+r*.82,cy+r*.62],width=1.35)
            elif k == 'redo':
                Line(points=[cx+r*.9,cy-r*.12,cx+r*.28,cy-r*.72,cx+r*.28,cy-r*.32,
                             cx-r*.35,cy-r*.32,cx-r*.82,cy+r*.10,cx-r*.82,cy+r*.62],width=1.35)
            elif k == 'single':
                Rectangle(pos=(cx-r*.72,cy-r*.72),size=(r*1.44,r*1.44),width=1.2)
            elif k == 'multi':
                Line(rectangle=(cx-r*.82,cy-r*.55,r*1.25,r*1.25),width=1.1)
                Line(rectangle=(cx-r*.38,cy-r*.82,r*1.25,r*1.25),width=1.1)
            elif k in ('drums','sampler'):
                if k == 'drums':
                    for ox,oy in ((-.48,.25),(.48,.25),(0,-.42)):
                        Ellipse(pos=(cx+ox*r-r*.34,cy+oy*r-r*.34),size=(r*.68,r*.68),width=1.2)
                    Line(points=[cx-r*.82,cy-r*.72,cx-r*.45,cy-r*.25,
                                 cx+r*.45,cy-r*.25,cx+r*.82,cy-r*.72],width=1.1)
                else:
                    Line(points=[cx-r*.78,cy-r*.7,cx-r*.78,cy+r*.7,cx+r*.78,cy+r*.7,cx+r*.78,cy-r*.7],width=1.2)
                    Line(points=[cx-r*.5,cy+r*.28,cx-r*.2,cy-r*.15,cx+r*.08,cy+r*.2,cx+r*.48,cy-r*.35],width=1.2)
            elif k == 'fx':
                Line(points=[cx-r,cy-r*.3,cx-r*.35,cy-r*.3,cx,cy-r,cx+r*.35,cy-r*.3,
                             cx+r,cy-r*.3,cx+r*.35,cy+r*.3,cx,cy+r,cx-r*.35,cy+r*.3,cx-r,cy-r*.3],
                     close=True,width=1.2)
            elif k == 'group':
                for ox,oy in ((-.38,.28),(.38,.28),(0,-.35)):
                    Ellipse(pos=(cx+ox*r-r*.25,cy+oy*r-r*.25),size=(r*.5,r*.5),width=1.1)
                Line(points=[cx-r*.78,cy-r*.65,cx,cy-r*.12,cx+r*.78,cy-r*.65],width=1.1)
            elif k in ('wave','keyboard','synth','grid','steps','triplet','route','flag','curve','star','snow','write','resize'):
                if k == 'wave':
                    Line(points=[cx-r,cy,cx-r*.65,cy-r*.3,cx-r*.3,cy+r*.65,cx,cy-r*.8,cx+r*.3,cy+r*.5,cx+r*.65,cy-r*.25,cx+r,cy],width=1.25)
                elif k == 'keyboard':
                    Rectangle(pos=(cx-r,cy-r*.65),size=(r*2,r*1.3),width=1)
                    for xx in (-.4,.2,.65): Line(points=[cx+xx*r,cy-r*.65,cx+xx*r,cy+r*.65],width=1)
                elif k == 'grid' or k == 'steps':
                    Rectangle(pos=(cx-r,cy-r),size=(r*2,r*2),width=1)
                    Line(points=[cx,cy-r,cx,cy+r],width=1); Line(points=[cx-r,cy,cx+r,cy],width=1)
                elif k == 'flag':
                    Line(points=[cx-r*.7,cy-r,cx-r*.7,cy+r],width=1.2); Line(points=[cx-r*.6,cy-r*.8,cx+r,cy-r*.55,cx+r*.35,cy,cx-r*.6,cy-r*.15],close=True,width=1)
                elif k == 'curve':
                    Line(points=[cx-r,cy+r*.7,cx-r*.5,cy+r*.55,cx,cy-r*.55,cx+r*.5,cy-r*.7,cx+r,cy-r*.7],width=1.2)
                elif k == 'star':
                    Line(points=[cx,cy+r,cx+r*.25,cy+r*.25,cx+r,cy+r*.15,cx+r*.4,cy-r*.25,cx+r*.6,cy-r,cx,cy-r*.5,cx-r*.6,cy-r,cx-r*.4,cy-r*.25,cx-r,cy+r*.15,cx-r*.25,cy+r*.25,cx,cy+r],width=1)
                elif k == 'snow':
                    Line(points=[cx-r,cy,cx+r,cy],width=1); Line(points=[cx,cy-r,cx,cy+r],width=1); Line(points=[cx-r*.7,cy-r*.7,cx+r*.7,cy+r*.7],width=1); Line(points=[cx-r*.7,cy+r*.7,cx+r*.7,cy-r*.7],width=1)
                elif k == 'resize':
                    Line(points=[cx-r,cy-r,cx-r,cy+r,cx+r,cy+r],width=1.2); Line(points=[cx-r*.6,cy-r*.6,cx+r,cy-r*.6,cx+r,cy+r*.6],width=1.2)
                elif k == 'write':
                    Line(points=[cx-r*.78,cy+r*.58,cx+r*.55,cy-r*.75],width=dp(2))
                    Line(points=[cx+r*.35,cy-r*.95,cx+r*.82,cy-r*.48],width=1.1)
                    Line(points=[cx-r*.88,cy+r*.82,cx-r*.35,cy+r*.68],width=1.1)
                else:
                    Line(points=[cx-r,cy+r*.4,cx-r*.4,cy-r*.4,cx+r*.2,cy+r*.1,cx+r,cy-r*.7],width=1.2)
            else:
                Ellipse(pos=(cx-r*.72,cy-r*.72),size=(r*1.44,r*1.44),width=1.1)
                Ellipse(pos=(cx-r*.18,cy-r*.18),size=(r*.36,r*.36))


def make_button(text, callback=None, bg=PANEL_LIGHT, height=dp(42), font=11, flat=False):
    # All controls are icon-only. Keep the original label solely to select a meaningful icon.
    b = KAWEXButton(text=str(text), size_hint_y=None, height=height,
                    background_color=bg, font_size=dp(font), flat_style=flat)
    b._icon_kind = KAWEXButton._pick_icon(text)
    b.text = ''
    b.text_size = (b.width, b.height)
    if callback:
        b.bind(on_release=callback)
    return b


def set_icon(button, kind):
    """Force an icon where the caption alone does not tell the function."""
    button._icon_kind = kind
    button._redraw_skin()
    return button


def make_icon_button(icon_kind, callback=None, bg=PANEL_DARK, height=dp(31), width=dp(34)):
    b = KAWEXButton(text='', size_hint=(None, None), width=width, height=height,
                    background_color=bg, font_size=dp(1), flat_style=True,
                    padding=(0, 0))
    b._icon_kind = icon_kind
    b.bind(pos=b._redraw_skin, size=b._redraw_skin,
           background_color=b._redraw_skin, state=b._redraw_skin)
    if callback:
        b.bind(on_release=callback)
    b._redraw_skin()
    return b


class PinchZoomScrollView(ScrollView):
    """Two-finger pinch zoom surface for Timeline and Piano Roll."""
    def __init__(self, app, zoom_mode='timeline', **kwargs):
        self.app = app
        self.zoom_mode = zoom_mode
        self._pinch_touches = {}
        self._pinch_distance = None
        self._pinch_dx = None
        self._pinch_dy = None
        self._pinch_axis = None
        self._pinching = False
        kwargs.setdefault('effect_cls', ScrollEffect)
        kwargs.setdefault('always_overscroll', False)
        super().__init__(**kwargs)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self._pinch_touches[touch.uid] = touch
            if len(self._pinch_touches) >= 2:
                pts = list(self._pinch_touches.values())[:2]
                dx, dy = pts[0].x-pts[1].x, pts[0].y-pts[1].y
                self._pinch_distance = max(1.0, (dx*dx+dy*dy)**.5)
                self._pinch_dx, self._pinch_dy = max(1.0, abs(dx)), max(1.0, abs(dy))
                self._pinch_axis = 'x' if abs(dx) >= abs(dy) else 'y'
                self._pinching = True
                touch.grab(self)
                return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self._pinching and touch.uid in self._pinch_touches:
            pts = list(self._pinch_touches.values())[:2]
            if len(pts) == 2:
                dx, dy = pts[0].x-pts[1].x, pts[0].y-pts[1].y
                distance = max(1.0, (dx*dx+dy*dy)**.5)
                factor = max(.90, min(1.11, distance / max(1.0, self._pinch_distance)))
                self._pinch_distance = distance
                self.scroll_x = max(0.0, min(1.0, self.scroll_x))
                self.scroll_y = max(0.0, min(1.0, self.scroll_y))
                for effect in (self.effect_x, self.effect_y):
                    if effect:
                        effect.velocity = 0
                if abs(factor-1.0) > .002:
                    if self.zoom_mode == 'timeline':
                        if self._pinch_axis == 'x':
                            self.app.set_zoom(factor, update_status=False)
                        else:
                            self.app.set_vertical_zoom(factor, update_status=False)
                    else:
                        self.app.set_piano_zoom(self._pinch_axis, factor, update_status=False)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        was_pinching = self._pinching
        self._pinch_touches.pop(touch.uid, None)
        if was_pinching:
            try:
                touch.ungrab(self)
            except Exception:
                pass
            if len(self._pinch_touches) < 2:
                self._pinching = False
                self._pinch_distance = None
                self._pinch_dx = self._pinch_dy = self._pinch_axis = None
                self._pinch_touches.clear()
            return True
        return super().on_touch_up(touch)


def make_scroll(**kwargs):
    kwargs.setdefault('effect_cls', ScrollEffect)
    kwargs.setdefault('always_overscroll', False)
    sv = ScrollView(**kwargs)
    sv.scroll_wheel_distance = dp(40)
    return sv


class Meter(Widget):
    """Simple level meter drawn on canvas."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.level = 0.0
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *_):
        self.canvas.clear()
        with self.canvas:
            Color(0.10, 0.11, 0.13, 1)
            Rectangle(pos=self.pos, size=self.size)
            h = max(2.0, self.height * min(1.0, max(0.0, self.level)))
            if h > 2:
                Color(0.10, 0.72, 0.40, 1)
                Rectangle(pos=(self.x + dp(1), self.y + dp(1)),
                          size=(self.width - dp(2), h))
            Color(0.30, 0.32, 0.35, 1)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1)


class MetalFader(Slider):
    """Vertical fader with a custom gunmetal handle instead of Kivy's blue knob."""

    def __init__(self, **kwargs):
        kwargs.setdefault('cursor_size', (dp(30), dp(14)))
        kwargs.setdefault('cursor_image', '')
        super().__init__(**kwargs)
        self.bind(pos=self._draw_metal_handle, size=self._draw_metal_handle,
                  value=self._draw_metal_handle)
        self._draw_metal_handle()

    def _draw_metal_handle(self, *_):
        self.canvas.after.clear()
        if self.orientation != 'vertical':
            return
        pad = dp(16)
        usable = max(1, self.height - 2 * pad)
        ratio = (self.value - self.min) / float(max(0.0001, self.max - self.min))
        cy = self.y + pad + usable * ratio
        w, h = dp(30), dp(14)
        x, y = self.center_x - w / 2, cy - h / 2
        with self.canvas.after:
            # Dark metal body, bright top edge and fine center grooves.
            Color(.19, .21, .23, 1)
            Rectangle(pos=(x, y), size=(w, h))
            Color(.62, .66, .69, 1)
            Line(points=[x + dp(1), y + h - dp(1), x + w - dp(1), y + h - dp(1)], width=1)
            Color(.07, .08, .09, 1)
            Line(rectangle=(x, y, w, h), width=1)
            Color(.48, .52, .55, 1)
            Line(points=[self.center_x - dp(5), cy, self.center_x + dp(5), cy], width=1)




import math
import random
from array import array

DRUM_KINDS = ('KICK', 'SNARE', 'CLAP', 'HI-HAT', 'PERC', 'OPEN HAT', 'TOM', 'RIM')


class SoundBank:
    """Built-in synthesized sounds, rendered once to WAV and cached."""
    RATE = 22050

    def __init__(self, folder):
        self.folder = os.path.join(folder, 'kawex_sounds')
        os.makedirs(self.folder, exist_ok=True)
        self.cache = {}

    def _render(self, name, seconds, fn):
        path = os.path.join(self.folder, name + '.wav')
        if not os.path.isfile(path):
            n = int(self.RATE * seconds)
            data = array('h', (int(32000 * max(-1, min(1, fn(i / self.RATE))
                                               * min(1, (n - i) / 200.0))) for i in range(n)))
            with wave.open(path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.RATE)
                wf.writeframes(data.tobytes())
        return path

    def get(self, path):
        if path not in self.cache:
            self.cache[path] = SoundLoader.load(path)
        return self.cache[path]

    def play(self, path, volume=1.0):
        sound = self.get(path)
        if sound:
            sound.stop()
            sound.volume = volume
            sound.play()

    def drum(self, kind):
        rnd = random.Random(7).uniform
        sin, exp, tau = math.sin, math.exp, 2 * math.pi
        noise = lambda t, d: rnd(-1, 1) * exp(-t * d)
        spec = {
            'KICK': (.35, lambda t: sin(tau * (48*t + 100/30*(1-exp(-30*t)))) * exp(-9*t)),
            'SNARE': (.22, lambda t: .6*noise(t, 22) + .5*sin(tau*185*t)*exp(-18*t)),
            'CLAP': (.22, lambda t: noise(t % .012 if t < .036 else t - .036, 30) * .8),
            'HI-HAT': (.07, lambda t: noise(t, 70) * .5),
            'PERC': (.16, lambda t: sin(tau*560*t) * exp(-28*t) * .7),
            'OPEN HAT': (.35, lambda t: noise(t, 11) * .45),
            'TOM': (.30, lambda t: sin(tau*(110*t + 3*(1-exp(-20*t)))) * exp(-10*t)),
            'RIM': (.08, lambda t: (sin(tau*1700*t) + noise(t, 0)*.3) * exp(-80*t) * .6),
        }
        seconds, fn = spec.get(kind, spec['PERC'])
        return self._render('drum_' + kind.replace(' ', '_'), seconds, fn)

    def note(self, midi):
        freq = 440.0 * 2 ** ((midi - 69) / 12.0)
        w, sin, exp = 2 * math.pi * freq, math.sin, math.exp
        return self._render('note_%d' % midi, .8, lambda t: (
            sin(w*t) + .4*sin(2*w*t)*exp(-4*t) + .2*sin(3*w*t)*exp(-7*t)) * .55
            * exp(-3.5*t) * min(1, t*300))


class CanvasPanel(Widget):
    """One widget, one canvas: far lighter than hundreds of Buttons."""
    _textures = {}

    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        clip(self)
        self.app = app
        self.zones = []
        self._pending = Clock.create_trigger(self.redraw, -1)
        self.bind(pos=self._pending, size=self._pending)
        self._pending()

    def box(self, x, y, w, h, color, radius=3):
        Color(*color)
        RoundedRectangle(pos=(x, y), size=(max(1, w), max(1, h)), radius=[dp(radius)])

    def text(self, value, cx, cy, size=9, color=(.9, .93, .95, 1)):
        key = (value, size)
        if key not in self._textures:
            lab = CoreLabel(text=value, font_size=dp(size))
            lab.refresh()
            self._textures[key] = lab.texture
        tex = self._textures[key]
        Color(*color)
        Rectangle(texture=tex, pos=(cx - tex.width/2, cy - tex.height/2), size=tex.size)

    def button(self, value, x, y, w, h, action, active=False):
        self.box(x, y, w, h, (.10, .42, .46, 1) if active else (.17, .19, .22, 1))
        self.text(value, x + w/2, y + h/2)
        self.zones.append((x, y, w, h, action))

    def hit(self, px, py):
        for x, y, w, h, action in self.zones:
            if x <= px <= x + w and y <= py <= y + h:
                return action
        return None


class ChannelRack(CanvasPanel):
    """FL Studio style step sequencer."""
    def __init__(self, app, **kwargs):
        self.step_boxes = []
        self.playing_step = -1
        super().__init__(app, **kwargs)

    def redraw(self, *_):
        app = self.app
        self.canvas.clear()
        self.zones, self.step_boxes, self.knobs = [], [], []
        x, y, w, h = self.x, self.y, self.width, self.height
        head = dp(28)
        rows = len(app.drum_lanes)
        rh = min(dp(36), (h - head - dp(4)) / max(1, rows))
        name_w = min(dp(92), w * .22)
        left = dp(48) + name_w + dp(4)
        sw = (w - left - dp(4)) / 16.0
        with self.canvas:
            self.box(x, y, w, h, (.17, .20, .23, 1))
            top = y + h - head + dp(2)
            cx = x + dp(4)
            for n in (16, 32, 64):
                self.button(str(n), cx, top, dp(32), head - dp(5),
                            lambda n=n: app.set_rack_length(n), app.rack_len == n)
                cx += dp(35)
            for page in range(app.rack_len // 16):
                self.button('P%d' % (page+1), cx + dp(8), top, dp(30), head - dp(5),
                            lambda p=page: app.set_rack_page(p), app.rack_page == page)
                cx += dp(33)
            self.button('CLR', x + w - dp(40), top, dp(36), head - dp(5), app.clear_drum_steps)
            for row, lane in enumerate(app.drum_lanes):
                ry = y + h - head - (row+1) * rh
                cy = ry + rh/2
                self.button('', x + dp(3), cy - dp(6), dp(10), dp(12),
                            lambda l=lane: app.toggle_drum_mute(l), not lane.get('muted'))
                # volume knob: drag up or down
                kr = min(dp(10), rh*.38)
                kx = x + dp(27)
                Color(.08, .09, .11, 1)
                Ellipse(pos=(kx-kr, cy-kr), size=(2*kr, 2*kr))
                a = math.radians(-135 + 270 * lane.get('volume', .8))
                Color(.55, .90, .45, 1)
                Line(points=[kx, cy, kx + math.sin(a)*kr, cy + math.cos(a)*kr], width=dp(1.2))
                self.knobs.append((kx, cy, dp(14), lane))
                self.button(lane['name'], x + dp(40), ry + dp(2), name_w, rh - dp(4),
                            lambda l=lane: app.audition_lane(l))
                self.button('...', x + dp(42) + name_w, ry + dp(2), dp(8), rh - dp(4),
                            lambda l=lane: app.choose_drum_sample(l))
                for i in range(16):
                    step = app.rack_page*16 + i
                    sx = x + left + i*sw
                    on = lane['steps'][step]
                    red = (i // 4) % 2
                    off = (.36, .22, .24, 1) if red else (.30, .34, .38, 1)
                    lit = (1, .80, .72, 1) if red else (.82, .93, 1, 1)
                    self.box(sx + dp(1), ry + dp(4), sw - dp(2), rh - dp(8), lit if on else off, 2)
                    self.step_boxes.append((sx, ry, sw, rh, lane, step))
            Color(.55, .95, .45, 1)
            self.cursor = Rectangle(pos=(0, 0), size=(0, 0))
        self.cursor_x, self.cursor_w = x + left, sw
        self.cursor_y = y + h - head - dp(2)
        self.show_step(self.playing_step)

    def show_step(self, step):
        """Moves only the playing-step light; no full redraw."""
        self.playing_step = step
        if not hasattr(self, 'cursor'):
            return
        i = step - self.app.rack_page*16
        self.cursor.pos = (self.cursor_x + i*self.cursor_w + dp(1), self.cursor_y)
        self.cursor.size = (self.cursor_w - dp(2), dp(3)) if 0 <= i < 16 else (0, 0)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        touch.grab(self)
        for kx, cy, r, lane in self.knobs:
            if abs(touch.x-kx) <= r and abs(touch.y-cy) <= r:
                touch.ud['knob'] = (lane, touch.y, lane.get('volume', .8))
                return True
        for sx, ry, sw, rh, lane, step in self.step_boxes:
            if sx <= touch.x < sx+sw and ry <= touch.y < ry+rh:
                value = not lane['steps'][step]
                lane['steps'][step] = value
                touch.ud['paint'] = value
                self._pending()
                return True
        action = self.hit(*touch.pos)
        if action:
            action()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        if 'knob' in touch.ud:
            lane, start, volume = touch.ud['knob']
            lane['volume'] = max(0.0, min(1.0, volume + (touch.y-start)/dp(100)))
            self._pending()
        elif 'paint' in touch.ud:
            for sx, ry, sw, rh, lane, step in self.step_boxes:
                if sx <= touch.x < sx+sw and ry <= touch.y < ry+rh:
                    if lane['steps'][step] != touch.ud['paint']:
                        lane['steps'][step] = touch.ud['paint']
                        self._pending()
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        return True


class PerformanceSurface(CanvasPanel):
    """Cubasis style keyboard and 4x4 pads: multi-touch, glide, velocity."""
    WHITE = (0, 2, 4, 5, 7, 9, 11)

    def __init__(self, app, **kwargs):
        self.held = {}
        self.areas = []
        super().__init__(app, **kwargs)

    def redraw(self, *_):
        app = self.app
        self.canvas.clear()
        self.zones, self.areas = [], []
        x, y, w, h = self.x, self.y, self.width, self.height
        head = dp(30)
        down = set(self.held.values())
        with self.canvas:
            self.box(x, y, w, h, (.07, .08, .095, 1))
            top = y + h - head + dp(2)
            bh = head - dp(5)
            keys = app.controller_mode != 'Pad'
            self.button('KEYS', x + dp(4), top, dp(52), bh, lambda: app._set_controller_mode('Keyboard'), keys)
            self.button('PADS', x + dp(59), top, dp(52), bh, lambda: app._set_controller_mode('Pad'), not keys)
            if keys:
                self.button('-', x + w - dp(108), top, dp(32), bh, lambda: app._change_controller_octave(-1))
                self.text('C%d' % app.controller_octave, x + w - dp(56), top + bh/2, 11)
                self.button('+', x + w - dp(36), top, dp(32), bh, lambda: app._change_controller_octave(1))
                self._draw_keys(x, y, w, h - head, down)
            else:
                pw, ph = w / 4.0, (h - head) / 4.0
                accents = ((.08, .70, .72), (.20, .50, .95), (.62, .40, .90), (.95, .55, .22))
                for n in range(16):
                    px, py = x + (n % 4)*pw, y + (n // 4)*ph
                    r, g, b = accents[n // 4]
                    k = 1.0 if n in down else .38
                    self.box(px+dp(2), py+dp(2), pw-dp(4), ph-dp(4), (r*k, g*k, b*k, 1), 6)
                    self.box(px+dp(7), py+ph-dp(6), pw-dp(14), dp(2), (r, g, b, 1), 1)
                    self.text(app.pad_name(n), px + pw/2, py + ph/2, 8)
                    self.areas.append((px, py, pw, ph, n))

    def _draw_keys(self, x, y, w, h, down):
        count = max(8, min(15, int(w / dp(36))))
        kw = w / float(count)
        base = 12 * (self.app.controller_octave + 1)
        whites, blacks = [], []
        for i in range(count):
            midi = base + 12*(i // 7) + self.WHITE[i % 7]
            whites.append((x + i*kw, y, kw, h, midi))
            if i % 7 not in (2, 6) and i < count - 1:
                blacks.append((x + (i+.68)*kw, y + h*.40, kw*.64, h*.60, midi + 1))
        for kx, ky, ww, hh, midi in whites:
            self.box(kx+dp(.8), ky+dp(2), ww-dp(1.6), hh-dp(2),
                     (.25, .78, .86, 1) if midi in down else (.91, .92, .93, 1))
            if midi % 12 == 0:
                self.text('C%d' % (midi//12 - 1), kx + ww/2, ky + dp(11), 8, (.25, .28, .32, 1))
        for kx, ky, ww, hh, midi in blacks:
            self.box(kx, ky, ww, hh, (.02, .02, .03, 1))
            self.box(kx+dp(2), ky+dp(5), ww-dp(4), hh-dp(6),
                     (.12, .55, .65, 1) if midi in down else (.14, .15, .17, 1))
        self.areas = blacks + whites  # black keys win the hit test

    def _area(self, touch):
        for ax, ay, aw, ah, ident in self.areas:
            if ax <= touch.x < ax+aw and ay <= touch.y < ay+ah:
                return ident, (touch.y - ay) / ah
        return None, 0

    def _press(self, touch):
        ident, height = self._area(touch)
        if ident == self.held.get(touch.uid):
            return
        if ident is None:
            self.held.pop(touch.uid, None)
        else:
            self.held[touch.uid] = ident
            # lower on the key = louder, like Cubasis
            self.app.play_controller(ident, max(.25, min(1.0, 1.1 - height*.8)))
        self._pending()

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        touch.grab(self)
        action = self.hit(*touch.pos)
        if action:
            action()
        else:
            self._press(touch)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        if touch.uid in self.held:
            self._press(touch)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        if self.held.pop(touch.uid, None) is not None:
            self._pending()
        return True


def clip(widget):
    """Nothing drawn by the widget or its children may leave its rectangle."""
    with widget.canvas.before:
        StencilPush()
        a = Rectangle(pos=widget.pos, size=widget.size)
        StencilUse()
    with widget.canvas.after:
        StencilUnUse()
        b = Rectangle(pos=widget.pos, size=widget.size)
        StencilPop()

    def follow(w, *_):
        a.pos = b.pos = w.pos
        a.size = b.size = w.size

    widget.bind(pos=follow, size=follow)
    return widget


def set_lit(button, on, color):
    button.flat_style = False
    button.background_color = color if on else (.11, .12, .13, 1)
    button._redraw_skin()


class MixerStrip(CanvasPanel):
    """Cubasis style channel: pan, M/S, R/W, fader + meter, coloured name bar."""
    def __init__(self, app, track, number=0, **kwargs):
        self.track, self.number = track, number
        super().__init__(app, **kwargs)

    def _range(self):
        return (-60.0, 12.0) if self.track else (-36.0, 6.0)

    def redraw(self, *_):
        t, app = self.track, self.app
        self.canvas.clear()
        self.zones = []
        x, y, w, h = self.x, self.y, self.width, self.height
        color = t['color'] if t else (.75, .25, .28, 1)
        name = t['name'] if t else 'MASTER'
        volume = t['volume_db'] if t else app.master_volume_db
        lo, hi = self._range()
        half = (w - dp(9)) / 2.0
        with self.canvas:
            self.box(x, y, w, h, (.13, .14, .16, 1), 2)
            self.box(x, y + h - dp(3), w, dp(3), color, 1)
            self.box(x + dp(2), y + dp(2), w - dp(4), dp(18), color, 2)
            label_text = ('%d  %s' % (self.number, name))[:11] if t else name
            self.text(label_text, x + w/2, y + dp(11), 8, (.04, .05, .06, 1))
            row = y + h - dp(23)
            muted = t['muted'] if t else app.master_muted
            self._key('M', x + dp(3), row, half, muted, (.90, .62, .12, 1), 'muted')
            if t:
                self._key('S', x + dp(6) + half, row, half, t['solo'], (.85, .22, .22, 1), 'solo')
                self._key('R', x + dp(3), row - dp(20), half, t.get('rec_armed'), (.85, .12, .15, 1), 'rec_armed')
                self._key('W', x + dp(6) + half, row - dp(20), half, t.get('automation_write'), (.15, .65, .35, 1), 'automation_write')
                pan = t.get('pan', 0.0)
                self.pan_y = row - dp(33)
                Color(.06, .07, .08, 1)
                Line(points=[x+dp(8), self.pan_y, x+w-dp(8), self.pan_y], width=dp(3))
                Color(.20, .72, .85, 1)
                Line(points=[x+w/2, self.pan_y, x+w/2 + pan*(w/2-dp(8)), self.pan_y], width=dp(2))
                self.text('C' if abs(pan) < .03 else ('L%d' if pan < 0 else 'R%d') % (abs(pan)*100),
                          x + w/2, self.pan_y - dp(9), 7)
            self.fy = y + dp(36)
            self.fh = max(dp(20), (row - dp(50)) - self.fy)
            fx = x + w*.36
            self.box(fx - dp(2), self.fy, dp(4), self.fh, (.04, .045, .05, 1), 2)
            k = (volume - lo) / (hi - lo)
            cap = self.fy + k*self.fh
            self.box(fx - dp(11), cap - dp(6), dp(22), dp(12), (.78, .80, .83, 1), 2)
            self.box(fx - dp(9), cap - dp(1), dp(18), dp(2), color, 1)
            mx = x + w*.70
            self.box(mx, self.fy, dp(8), self.fh, (.04, .05, .05, 1), 1)
            if not muted:
                self.box(mx + dp(1), self.fy + dp(1), dp(6), (self.fh-dp(2))*k*.85, (.25, .80, .40, 1), 1)
            self.text('%.1f dB' % volume, x + w/2, y + dp(28), 7)

    def _key(self, letter, x, y, w, on, color, flag):
        self.box(x, y, w, dp(17), color if on else (.24, .26, .29, 1), 2)
        self.text(letter, x + w/2, y + dp(8.5), 8)
        self.zones.append((x, y, w, dp(17), flag))

    def _drag(self, touch):
        t = self.track
        kind = touch.ud.get('strip')
        if kind == 'pan':
            t['pan'] = max(-1.0, min(1.0, (touch.x - self.x - self.width/2) / (self.width/2 - dp(8))))
        elif kind == 'fader':
            lo, hi = self._range()
            value = lo + (hi-lo) * max(0.0, min(1.0, (touch.y - self.fy) / self.fh))
            dummy = Label()
            if t:
                self.app._set_track_volume(t, value, dummy)
            else:
                self.app._set_master_volume(value, dummy)
        self._pending()

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        t, flag = self.track, self.hit(*touch.pos)
        if flag:
            if t:
                t[flag] = not t.get(flag, False)
            else:
                self.app.master_muted = not self.app.master_muted
            self._pending()
            return True
        if t and abs(touch.y - self.pan_y) <= dp(12):
            touch.ud['strip'] = 'pan'
        elif self.fy - dp(8) <= touch.y <= self.fy + self.fh + dp(8):
            touch.ud['strip'] = 'fader'
        else:
            return True
        touch.grab(self)
        self._drag(touch)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        self._drag(touch)
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        return True


class PlaylistTrackHeader(BoxLayout):
    """Track header supporting long-press then vertical drag to reorder."""
    def __init__(self, app, track, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.track = track
        self._press_event = None
        self._touch_ref = None
        self._dragging = False

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self._touch_ref is None:
            self._touch_ref = touch
            self._dragging = False
            self._press_event = Clock.schedule_once(self._begin_track_drag, .42)
        return super().on_touch_down(touch)

    def _begin_track_drag(self, _dt):
        self._press_event = None
        if self._touch_ref is None:
            return
        self._dragging = True
        try:
            self._touch_ref.grab(self)
        except Exception:
            pass
        self.app.status.text = 'MOVING TRACK: {} — DRAG UP / DOWN'.format(
            self.track.get('name', 'TRACK').upper())

    def on_touch_move(self, touch):
        if touch is self._touch_ref and self._dragging:
            self.app._reorder_track_from_y(self.track, touch.y)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch is self._touch_ref:
            if self._press_event is not None:
                self._press_event.cancel()
                self._press_event = None
            was_dragging = self._dragging
            self._dragging = False
            self._touch_ref = None
            try:
                touch.ungrab(self)
            except Exception:
                pass
            if was_dragging:
                self.app.status.text = 'TRACK ORDER UPDATED'
                return True
        return super().on_touch_up(touch)


class PatternLane(Widget):
    """Cubase-inspired arrange lane with selectable, movable and trimmable clips."""

    HOLD_SECONDS = 0.48
    MIN_CLIP = 1.0 / 64.0

    def __init__(self, track, app, **kwargs):
        super().__init__(**kwargs)
        clip(self)
        self.track = track
        self.app = app
        self.patterns = []
        self.progress = 0.0
        self._hold_event = None
        self._touch = None
        self._gesture = None
        self._clip = None
        self._start_x = 0
        self._original = None
        self._moved = False
        self.bind(pos=self.redraw, size=self.redraw)

    def move_playhead(self):
        if getattr(self, '_head', None) is not None:
            px = self.x + self.width * self.progress
            self._head.points = [px, self.y, px, self.top]

    def redraw(self, *_):
        self.canvas.clear()
        with self.canvas:
            base = self.app._channel_surface(self.track['color'], .22)
            Color(*base)
            Rectangle(pos=self.pos, size=self.size)
            for i in range(BARS + 1):
                x = self.x + self.width * i / float(BARS)
                Color(*GRID)
                Line(points=[x, self.y, x, self.top], width=.8)
            # Timeline subdivisions mirror the selected Piano Roll resolutions.
            for bar in range(BARS):
                for resolution in self.app.active_grid_resolutions:
                    for subdivision in range(1, resolution):
                        frac = (bar + subdivision / float(resolution)) / BARS
                        x = self.x + self.width * frac
                        Color(.28, .32, .38, .9)
                        Line(points=[x, self.y, x, self.top], width=.55)

            for clip in self.patterns:
                x = self.x + self.width * clip['start']
                w = max(dp(5), self.width * clip['length'])
                y, h = self.y + self.height * .10, self.height * .80
                r, g, b, _a = self.track['color']
                Color(r * .82, g * .82, b * .82, 1)
                Rectangle(pos=(x, y), size=(w, h))
                Color(*self.track['color'])
                Rectangle(pos=(x + dp(2), y + dp(2)),
                          size=(max(1, w - dp(4)), max(1, h - dp(4))))
                # Draw waveform detail only for audio clips. MIDI clips use
                # their actual note rectangles below, never decorative vertical bars.
                if clip.get('is_audio'):
                    Color(.88, .93, .96, .72)
                    count = max(3, min(36, int(w / dp(7))))
                    for n in range(count):
                        xx = x + w * (n + .5) / count
                        amp = .16 + .28 * ((n * 17 + len(clip) * 7) % 11) / 11.0
                        Line(points=[xx, y + h * (.5 - amp),
                                     xx, y + h * (.5 + amp)], width=.85)
                if self.app.selected_clip is clip:
                    Color(1, .91, .48, 1)
                    Line(rectangle=(x, y, w, h), width=1.5)
                else:
                    Color(.82, .88, .92, .9)
                    Line(rectangle=(x, y, w, h), width=.8)
                # MIDI clips show the actual note pattern instead of a fake waveform.
                if not clip.get('is_audio'):
                    midi_notes = clip.get('notes', [])
                    if midi_notes:
                        Color(.92, .95, 1, .95)
                        for note in midi_notes:
                            clip_steps = max(1.0, clip.get('length', 1.0 / BARS)
                                             * BARS * self.app.beats_per_bar)
                            nx = x + w * (note.get('start', 0) / clip_steps)
                            nw = max(dp(2), w * (note.get('length', 1) / clip_steps))
                            ny = y + h * ((47 - note.get('row', 0)) / 48.0)
                            nh = max(dp(2), h / 48.0 * 2.2)
                            if nx < x + w and nx + nw > x:
                                Rectangle(pos=(max(x, nx), ny),
                                          size=(max(dp(1), min(x+w, nx+nw)-max(x,nx)), nh))
                # small trim handles
                Color(.94, .96, .98, .9)
                Rectangle(pos=(x, y + h * .30), size=(dp(2), h * .40))
                Rectangle(pos=(x + w - dp(2), y + h * .30), size=(dp(2), h * .40))

            px = self.x + self.width * self.progress
            Color(.98, .98, 1, .95)
            self._head = Line(points=[px, self.y, px, self.top], width=dp(1.3))
            Color(*(GUIDE_SEL if self.app.selected_track is self.track else GUIDE))
            Line(rectangle=(self.x + dp(3), self.y + dp(1),
                                    self.width - dp(6), self.height - dp(2)), width=1)
            Color(.32, .34, .37, 1)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=.8)

    def _quantize(self, value):
        value = max(0.0, min(1.0, value))
        if self.app.snap_enabled:
            value = self.app._snap_musical_units(value * self.app.piano_total_steps) / float(self.app.piano_total_steps)
        return value

    def _clip_at(self, x):
        rel = (x - self.x) / max(1, self.width)
        # Generous touch margin around clip edges for accurate trimming on phones.
        margin = dp(18) / max(1, self.width)
        candidates = [clip for clip in self.patterns
                      if clip['start']-margin <= rel <= clip['start']+clip['length']+margin]
        if not candidates:
            return None
        return min(candidates, key=lambda clip: min(
            abs(rel-clip['start']), abs(rel-(clip['start']+clip['length']))))

    def _finish_hold(self, _dt):
        self._hold_event = None
        if self._touch and not self._clip:
            if not self.app._track_accepts_clips(self.track):
                self.app.status.text = 'CLIPS ONLY ON MIDI / AUDIO TRACKS'
                return
            rel = self._quantize((self._touch.x - self.x) / max(1, self.width))
            clip = {'start': min(rel, 1 - 2.0 / BARS), 'length': 2.0 / BARS,
                    'name': self.track['name'] + ' Clip',
                    'is_audio': self.track['type'] == TRACK_AUDIO,
                    'source_offset': 0.0, 'source_length': 2.0 / BARS,
                    'notes': []}
            self.app._push_undo()
            self.patterns.append(clip)
            self.app.selected_clip = clip
            self.redraw()
            self.app.status.text = 'CLIP CREATED - ' + self.track['name']

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self._touch = touch
        self._start_x = touch.x
        self._moved = False
        self.app.select_track(self.track)
        rel = max(0.0, min(1.0, (touch.x - self.x) / max(1, self.width)))
        self._clip = self._clip_at(touch.x)
        tool = self.app.active_tool
        self._gesture = None
        if self._clip:
            self.app.selected_clip = self._clip
            if (getattr(touch, 'is_double_tap', False)
                    and not self._clip.get('is_audio', False)):
                self.app.open_midi_clip(self._clip)
                touch.grab(self)
                return True
            clip_x = self.x + self.width * self._clip['start']
            clip_right = clip_x + self.width * self._clip['length']
            edge_grab = max(dp(14), min(dp(24), self.width * .035))
            near_left = abs(touch.x - clip_x) <= edge_grab
            near_right = abs(touch.x - clip_right) <= edge_grab
            if tool == 'TRIM' or (tool in ('MOVE', 'SELECT') and (near_left or near_right)):
                if near_left and near_right:
                    self._gesture = 'trim_left' if abs(touch.x - clip_x) < abs(touch.x - clip_right) else 'trim_right'
                else:
                    self._gesture = 'trim_left' if near_left else 'trim_right'
            elif tool in ('MOVE', 'SELECT'):
                self._gesture = 'move'
            elif tool == 'SPLIT':
                self.app.split_clip(self.track, self._clip, rel)
            elif tool == 'DELETE':
                self.app.delete_selected_clip()
        elif tool == 'DRAW':
            if not self.app._track_accepts_clips(self.track):
                self.app.status.text = 'CLIPS ONLY ON MIDI / AUDIO TRACKS'
                return True
            start = self._quantize(rel)
            length = 2.0 / BARS
            clip = {'start': min(start, 1 - length), 'length': length,
                    'name': self.track['name'] + ' Clip',
                    'is_audio': self.track['type'] == TRACK_AUDIO,
                    'source_offset': 0.0, 'source_length': length,
                    'notes': []}
            self.app._push_undo()
            self.patterns.append(clip)
            self.app.selected_clip = clip
            self._clip = clip
            self._gesture = 'created'
            self.app.status.text = 'CLIP CREATED - ' + self.track['name']
            self.redraw()
        else:
            self.app.selected_clip = None
            if tool in ('SELECT', 'MOVE'):
                self._hold_event = Clock.schedule_once(self._finish_hold, self.HOLD_SECONDS)
        touch.grab(self)
        self.redraw()
        return True

    def on_touch_move(self, touch):
        if self._touch is not touch or touch.grab_current is not self:
            return super().on_touch_move(touch)
        if abs(touch.x - self._start_x) > dp(4):
            self._moved = True
            if self._hold_event:
                self._hold_event.cancel()
                self._hold_event = None
        if self._clip and self._gesture in ('move', 'trim_left', 'trim_right') and self._moved:
            if self._original is None:
                self._original = (self._clip['start'], self._clip['length'])
                self.app._push_undo()
            delta = (touch.x - self._start_x) / max(1, self.width)
            old_start, old_len = self._original
            if self._gesture == 'move':
                self._clip['start'] = self._quantize(max(0, min(1 - old_len, old_start + delta)))
            elif self._gesture == 'trim_left':
                right = old_start + old_len
                new_start = self._quantize(max(0, min(right - self.MIN_CLIP, old_start + delta)))
                self._clip['start'] = new_start
                self._clip['length'] = right - new_start
                if self._clip.get('is_audio'):
                    removed = new_start - old_start
                    self._clip['source_offset'] = self._clip.get('source_offset', 0.0) + removed
                    self._clip['source_length'] = max(self.MIN_CLIP,
                        self._clip.get('source_length', old_len) - removed)
            else:
                new_right = self._quantize(max(old_start + self.MIN_CLIP,
                                               min(1, old_start + old_len + delta)))
                self._clip['length'] = new_right - old_start
                if not self._clip.get('is_audio') and self.app.selected_clip is self._clip:
                    self.app._update_midi_editor_length(self._clip)
                if self._clip.get('is_audio'):
                    self._clip['source_length'] = max(self.MIN_CLIP,
                        new_right - old_start)
            self.redraw()
        return True

    def on_touch_up(self, touch):
        if self._touch is touch:
            if self._hold_event:
                self._hold_event.cancel()
                self._hold_event = None
            if not self._moved and self._clip and self.app.active_tool == 'SELECT':
                self.app.status.text = 'SELECTED CLIP - ' + self.track['name']
            elif not self._moved and not self._clip and self.app.active_tool == 'SELECT':
                self.app.status.text = 'SELECTED - ' + self.track['name']
            if touch.grab_current is self:
                touch.ungrab(self)
            self._touch = self._clip = self._gesture = self._original = None
            self.redraw()
            return True
        return super().on_touch_up(touch)


class BarRuler(Widget):
    """Bar numbers drawn on canvas, synced to timeline scroll_x."""

    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        clip(self)
        self.app = app
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *_):
        app = self.app
        sc = getattr(app, 'timeline_scroll', None)
        scroll_x = sc.scroll_x if sc is not None else 0.0
        content_w = app.timeline_w
        viewport = sc.width if sc is not None else self.width
        offset = scroll_x * (viewport - content_w)
        screen_x = lambda fraction: app.timeline_fraction_to_screen_x(fraction, self)

        self.canvas.clear()
        with self.canvas:
            Color(*PANEL_DARK)
            Rectangle(pos=self.pos, size=self.size)
            Color(*GRID)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1)
            if app.loop_end > app.loop_start:
                lx = screen_x(app.loop_start)
                rx = screen_x(app.loop_end)
                if rx >= self.x and lx <= self.right:
                    Color(.20, .85, .45, .80) if app.loop_enabled else Color(.35, .45, .40, .22)
                    Rectangle(pos=(max(self.x, lx), self.y + dp(2)),
                              size=(max(1, min(self.right, rx)-max(self.x,lx)),
                                    self.height-dp(4)))
                    Color(.55, 1, .70, 1) if app.loop_enabled else Color(.45, .55, .50, .45)
                    Line(points=[lx, self.y+dp(2), lx, self.top-dp(2)], width=dp(2))
                    Line(points=[rx, self.y+dp(2), rx, self.top-dp(2)], width=dp(2))

            beats = app.beats_per_bar
            for i in range(BARS + 1):
                cx = screen_x(i / float(BARS))
                if cx < self.x - 40 or cx > self.right + 40:
                    continue
                Color(*GRID)
                Line(points=[cx, self.y, cx, self.top], width=.9)
                if i >= 1:
                    tex = CanvasPanel._textures.get((str(i), 10))
                    if tex is None:
                        lab = CoreLabel(text=str(i), font_size=dp(10))
                        lab.refresh()
                        tex = CanvasPanel._textures[(str(i), 10)] = lab.texture
                    Color(*MUTED)
                    Rectangle(texture=tex,
                              pos=(cx - tex.width / 2, self.y + dp(3)),
                              size=(tex.width, tex.height))
            # Marker ranges live in the top ruler and have two visible drag handles.
            for marker in app.markers:
                mx1 = screen_x(marker['start'])
                mx2 = screen_x(marker['end'])
                left, right = max(self.x, mx1), min(self.right, mx2)
                if right > left:
                    r, g, b, _a = marker['color']
                    Color(r, g, b, .34)
                    Rectangle(pos=(left, self.y + dp(2)),
                              size=(right-left, dp(8)))
                if self.x - dp(8) <= mx1 <= self.right + dp(8):
                    Color(*marker['color'])
                    Rectangle(pos=(mx1-dp(3), self.y+dp(1)), size=(dp(6), dp(11)))
                if self.x - dp(8) <= mx2 <= self.right + dp(8):
                    Color(*marker['color'])
                    Rectangle(pos=(mx2-dp(3), self.y+dp(1)), size=(dp(6), dp(11)))

            # Shared playhead: a visible grab head plus its vertical guide.
            play_x = screen_x(app.playhead)
            if self.x - dp(10) <= play_x <= self.right + dp(10):
                Color(.96, .97, 1, .98)
                Line(points=[play_x, self.y, play_x, self.top], width=dp(1.5))
                Ellipse(pos=(play_x-dp(8), self.top-dp(15)), size=(dp(16), dp(14)))
                Color(.12, .15, .19, 1)
                Ellipse(pos=(play_x-dp(3), self.top-dp(10)), size=(dp(6), dp(5)))
            # Ruler subdivisions mirror the selected Piano Roll resolutions.
            for bar in range(BARS):
                for resolution in app.active_grid_resolutions:
                    for subdivision in range(1, resolution):
                        frac = (bar + subdivision / float(resolution)) / BARS
                        cx = screen_x(frac)
                        if self.x <= cx <= self.right:
                            Color(.30, .34, .40, 1)
                            Line(points=[cx, self.y + dp(2), cx, self.top - dp(2)], width=.55)


    def _timeline_x_to_fraction(self, x):
        sc = getattr(self.app, 'timeline_scroll', None)
        content_w = self.app.timeline_w
        viewport = sc.width if sc is not None else self.width
        offset = sc.scroll_x * (viewport - content_w) if sc is not None else 0
        return max(0.0, min(1.0, (x - self.x - offset) / max(1, content_w)))

    def _snap_fraction(self, value):
        value = max(0.0, min(1.0, value))
        if self.app.snap_enabled:
            value = self.app._snap_musical_units(value * self.app.piano_total_steps) / float(self.app.piano_total_steps)
        return value

    def _loop_x(self, fraction):
        sc = getattr(self.app, 'timeline_scroll', None)
        content_w = self.app.timeline_w
        viewport = sc.width if sc is not None else self.width
        offset = sc.scroll_x * (viewport - content_w) if sc is not None else 0
        return self.x + offset + content_w * fraction

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        value = self._snap_fraction(self._timeline_x_to_fraction(touch.x))
        # Marker hit testing: either edge resizes, the filled range moves.
        for marker in reversed(self.app.markers):
            a, b = self._loop_x(marker['start']), self._loop_x(marker['end'])
            tol = dp(12)
            if self.y <= touch.y <= self.y + dp(15):
                if abs(touch.x-a) <= tol:
                    self.app.selected_marker = marker
                    # Selecting or dragging a ruler marker must not open/focus
                    # the marker-name TextInput or summon the Android keyboard.
                    self.app._marker_drag = ('start', marker, value, marker['start'], marker['end'])
                    self.app._playhead_drag = False
                    touch.grab(self); self.redraw(); return True
                if abs(touch.x-b) <= tol:
                    self.app.selected_marker = marker
                    # Selecting or dragging a ruler marker must not open/focus
                    # the marker-name TextInput or summon the Android keyboard.
                    self.app._marker_drag = ('end', marker, value, marker['start'], marker['end'])
                    self.app._playhead_drag = False
                    touch.grab(self); self.redraw(); return True
                if a <= touch.x <= b:
                    self.app.selected_marker = marker
                    # Selecting or dragging a ruler marker must not open/focus
                    # the marker-name TextInput or summon the Android keyboard.
                    self.app._marker_drag = ('move', marker, value, marker['start'], marker['end'])
                    self.app._playhead_drag = False
                    touch.grab(self); self.redraw(); return True

        play_x = self._loop_x(self.app.playhead)
        # The large top grip is easy to grab; tapping elsewhere seeks immediately
        # whenever loop editing is not enabled.
        if abs(touch.x-play_x) <= dp(15) and touch.y >= self.top-dp(19):
            self.app._playhead_drag = True
            self.app._marker_drag = None
            touch.grab(self); return True
        if not self.app.loop_enabled or touch.y > self.y + dp(15):
            self.app.playhead = value
            self.redraw()
            self.app._refresh_playhead_views()
            self.app.status.text = 'PLAYHEAD: BAR {:.2f}'.format(value*BARS+1)
            self.app._playhead_drag = True
            touch.grab(self)
            return True

        a, b = self._loop_x(self.app.loop_start), self._loop_x(self.app.loop_end)
        tol = dp(13)
        if abs(touch.x-a) <= tol:
            mode = 'start'
        elif abs(touch.x-b) <= tol:
            mode = 'end'
        elif min(a,b) <= touch.x <= max(a,b):
            mode = 'move'
        else:
            mode = 'new'
        if mode == 'new':
            self.app.loop_start = value
            self.app.loop_end = min(1.0, value + 1.0/BARS)
            mode = 'end'
        self.app._loop_drag = (mode, value, self.app.loop_start, self.app.loop_end)
        touch.grab(self)
        self.redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        value = self._snap_fraction(self._timeline_x_to_fraction(touch.x))
        if self.app._playhead_drag:
            self.app.playhead = value
            self.redraw()
            self.app._refresh_playhead_views()
            return True
        if self.app._marker_drag:
            mode, marker, anchor, old_a, old_b = self.app._marker_drag
            if mode == 'start':
                marker['start'] = max(0.0, min(value, marker['end'] - 1.0/BARS))
            elif mode == 'end':
                marker['end'] = min(1.0, max(value, marker['start'] + 1.0/BARS))
            else:
                width = old_b-old_a
                a = max(0.0, min(1.0-width, old_a + value-anchor))
                marker['start'], marker['end'] = a, a+width
            self.redraw()
            return True
        drag = self.app._loop_drag
        if not drag:
            return True
        mode, anchor, old_a, old_b = drag
        if mode == 'start':
            self.app.loop_start = min(value, self.app.loop_end - 1.0/BARS)
        elif mode == 'end':
            self.app.loop_end = max(value, self.app.loop_start + 1.0/BARS)
        elif mode == 'move':
            delta = value-anchor
            width = old_b-old_a
            a = max(0.0, min(1.0-width, old_a+delta))
            self.app.loop_start, self.app.loop_end = a, a+width
        self.app.loop_start=max(0.0,self.app.loop_start)
        self.app.loop_end=min(1.0,self.app.loop_end)
        self.redraw()
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            if self.app._playhead_drag:
                self.app._playhead_drag = False
            if self.app._marker_drag:
                self.app._marker_drag = None
                if self.app.mixer_open and self.app.bottom_tab == 'Marker':
                    self.app._rebuild_mixer()
            self.app._loop_drag = None
            self.redraw()
            return True
        return super().on_touch_up(touch)


class BottomPanelResizeHandle(Widget):
    """Touch handle for manually resizing the bottom workspace dock."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self._drag_y = None
        self._start_height = None
        with self.canvas:
            Color(.34, .39, .46, 1)
            self._bar = Rectangle(pos=self.pos, size=self.size)
            Color(.78, .82, .86, .95)
            self._grip = Line(points=[0, 0, 0, 0], width=dp(1.4))
        self.bind(pos=self._sync_bar, size=self._sync_bar)

    def _sync_bar(self, *_):
        self._bar.pos = self.pos
        self._bar.size = self.size
        cx = self.x + self.width * .5
        cy = self.center_y
        self._grip.points = [cx-dp(9), cy+dp(2), cx, cy-dp(3),
                             cx+dp(9), cy+dp(2)]

    def on_touch_down(self, touch):
        if self.opacity <= 0 or not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self._drag_y = touch.y
        self._start_height = self.app.bottom_mixer.height
        touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self or self._drag_y is None:
            return super().on_touch_move(touch)
        delta = touch.y - self._drag_y
        new_height = max(dp(120), min(Window.height * .74, self._start_height + delta))
        self.app.bottom_mixer.height = new_height
        self.app.mixer_height = new_height
        self.app.bottom_mixer.opacity = 1
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self._drag_y = None
            self._start_height = None
            return True
        return super().on_touch_up(touch)


class PianoKeyRail(Widget):
    """Keyboard labels/keys in a separate vertically synchronized, fixed side rail."""
    def __init__(self, app, rows_count=48, ruler_height=30, **kwargs):
        super().__init__(**kwargs)
        clip(self)
        self.app = app
        self.rows_count = rows_count
        self.ruler_height = dp(ruler_height)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *_):
        self.canvas.clear()
        rh = max(1.0, (self.height - self.ruler_height) / float(self.rows_count))
        with self.canvas:
            Color(.12, .14, .17, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(.16, .18, .22, 1) if not self.app.loop_enabled else Color(.12, .42, .27, 1)
            Rectangle(pos=(self.x + dp(2), self.top - self.ruler_height + dp(3)),
                      size=(max(1, self.width - dp(4)), self.ruler_height - dp(6)))
            loop_lab = CoreLabel(text='LOOP', font_size=dp(8), color=(1, 1, 1, 1))
            loop_lab.refresh()
            Color(1, 1, 1, 1)
            Rectangle(texture=loop_lab.texture,
                      pos=(self.x + (self.width-loop_lab.texture.width)/2,
                           self.top-self.ruler_height + (self.ruler_height-loop_lab.texture.height)/2),
                      size=loop_lab.texture.size)
            names = ['C', 'B', 'A#', 'A', 'G#', 'G', 'F#', 'F', 'E', 'D#', 'D', 'C#']
            for r in range(self.rows_count):
                y = self.y + (self.rows_count - 1 - r) * rh
                note_name = names[r % 12] + str((84 - r) // 12 - 1)
                black = '#' in note_name
                Color(*((.11, .13, .16, 1) if black else (.23, .25, .28, 1)))
                Rectangle(pos=(self.x, y), size=(self.width, rh))
                lab = CoreLabel(text=note_name, font_size=dp(8), color=(.9, .92, .95, 1))
                lab.refresh()
                Color(.9, .92, .95, 1)
                Rectangle(texture=lab.texture,
                          pos=(self.x + dp(3), y + (rh-lab.texture.height)/2),
                          size=lab.texture.size)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and touch.y >= self.top-self.ruler_height:
            self.app.toggle_loop()
            self.redraw()
            return True
        return super().on_touch_down(touch)


class PianoDockRuler(Widget):
    """Fixed horizontal bar ruler for the dock Piano Roll; it never vertical-scrolls."""
    def __init__(self, app, editor, scroll, **kwargs):
        super().__init__(**kwargs)
        clip(self)
        self.app, self.editor, self.scroll = app, editor, scroll
        self.bind(pos=self.redraw, size=self.redraw)
        scroll.bind(scroll_x=lambda *_: self.redraw())
        editor.bind(size=lambda *_: self.redraw())

    def redraw(self, *_):
        self.canvas.clear()
        total = max(1.0, float(self.editor.steps))
        bar = max(.001, self.app.beats_per_bar)
        content_w = max(1.0, float(self.editor.width))
        viewport_w = max(1.0, float(self.scroll.width))
        offset = max(0.0, content_w - viewport_w) * self.scroll.scroll_x
        with self.canvas:
            Color(.12, .14, .17, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(.25, .29, .34, 1)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=.8)
            count = int(total / bar) + 1
            for index in range(count + 1):
                x = self.x + (index * bar / total) * content_w - offset
                if self.x <= x <= self.right:
                    Color(.72, .77, .83, .9)
                    Line(points=[x, self.y, x, self.top], width=1)
                    if index < count:
                        lab = CoreLabel(text=str(index + 1), font_size=dp(9),
                                        color=(.94, .96, .98, 1))
                        lab.refresh()
                        Rectangle(texture=lab.texture,
                                  pos=(x + dp(3), self.y + dp(4)),
                                  size=lab.texture.size)
            if self.app.loop_end > self.app.loop_start:
                left = self.x + self.app.loop_start * content_w - offset
                right = self.x + self.app.loop_end * content_w - offset
                if right > self.x and left < self.right:
                    Color(.18, .52, .35, .28)
                    Rectangle(pos=(max(self.x, left), self.y + dp(2)),
                              size=(max(1, min(self.right, right) - max(self.x, left)),
                                    self.height - dp(4)))
                    Color(.40, .86, .58, 1)
                    for edge in (left, right):
                        if self.x - dp(4) <= edge <= self.right + dp(4):
                            Line(points=[edge, self.y + dp(1), edge, self.top - dp(1)],
                                 width=dp(1.5))


class PianoRollEditor(Widget):
    """Scrollable, editable piano roll with independent move/length/velocity tools."""

    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        clip(self)
        self.app = app
        self.notes = []
        self.rows_count = 48
        self.steps = app.piano_total_steps
        self.tool = 'DRAW'
        self._gesture_note = None
        self._gesture_start = None
        self._gesture_touch = None
        self._gesture_mode = None
        self.selected_note = None
        self.selected_notes = []
        self._group_gesture = []
        self._loop_drag = None
        self.external_ruler = False
        self.show_keys = True
        self.bind(pos=self.redraw, size=self.redraw)

    def _geometry(self):
        key_w, ruler_h = (dp(42) if self.show_keys else 0), (0 if self.external_ruler else dp(30))
        grid_x, grid_y = self.x + key_w, self.y
        grid_w, grid_h = max(1, self.width-key_w), max(1, self.height-ruler_h)
        return key_w, ruler_h, grid_x, grid_y, grid_w, grid_h, grid_w/self.steps, grid_h/self.rows_count

    def _snap_step(self, value):
        value = max(0.0, min(float(self.steps), value))
        return max(0.0, min(float(self.steps), self.app._snap_musical_units(value)))

    def redraw(self, *_):
        self.canvas.clear()
        key_w, ruler_h, gx, gy, gw, gh, sw, rh = self._geometry()
        with self.canvas:
            Color(.045, .052, .064, 1)
            Rectangle(pos=self.pos, size=self.size)
            if not self.external_ruler:
                # Measure ruler and loop range
                Color(.22, .25, .31, 1)
                Rectangle(pos=(gx, self.top-ruler_h), size=(gw, ruler_h))
                # Loop control is drawn in the fixed PianoKeyRail when keys are detached.
                if self.show_keys:
                    Color(.12, .42, .27, 1) if self.app.loop_enabled else Color(.16, .18, .22, 1)
                    Rectangle(pos=(self.x+dp(2),self.top-ruler_h+dp(3)),size=(key_w-dp(4),ruler_h-dp(6)))
                    loop_lab=CoreLabel(text='LOOP',font_size=dp(8),color=(1,1,1,1)); loop_lab.refresh()
                    Color(.95,.97,.98,1)
                    Rectangle(texture=loop_lab.texture,pos=(self.x+(key_w-loop_lab.texture.width)/2,
                        self.top-ruler_h+(ruler_h-loop_lab.texture.height)/2),size=loop_lab.texture.size)
                if self.app.loop_end > self.app.loop_start:
                    lx = gx + self.app.loop_start * gw
                    rx = gx + self.app.loop_end * gw
                    Color(.18, .52, .35, .34)
                    Rectangle(pos=(lx, self.top-ruler_h+dp(2)),
                              size=(max(dp(2), rx-lx), ruler_h-dp(4)))
                    Color(.38, .88, .59, 1)
                    Line(points=[lx, self.top-ruler_h, lx, self.top], width=dp(2))
                    Line(points=[rx, self.top-ruler_h, rx, self.top], width=dp(2))
                beats_per_bar = self.app.beats_per_bar
                for bar in range(BARS + 1):
                    x = gx + bar * beats_per_bar * sw
                    if x <= gx + gw:
                        Color(.72, .76, .82, .8)
                        Line(points=[x, self.top-ruler_h, x, self.top], width=1)
                        if bar < BARS:
                            lab = CoreLabel(text=str(bar+1), font_size=dp(10), color=(1,1,1,1))
                            lab.refresh()
                            Rectangle(texture=lab.texture, pos=(x+dp(3), self.top-ruler_h+dp(5)), size=lab.texture.size)
            names = ['C','B','A#','A','G#','G','F#','F','E','D#','D','C#']
            for r in range(self.rows_count):
                y = gy + (self.rows_count-1-r)*rh
                note_name = names[r%12] + str(6-r//12)
                if self.show_keys:
                    black = '#' in note_name
                    Color(*((.11,.13,.16,1) if black else (.23,.25,.28,1)))
                    Rectangle(pos=(self.x,y), size=(key_w,rh))
                    lab = CoreLabel(text=note_name, font_size=dp(8), color=(.9,.92,.95,1)); lab.refresh()
                    Color(.9,.92,.95,1)
                    Rectangle(texture=lab.texture, pos=(self.x+dp(3),y+(rh-lab.texture.height)/2), size=lab.texture.size)
                # Each horizontal pitch lane mirrors its matching piano key:
                # natural (white) notes get a lighter lane; sharps/flats get a dark lane.
                if '#' in note_name:
                    Color(.065, .078, .095, 1)
                    Rectangle(pos=(gx, y), size=(gw, rh))
                    Color(.16, .19, .23, 1)
                else:
                    Color(.19, .21, .24, 1)
                    Rectangle(pos=(gx, y), size=(gw, rh))
                    Color(.43, .46, .50, 1)
                Line(points=[gx, y, gx + gw, y], width=.55)
            # Draw only the selected resolutions; multi mode overlays their lines.
            bar_unit = self.app.beats_per_bar
            active_resolutions = self.app.active_grid_resolutions
            line_positions = set()
            for resolution in active_resolutions:
                unit = bar_unit / float(resolution)
                if self.app.triplet_enabled:
                    unit *= 2.0 / 3.0
                count = int(self.steps / max(.0001, unit))
                for index in range(count + 1):
                    line_positions.add(round(min(float(self.steps), index * unit), 6))
            for step in sorted(line_positions):
                x = gx + step*sw
                is_bar = abs((step / max(.001, bar_unit)) - round(step / max(.001, bar_unit))) < .001
                Color(*((.58,.64,.72,1) if is_bar else (.30,.34,.40,1)))
                Line(points=[x,gy,x,gy+gh], width=1.15 if is_bar else .65)
            for note in self.notes:
                x = gx + note['start']*sw
                y = gy + (self.rows_count-1-note['row'])*rh + dp(2)
                w = max(dp(5), note['length']*sw-dp(2)); h=max(dp(5),rh-dp(4))
                vel = max(0.0,min(1.0,note.get('velocity',.8)))
                selected = (note in self.selected_notes) or (note is self.selected_note)
                if selected:
                    Color(.13,.25,.34,1)
                else:
                    Color(.32+.42*vel,.12+.22*vel,.18+.22*vel,1)
                Rectangle(pos=(x,y),size=(w,h))
                Color(.35,.82,1,1) if selected else Color(.93,.55,.60,1)
                Line(rectangle=(x,y,w,h),width=dp(1.8) if selected else .8)
                # visible resize grip at the note's right edge
                Color(1,.78,.78,.95); Line(points=[x+w-dp(3),y+dp(2),x+w-dp(3),y+h-dp(2)],width=dp(1.2))
            px = gx + (self.app.playhead % 1.0)*gw
            Color(.96,.97,1,.92); Line(points=[px,gy,px,self.top],width=dp(1.2))

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        key_w, ruler_h, gx, gy, gw, gh, sw, rh = self._geometry()
        if not self.external_ruler and touch.y > self.top-ruler_h:
            if touch.x < gx:
                self.app.toggle_loop()
                return True
            a = gx + self.app.loop_start*gw
            b = gx + self.app.loop_end*gw
            tol = dp(13)
            if abs(touch.x-a) <= tol:
                mode = 'start'
            elif abs(touch.x-b) <= tol:
                mode = 'end'
            elif a <= touch.x <= b:
                mode = 'move'
            else:
                mode = 'new'
            value = self._snap_step((touch.x-gx)/gw*self.steps)/float(self.steps)
            if mode == 'new':
                self.app.loop_start=value
                self.app.loop_end=min(1.0,value+1.0/self.steps)
                mode='end'
            self._loop_drag=(mode,value,self.app.loop_start,self.app.loop_end)
            self._gesture_touch=touch
            touch.grab(self)
            self.redraw()
            return True
        if touch.x < gx:
            return True
        step_f = max(0.0,min(float(self.steps),(touch.x-gx)/sw))
        step = min(self.steps-1,int(step_f))
        row_bottom = max(0,min(self.rows_count-1,int((touch.y-gy)/rh)))
        row = self.rows_count-1-row_bottom
        hit = None
        for note in reversed(self.notes):
            if note['row']==row and note['start'] <= step_f <= note['start']+note['length']:
                hit=note; break
        tool = self.tool
        if tool == 'SELECT':
            modifiers = getattr(touch, 'modifiers', []) or []
            multi = ('ctrl' in modifiers or 'meta' in modifiers or 'shift' in modifiers)
            if hit and multi:
                if hit in self.selected_notes:
                    self.selected_notes.remove(hit)
                else:
                    self.selected_notes.append(hit)
                self.selected_note = hit
            elif hit:
                if hit not in self.selected_notes:
                    self.selected_notes = [hit]
                self.selected_note = hit
            else:
                self.selected_notes = []
                self.selected_note = None
            if hit:
                self.app.last_note_template = {k:v for k,v in hit.items() if k not in ('row','start','length')}
                self._gesture_note=hit
                self._gesture_start=(touch.x,touch.y,hit['row'],hit['start'],hit['length'],hit.get('velocity',.8))
                self._group_gesture=[(n,n['row'],n['start']) for n in self.selected_notes] if len(self.selected_notes)>1 else []
                note_right = gx + (hit['start'] + hit['length'])*sw
                note_left = gx + hit['start']*sw
                if abs(touch.x-note_right) <= dp(11):
                    self._gesture_mode = 'resize'
                elif abs(touch.x-note_left) <= dp(11):
                    self._gesture_mode = 'resize_left'
                else:
                    self._gesture_mode = 'move'
                self._gesture_touch=touch
                touch.grab(self)
        elif tool == 'DRAW':
            if not hit:
                start = self._snap_step(step_f)
                inherited = dict(getattr(self.app, 'last_note_template', {'velocity':.8}))
                inherited.update({'row':row,'start':start,'length':self.app.grid_unit})
                self.notes.append(inherited)
                hit=self.notes[-1]
                self.app.last_note_template = {k:v for k,v in hit.items() if k not in ('row','start','length')}
            self.selected_note = hit
            self.selected_notes = [hit] if hit else []
            if hit:
                self.app.last_note_template = {k:v for k,v in hit.items() if k not in ('row','start','length')}
                self._gesture_note=hit
                self._gesture_start=(touch.x,touch.y,hit['row'],hit['start'],hit['length'],hit.get('velocity',.8))
                self._gesture_mode = 'move'
                self._gesture_touch=touch
                touch.grab(self)
        elif tool=='ERASE':
            if hit:
                self.notes.remove(hit)
                if self.selected_note is hit: self.selected_note=None
        elif tool in ('MOVE_V','MOVE_H','LENGTH','VELOCITY'):
            if hit:
                self.selected_note=hit
                self._gesture_note=hit
                self._gesture_start=(touch.x,touch.y,hit['row'],hit['start'],hit['length'],hit.get('velocity',.8))
                self._gesture_mode = tool.lower()
                self._gesture_touch=touch
                touch.grab(self)
        self.redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self or self._gesture_touch is not touch:
            return super().on_touch_move(touch)
        if self._loop_drag is not None:
            _kw,_rh,gx,_gy,gw,_gh,_sw,_rowh=self._geometry()
            mode,anchor,old_a,old_b=self._loop_drag
            value=self._snap_step((touch.x-gx)/gw*self.steps)/float(self.steps)
            if mode=='start': self.app.loop_start=min(value,self.app.loop_end-1.0/self.steps)
            elif mode=='end': self.app.loop_end=max(value,self.app.loop_start+1.0/self.steps)
            elif mode=='move':
                width=old_b-old_a; a=max(0.0,min(1.0-width,old_a+value-anchor))
                self.app.loop_start,self.app.loop_end=a,a+width
            self.app.loop_start=max(0.0,self.app.loop_start); self.app.loop_end=min(1.0,self.app.loop_end)
            self.redraw(); return True
        if self._gesture_note is not None and self._gesture_start:
            sx,sy,oldrow,oldstart,oldlen,oldvel=self._gesture_start
            _kw,_rh,_gx,_gy,_gw,_gh,sw,rh=self._geometry()
            dx=(touch.x-sx)/sw; dy=(touch.y-sy)/rh
            n=self._gesture_note
            if self.tool=='SELECT' and self._gesture_mode=='resize':
                new_len=max(self.app.grid_unit,self.app._snap_duration(oldlen+dx))
                n['length']=min(float(self.steps)-oldstart,new_len)
            elif self.tool=='SELECT' and self._gesture_mode=='resize_left':
                end_pos = oldstart + oldlen
                new_start = max(0.0, min(end_pos-self.app.grid_unit, self._snap_step(oldstart+dx)))
                n['start'] = new_start
                n['length'] = end_pos-new_start
            elif self.tool=='DRAW' or self.tool=='SELECT':
                # Move all selected notes together while preserving their spacing.
                if self.tool == 'SELECT' and self._group_gesture and self._gesture_mode == 'move':
                    min_dx = max(-start for _item,_row,start in self._group_gesture)
                    max_dx = min(self.steps-_item['length']-start for _item,_row,start in self._group_gesture)
                    delta_x = max(min_dx, min(max_dx, self._snap_step(oldstart+dx)-oldstart))
                    min_dy = max(-row0 for _item,row0,_start in self._group_gesture)
                    max_dy = min(self.rows_count-1-row0 for _item,row0,_start in self._group_gesture)
                    delta_y = max(min_dy, min(max_dy, round(dy)))
                    for item,row0,start0 in self._group_gesture:
                        item['start'] = start0 + delta_x
                        item['row'] = row0 - delta_y
                else:
                    n['start']=max(0,min(self.steps-n['length'],self._snap_step(oldstart+dx)))
                    n['row']=max(0,min(self.rows_count-1,oldrow-round(dy)))
            elif self.tool=='MOVE_V':
                n['row']=max(0,min(self.rows_count-1,oldrow-round(dy)))
            elif self.tool=='MOVE_H':
                n['start']=max(0,min(self.steps-n['length'],self._snap_step(oldstart+dx)))
            elif self.tool=='LENGTH':
                new_len=max(self.app.grid_unit,self.app._snap_duration(oldlen+dx))
                n['length']=min(float(self.steps)-oldstart,new_len)
            elif self.tool=='VELOCITY':
                n['velocity']=max(0.0,min(1.0,oldvel+dy/self.rows_count))
            self.redraw()
        return True

    def on_touch_up(self, touch):
        if self._gesture_touch is touch:
            if touch.grab_current is self: touch.ungrab(self)
            if self.selected_note is not None:
                self.app.last_note_template = {k:v for k,v in self.selected_note.items() if k not in ('row','start','length')}
            self.app._sync_piano_notes_to_clip()
            self._gesture_touch=None; self._gesture_note=None; self._gesture_start=None; self._gesture_mode=None; self._group_gesture=[]; self._loop_drag=None
            return True
        return super().on_touch_up(touch)


class PianoFullscreenRuler(Widget):
    """Fixed ruler whose bar lines share the Piano Roll grid's exact scroll geometry."""
    KEY_W = 42

    def __init__(self, app, editor, scroll, **kwargs):
        super().__init__(**kwargs)
        clip(self)
        self.app, self.editor, self.scroll = app, editor, scroll
        self._loop_drag = None
        self.bind(pos=self.redraw, size=self.redraw)
        scroll.bind(scroll_x=lambda *_: self.redraw())
        editor.bind(size=lambda *_: self.redraw(), pos=lambda *_: self.redraw())

    def _metrics(self):
        key_w=dp(self.KEY_W)
        content_w=max(1.0,self.editor.width-key_w)
        viewport_w=max(1.0,self.scroll.width-key_w)
        # Kivy ScrollView: scroll_x=0 is the left edge and scroll_x=1 is
        # the right edge. Use the exact child-minus-viewport displacement
        # so the fixed ruler follows the piano grid in the same direction.
        offset=max(0.0,content_w-viewport_w)*self.scroll.scroll_x
        return key_w,content_w,offset

    def _x_for(self, fraction):
        key_w,content_w,offset=self._metrics()
        return self.x+key_w+fraction*content_w-offset

    def _fraction_at(self,x):
        key_w,content_w,offset=self._metrics()
        return max(0.0,min(1.0,(x-(self.x+key_w)+offset)/content_w))

    def _snap(self,value):
        if not self.app.snap_enabled:
            return value
        units=value*self.app.piano_total_steps
        return self.app._snap_musical_units(units)/float(self.app.piano_total_steps)

    def redraw(self, *_):
        self.canvas.clear()
        key_w,content_w,offset=self._metrics()
        grid_x=self.x+key_w
        with self.canvas:
            Color(.12,.14,.17,1); Rectangle(pos=self.pos,size=self.size)
            Color(.18,.21,.25,1); Rectangle(pos=(self.x,self.y),size=(key_w,self.height))
            Color(.16,.19,.23,1) if not self.app.loop_enabled else Color(.12,.42,.27,1)
            Rectangle(pos=(self.x+dp(3),self.y+dp(3)),size=(key_w-dp(6),self.height-dp(6)))
            lab=CoreLabel(text='LOOP',font_size=dp(8),color=(1,1,1,1)); lab.refresh()
            Color(1,1,1,1); Rectangle(texture=lab.texture,pos=(self.x+(key_w-lab.texture.width)/2,self.y+(self.height-lab.texture.height)/2),size=lab.texture.size)
            Color(.25,.29,.34,1); Rectangle(pos=(grid_x,self.y),size=(max(1,self.width-key_w),self.height))
            for bar in range(BARS + 1):
                x=grid_x+(bar/float(BARS))*content_w-offset
                if grid_x-dp(1)<=x<=self.right:
                    Color(.76,.80,.85,.9); Line(points=[x,self.y,x,self.top],width=1)
                    if bar<BARS:
                        t=CoreLabel(text=str(bar+1),font_size=dp(10),color=(.96,.97,.99,1)); t.refresh()
                        Rectangle(texture=t.texture,pos=(x+dp(3),self.y+(self.height-t.texture.height)/2),size=t.texture.size)
            play_x = self._x_for(self.app.playhead)
            if grid_x <= play_x <= self.right:
                Color(.98, .98, 1, .96)
                Line(points=[play_x, self.y, play_x, self.top], width=dp(1.4))
            a=self._x_for(self.app.loop_start); b=self._x_for(self.app.loop_end)
            if self.app.loop_end>self.app.loop_start:
                left=max(grid_x,a); right=min(self.right,b)
                if right>left:
                    Color(.18,.55,.36,.30); Rectangle(pos=(left,self.y+dp(2)),size=(right-left,self.height-dp(4)))
                Color(.42,.9,.62,1)
                for x in (a,b):
                    if grid_x-dp(5)<=x<=self.right+dp(5):
                        Line(points=[x,self.y,x,self.top],width=dp(2.5))
                        # draggable endpoint grip
                        Rectangle(pos=(x-dp(3),self.y+dp(2)),size=(dp(6),self.height-dp(4)))

    def on_touch_down(self,touch):
        if not self.collide_point(*touch.pos): return super().on_touch_down(touch)
        key_w,_,_=self._metrics()
        if touch.x<self.x+key_w:
            self.app.toggle_loop(); self.redraw(); return True
        a=self._x_for(self.app.loop_start); b=self._x_for(self.app.loop_end); tol=dp(14)
        if abs(touch.x-a)<=tol: mode='start'
        elif abs(touch.x-b)<=tol: mode='end'
        elif a<=touch.x<=b: mode='move'
        else: mode='new'
        value=self._snap(self._fraction_at(touch.x))
        if mode=='new':
            self.app.loop_start=value; self.app.loop_end=min(1.0,value+1.0/float(self.app.piano_total_steps)); mode='end'
        self._loop_drag=(mode,value,self.app.loop_start,self.app.loop_end)
        touch.grab(self); self.redraw(); return True

    def on_touch_move(self,touch):
        if touch.grab_current is not self or self._loop_drag is None: return super().on_touch_move(touch)
        mode,anchor,old_a,old_b=self._loop_drag
        value=self._snap(self._fraction_at(touch.x))
        if mode=='start': self.app.loop_start=min(value,self.app.loop_end-1.0/float(self.app.piano_total_steps))
        elif mode=='end': self.app.loop_end=max(value,self.app.loop_start+1.0/float(self.app.piano_total_steps))
        elif mode=='move':
            width=old_b-old_a; a=max(0.0,min(1.0-width,old_a+value-anchor))
            self.app.loop_start,self.app.loop_end=a,a+width
        self.app.loop_start=max(0.0,self.app.loop_start); self.app.loop_end=min(1.0,self.app.loop_end)
        self.redraw(); return True

    def on_touch_up(self,touch):
        if touch.grab_current is self:
            touch.ungrab(self); self._loop_drag=None; self.redraw(); return True
        return super().on_touch_up(touch)


# enter part2
class SamplerWaveform(Widget):
    """Lightweight waveform preview for PCM WAV files."""
    def __init__(self, peaks=None, **kwargs):
        super().__init__(**kwargs)
        self.peaks = peaks or []
        self.bind(pos=self.redraw, size=self.redraw)
        self.redraw()

    def redraw(self, *_):
        self.canvas.clear()
        with self.canvas:
            Color(.12, .15, .18, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(.32, .68, .78, 1)
            if self.peaks and self.width > 2 and self.height > 2:
                mid = self.center_y
                step = max(1, int(len(self.peaks) / max(1, int(self.width / dp(2)))))
                pts = []
                for i in range(0, len(self.peaks), step):
                    x = self.x + (i / max(1, len(self.peaks)-1)) * self.width
                    amp = min(1.0, max(0.0, self.peaks[i])) * self.height * .43
                    pts.extend([x, mid-amp, x, mid+amp])
                if len(pts) >= 4:
                    Line(points=pts, width=1.0)
            else:
                Color(.38, .42, .46, 1)
                Line(points=[self.x, self.center_y, self.right, self.center_y], width=1)


class PocketDAW(App):
    def build(self):
        self.title = 'KAWEX v0.30'
        self.bpm = 118
        self.is_playing = False
        self._clock = None
        self.playhead = 0.0
        self.tracks = []
        self.rows = []
        self.track_buttons = []
        self.selected_track = None
        self.left_open = True
        self.side_open = False
        self.right_open = True
        self.mixer_open = False
        self.right_tab = 'METER'
        self.bottom_tab = 'Mixer'
        self.controller_mode = 'Keyboard'
        self.controller_octave = 4
        self.controller_velocity = 100
        self.sampler_sound = None
        self.sampler_path = ''
        self.sampler_peaks = []
        self.sampler_settings = {'start': 0.0, 'end': 1.0, 'pitch': 0.0, 'speed': 1.0,
                                 'loop': False, 'reverse': False, 'attack': .01,
                                 'decay': .20, 'sustain': .80, 'release': .25,
                                 'cutoff': 18000, 'resonance': .1, 'slices': 8}
        self.mixer_width_mode = 'normal'
        self.mixer_height = dp(240)
        self.piano_editor = None
        self.piano_tool = 'DRAW'
        self.piano_view_locked = False
        self.piano_view_mode = 'PIANO'
        self.rack_len, self.rack_page, self._last_rack_step = 16, 0, -1
        self.drum_lanes = [
            {'name': name, 'sample': '', 'steps': [False] * 64, 'muted': False}
            for name in ('KICK', 'SNARE', 'CLAP', 'HI-HAT', 'PERC')
        ]
        self.fullscreen_layer = None
        self.fullscreen_scroll = None
        self.fullscreen_controls = None
        self.fullscreen_workspace = None
        self.piano_tool_buttons = {}
        self.piano_snap_button = None
        self.fullscreen_ruler = None
        self.master_muted = False
        self.master_volume_db = 0.0
        self.follow_playhead = False
        self.all_tracks_muted = False
        self.zoom = 1.0
        self.vertical_zoom = 1.0
        self.loop_enabled = False
        self.click_on = self.count_in = False
        self._count_event, self._last_beat, self._taps = None, -1, []
        self.loop_start = 0.0
        self.loop_end = 2.0 / BARS
        self._loop_drag = None
        self.markers = []
        self.selected_marker = None
        self._marker_drag = None
        self._playhead_drag = False
        self._marker_serial = 0
        self.piano_zoom_x = 1.0
        self.piano_zoom_y = 1.0
        self.timeline_w = BASE_TIMELINE_W
        self._sync_guard = False
        self.active_tool = 'SELECT'
        self.snap_enabled = True
        self.time_sig_num = 4
        self.time_sig_den = 4
        self.grid_resolution = 1
        self.grid_selection_mode = 'single'
        self.grid_resolutions = [1]
        self.last_note_template = {'velocity': .8}
        self.triplet_enabled = False
        self.swing_amount = 0.0
        self.step_mode = False
        self.step_count = 16
        self.clipboard = None
        self.selected_clip = None
        self.undo_stack = []
        self.redo_stack = []

        # --- responsive widths for phone portrait ---
        W = Window.width
        self.left_w = int(max(dp(104), min(dp(150), W * 0.29)))
        self.right_w = int(max(dp(92), min(dp(150), W * 0.27)))
        self.side_w = self.left_w

        root = FloatLayout()
        main_layout = BoxLayout(orientation='vertical', padding=dp(3), spacing=dp(2),
                                size_hint=(1, 1), pos=(0, 0))
        root.add_widget(main_layout)
        with root.canvas.before:
            Color(*BG)
            self.bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, p: setattr(self.bg, 'pos', p),
                  size=lambda w, s: setattr(self.bg, 'size', s))

        # ---------------- Top bar: playlist left, transport centered, utilities right ----------------
        top = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(3), padding=(dp(2), 0))
        top_left = BoxLayout(size_hint_x=None, width=dp(40), spacing=dp(2))
        top_left.add_widget(make_icon_button('menu', self.toggle_playlist, width=dp(36)))
        top.add_widget(top_left)
        top.add_widget(self._build_top_transport())
        top_right = BoxLayout(size_hint_x=None, width=dp(112), spacing=dp(2))
        self.tempo_btn = make_icon_button('metronome', self.edit_tempo)
        top_right.add_widget(self.tempo_btn)
        self.meter_btn = make_icon_button('grid', self.open_rhythm_settings)
        top_right.add_widget(self.meter_btn)
        top_right.add_widget(make_icon_button('sliders', self.toggle_right))
        top.add_widget(top_right)
        frame(top, color=(.32, .36, .40, 1), width=1)
        clip(top)
        main_layout.add_widget(top)

        # ---------------- Work area ----------------
        work = BoxLayout(orientation='horizontal', spacing=dp(3), padding=dp(1))

        # --- Optional second left panel (hidden, opened by the < button) ---
        self.side_panel = BoxLayout(orientation='vertical', size_hint_x=None,
                                    width=0, spacing=dp(3), padding=dp(3))
        work.add_widget(self.side_panel)

        # --- Left: playlist (opened / closed with the MENU button) ---
        self.left_panel = BoxLayout(orientation='vertical', size_hint_x=None,
                                    width=self.left_w, spacing=0, padding=0)
        left_controls = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(2))
        self.side_btn = make_icon_button('panel_left', self.toggle_side, height=dp(24), width=dp(30))
        self.follow_btn = make_icon_button('target', self.toggle_follow_playhead, height=dp(24), width=dp(30))
        self.all_ms_btn = make_icon_button('mute_solo', self.toggle_all_mute, height=dp(24), width=dp(30))
        for _control in (self.side_btn, self.follow_btn, self.all_ms_btn):
            _control.size_hint_x = 1
            _control.height = dp(24)
            left_controls.add_widget(_control)
        self.left_panel.add_widget(left_controls)
        self.track_list = BoxLayout(orientation='vertical', size_hint_y=None,
                                    spacing=ROW_SPACING)
        self.track_list.bind(minimum_height=self.track_list.setter('height'))
        self.left_scroll = make_scroll(do_scroll_x=False, do_scroll_y=True,
                                       bar_width=dp(3))
        self.left_scroll.add_widget(self.track_list)
        self.left_panel.add_widget(self.left_scroll)
        work.add_widget(self.left_panel)

        # --- Center: ruler + timeline ---
        center = BoxLayout(orientation='vertical', spacing=0, padding=0)
        self.ruler = BarRuler(self, size_hint_y=None, height=dp(24))
        center.add_widget(self.ruler)

        self.timeline_scroll = PinchZoomScrollView(self, 'timeline', do_scroll_x=True, do_scroll_y=True,
                                           bar_width=dp(3), scroll_type=['bars', 'content'], scroll_x=0)
        with self.timeline_scroll.canvas.before:
            Color(*PANEL_DARK)
            self.grid_bg = Rectangle(pos=self.timeline_scroll.pos,
                                     size=self.timeline_scroll.size)
        self.timeline_scroll.bind(
            pos=lambda w, p: setattr(self.grid_bg, 'pos', p),
            size=lambda w, s: setattr(self.grid_bg, 'size', s))

        self.rows_box = BoxLayout(orientation='vertical', size_hint_x=None,
                                  size_hint_y=None, width=self.timeline_w,
                                  spacing=ROW_SPACING, pos_hint={'x': 0})
        self.rows_box.bind(minimum_height=self.rows_box.setter('height'))
        # The playhead belongs to the whole Timeline viewport, not to a track row.
        # Drawing it on the ScrollView keeps it visible even when there are no tracks.
        self.timeline_scroll.add_widget(self.rows_box)
        with self.timeline_scroll.canvas.after:
            Color(1, 1, 1, 1)
            self.playhead_line = Rectangle(pos=(0, 0), size=(dp(3.5), 0))
        self.timeline_scroll.bind(
            pos=self._update_playlist_playhead_line,
            size=self._update_playlist_playhead_line,
            scroll_x=self._update_playlist_playhead_line,
            scroll_y=self._update_playlist_playhead_line)
        self.rows_box.bind(size=self._update_playlist_playhead_line)
        self.timeline_scroll.bind(size=lambda *_: self.ruler.redraw())
        self.timeline_scroll.bind(scroll_x=lambda *_: self.ruler.redraw())
        self._update_playlist_playhead_line()
        center.add_widget(self.timeline_scroll)
        work.add_widget(center)

        # --- Right: icon-tabbed utility panel ---
        self.right_panel = BoxLayout(orientation='vertical', size_hint_x=None,
                                     width=self.right_w, padding=dp(3), spacing=dp(3))
        self.tab_row = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(1))
        self.tab_buttons = {}
        for key, title in [('METER', 'meter'), ('SAMPLE', 'wave'),
                           ('preset', 'star'), ('+', 'add')]:
            b = make_icon_button(title, None, bg=PANEL_LIGHT, height=dp(26), width=dp(28))
            b.bind(on_release=lambda _btn, k=key: self._right_action(self.show_right_tab, k))
            self.tab_buttons[key] = b
            self.tab_row.add_widget(b)
        self.right_panel.add_widget(self.tab_row)

        self.right_scroll = make_scroll(do_scroll_x=False, do_scroll_y=True,
                                        bar_width=dp(3))
        self.right_body = BoxLayout(orientation='vertical', spacing=dp(3),
                                    size_hint_y=None)
        self.right_body.bind(minimum_height=self.right_body.setter('height'))
        self.right_scroll.add_widget(self.right_body)
        self.right_panel.add_widget(self.right_scroll)
        frame(self.right_panel, color=(.39, .43, .47, 1), width=1.15)
        work.add_widget(self.right_panel)
        clip(self.side_panel)
        clip(self.left_panel)
        clip(self.right_panel)
        frame(work, color=(.31, .35, .39, 1), width=1)
        main_layout.add_widget(work)

        # ---------------- Floating, resizable bottom workspace dock ----------------
        self.bottom_dock_base_y = dp(38)
        self.bottom_mixer = BoxLayout(orientation='vertical', size_hint=(1, None),
                                      height=0, opacity=0, padding=(dp(5), dp(5), dp(5), dp(25)),
                                      spacing=dp(3), pos=(0, self.bottom_dock_base_y))
        with self.bottom_mixer.canvas.before:
            Color(*PANEL_DARK)
            self.mixer_bg = Rectangle(pos=self.bottom_mixer.pos,
                                      size=self.bottom_mixer.size)
        self.bottom_mixer.bind(pos=lambda w, p: setattr(self.mixer_bg, 'pos', p),
                               size=lambda w, z: setattr(self.mixer_bg, 'size', z))
        frame(self.bottom_mixer, color=(.42, .46, .50, 1), width=1.2)
        clip(self.bottom_mixer)
        root.add_widget(self.bottom_mixer)
        self.bottom_resize_handle = BottomPanelResizeHandle(
            self, size_hint=(None, None), width=dp(34), height=dp(20),
            opacity=0, disabled=True, pos=(dp(8), self.bottom_dock_base_y + dp(2)))
        root.add_widget(self.bottom_resize_handle)
        def _position_bottom_dock(*_):
            self.bottom_mixer.pos = (0, self.bottom_dock_base_y)
            self.bottom_resize_handle.pos = (dp(8), self.bottom_dock_base_y + max(dp(2), self.bottom_mixer.height - dp(25)))
            self.bottom_resize_handle.width = dp(34)
            self.bottom_resize_handle.height = dp(20)
        root.bind(size=_position_bottom_dock)
        self.bottom_mixer.bind(height=lambda *_: _position_bottom_dock())
        _position_bottom_dock()

        # Bottom edit strip: ADD stays fixed; tools scroll horizontally beside it.
        bottom_tools = BoxLayout(orientation='horizontal', size_hint_y=None,
                                 height=dp(40), spacing=dp(1), padding=(0, 0))
        add_btn = make_button('ADD', self.add_track, bg=PANEL_DARK,
                              height=dp(34), font=9, flat=True)
        add_btn.size_hint_x = None
        add_btn.width = dp(54)
        bottom_tools.add_widget(add_btn)
        toolbar_scroll = make_scroll(do_scroll_x=True, do_scroll_y=False,
                                     size_hint_x=1, size_hint_y=1,
                                     bar_width=dp(2), scroll_type=['bars', 'content'])
        toolbar = BoxLayout(orientation='horizontal', size_hint_x=None,
                            size_hint_y=1, spacing=dp(2), padding=(dp(1), dp(2)))
        toolbar.bind(minimum_width=toolbar.setter('width'))
        self.tool_buttons = {}
        tool_specs = [
            ('SELECT', 'SEL'), ('DRAW', 'DRAW'), ('SPLIT', 'SPLIT'),
            ('MOVE', 'MOVE'), ('TRIM', 'TRIM'), ('COPY', 'COPY'),
            ('PASTE', 'PASTE'), ('DELETE', 'DEL'), ('DUPLICATE', 'DUP'),
            ('UNDO', 'UNDO'), ('REDO', 'REDO'), ('SNAP', 'SNAP'), ('FIT', 'FIT')
        ]
        for action, caption in tool_specs:
            btn = make_button(caption, lambda _b, a=action: self._toolbar_action(a),
                              bg=GREEN if action == 'SELECT' else PANEL_LIGHT,
                              height=dp(32), font=8, flat=True)
            btn.size_hint_x = None
            btn.width = dp(58)
            self.tool_buttons[action] = btn
            toolbar.add_widget(btn)
        toolbar_scroll.add_widget(toolbar)
        bottom_tools.add_widget(toolbar_scroll)
        clip(bottom_tools)
        main_layout.add_widget(bottom_tools)

        self.status = label('', 8, MUTED, size_hint_y=None, height=0)

        self._bind_v_sync(self.left_scroll, self.timeline_scroll)
        self._bind_v_sync(self.timeline_scroll, self.left_scroll)

        Clock.schedule_once(self._first_layout, 0.3)
        return root

    # ---------------- Musical meter / grid settings ----------------
    @property
    def beats_per_bar(self):
        return self.time_sig_num * 4.0 / self.time_sig_den

    @property
    def piano_total_steps(self):
        return max(1, int(round(BARS * self.beats_per_bar)))

    @property
    def active_grid_resolutions(self):
        values = sorted(set(getattr(self, 'grid_resolutions', [1])))
        return values or [self.grid_resolution]

    @property
    def grid_unit(self):
        """Snap interval: selected resolution in single mode, finest selected in multi mode."""
        resolution = max(self.active_grid_resolutions) if self.grid_selection_mode == 'multi' else self.grid_resolution
        unit = self.beats_per_bar / float(max(1, resolution))
        if self.triplet_enabled:
            unit *= 2.0 / 3.0
        return max(1.0 / 192.0, unit)

    def _snap_duration(self, value):
        """Quantize a note length to whole grid cells (swing affects starts only)."""
        unit = self.grid_unit
        if not self.snap_enabled:
            return max(unit / 16.0, value)
        return max(unit, round(max(0.0, value) / unit) * unit)

    def _snap_musical_units(self, value):
        """Snap a quarter-note position to the active measure-relative grid."""
        if not self.snap_enabled:
            return value
        unit = self.grid_unit
        index = round(value / unit)
        snapped = index * unit
        if self.swing_amount and index % 2:
            snapped += unit * self.swing_amount * .5
        return max(0.0, min(float(self.piano_total_steps), snapped))

    def _refresh_rhythm_views(self):
        if hasattr(self, 'meter_btn'):
            self.meter_btn.text = '{}/{}'.format(self.time_sig_num, self.time_sig_den)
        if self.piano_editor is not None:
            if self.selected_clip and not self.selected_clip.get('is_audio'):
                self._update_midi_editor_length(self.selected_clip)
            else:
                self.piano_editor.steps = self.piano_total_steps
                self.piano_editor.redraw()
            if getattr(self, 'piano_dock_ruler', None):
                self.piano_dock_ruler.redraw()
        if hasattr(self, 'ruler'):
            self.ruler.redraw()
        for row in getattr(self, 'rows', []):
            row.progress = self.playhead
            row.redraw()
        if self.bottom_tab == 'Piano Roll' and self.mixer_open and not self.fullscreen_layer:
            self._rebuild_mixer()
        if self.fullscreen_layer:
            self._render_fullscreen_piano_workspace()
            self._build_fullscreen_piano_controls()
            if self.fullscreen_ruler:
                self.fullscreen_ruler.redraw()

    def open_rhythm_settings(self, *_):
        # Work on a draft: nothing is committed until ACCEPT is pressed.
        self._rhythm_draft = {
            'time_sig_num': self.time_sig_num,
            'time_sig_den': self.time_sig_den,
            'grid_selection_mode': self.grid_selection_mode,
            'grid_resolution': self.grid_resolution,
            'grid_resolutions': list(self.active_grid_resolutions),
            'step_mode': self.step_mode,
            'triplet_enabled': self.triplet_enabled,
            'step_count': self.step_count,
            'swing_amount': self.swing_amount,
        }
        self._build_rhythm_popup()

    def _build_rhythm_popup(self):
        draft = self._rhythm_draft
        outer = BoxLayout(orientation='vertical', spacing=dp(5), padding=dp(7))
        body_scroll = make_scroll(do_scroll_x=False, do_scroll_y=True,
                                  bar_width=dp(3), scroll_type=['bars', 'content'])
        body = BoxLayout(orientation='vertical', size_hint_y=None,
                         spacing=dp(5), padding=(dp(1), dp(1)))
        body.bind(minimum_height=body.setter('height'))
        controls = {}
        self._rhythm_controls = controls

        body.add_widget(label('TIME SIGNATURE', 10, TEXT,
                              size_hint_y=None, height=dp(20)))
        meters = GridLayout(cols=4, size_hint_y=None, height=dp(72),
                            spacing=dp(3), row_default_height=dp(34),
                            row_force_default=True)
        for num, den in ((4,4),(3,4),(2,4),(5,4),(6,8),(7,8),(9,8),(12,8)):
            key = (num, den)
            btn = make_button('{}/{}'.format(num, den),
                lambda _b, v=key: self._update_rhythm_draft('meter', v),
                height=dp(32), font=8,
                bg=GREEN if key == (draft['time_sig_num'], draft['time_sig_den']) else PANEL_LIGHT)
            controls.setdefault('meters', {})[key] = btn
            meters.add_widget(btn)
        body.add_widget(meters)

        body.add_widget(label('GRID / STEP RESOLUTION', 10, TEXT,
                              size_hint_y=None, height=dp(20)))
        mode_row = GridLayout(cols=2, size_hint_y=None, height=dp(34), spacing=dp(3))
        for mode, caption in (('single','SINGLE'), ('multi','MULTI')):
            btn = make_button(caption,
                lambda _b, v=mode: self._update_rhythm_draft('grid_selection_mode', v),
                height=dp(32), font=8,
                bg=GREEN if draft['grid_selection_mode'] == mode else PANEL_LIGHT)
            controls.setdefault('modes', {})[mode] = btn
            mode_row.add_widget(btn)
        body.add_widget(mode_row)

        resolutions = GridLayout(cols=4, size_hint_y=None, height=dp(72),
                                 spacing=dp(3), row_default_height=dp(34),
                                 row_force_default=True)
        for value in (1,2,4,8,16,32,64):
            active = value in draft['grid_resolutions']
            btn = make_button('1/{}'.format(value),
                lambda _b, v=value: self._update_rhythm_draft('resolution', v),
                height=dp(32), font=8, bg=GREEN if active else PANEL_LIGHT)
            controls.setdefault('resolutions', {})[value] = btn
            resolutions.add_widget(btn)
        body.add_widget(resolutions)

        modes = GridLayout(cols=2, size_hint_y=None, height=dp(36), spacing=dp(3))
        step_btn = make_button('STEP ON' if draft['step_mode'] else 'STEP OFF',
            lambda *_: self._update_rhythm_draft('step_mode', not self._rhythm_draft['step_mode']),
            height=dp(34), font=8, bg=GREEN if draft['step_mode'] else PANEL_LIGHT)
        trip_btn = make_button('TRIPLET ON' if draft['triplet_enabled'] else 'TRIPLET OFF',
            lambda *_: self._update_rhythm_draft('triplet_enabled', not self._rhythm_draft['triplet_enabled']),
            height=dp(34), font=8, bg=GREEN if draft['triplet_enabled'] else PANEL_LIGHT)
        controls['step'] = step_btn
        controls['triplet'] = trip_btn
        modes.add_widget(step_btn)
        modes.add_widget(trip_btn)
        body.add_widget(modes)

        step_count_label = label('STEP COUNT: {}'.format(draft['step_count']), 9, MUTED,
                                  size_hint_y=None, height=dp(18))
        controls['step_count_label'] = step_count_label
        body.add_widget(step_count_label)
        counts = GridLayout(cols=4, size_hint_y=None, height=dp(34), spacing=dp(3))
        for count in (8,16,32,64):
            btn = make_button(str(count),
                lambda _b, v=count: self._update_rhythm_draft('step_count', v),
                height=dp(32), font=8,
                bg=GREEN if count == draft['step_count'] else PANEL_LIGHT)
            controls.setdefault('counts', {})[count] = btn
            counts.add_widget(btn)
        body.add_widget(counts)

        body.add_widget(label('SWING', 9, MUTED,
                              size_hint_y=None, height=dp(18)))
        swing = Slider(min=0, max=.75, value=draft['swing_amount'],
                       size_hint_y=None, height=dp(30))
        swing.bind(value=lambda _w, v: self._update_rhythm_draft('swing_amount', float(v)))
        controls['swing'] = swing
        body.add_widget(swing)

        body_scroll.add_widget(body)
        outer.add_widget(body_scroll)

        footer = GridLayout(cols=2, size_hint_y=None, height=dp(40), spacing=dp(5))
        footer.add_widget(make_button('CANCEL', self._cancel_rhythm_settings,
                                      height=dp(38), font=9))
        footer.add_widget(make_button('ACCEPT', self._accept_rhythm_settings,
                                      bg=GREEN, height=dp(38), font=9))
        outer.add_widget(footer)

        popup = getattr(self, '_rhythm_popup', None)
        if popup is None:
            popup = Popup(title='RHYTHM / GRID SETTINGS', content=outer,
                          size_hint=(.96, .86), auto_dismiss=False)
            self._rhythm_popup = popup
            popup.open()
        else:
            popup.content = outer

    def _update_rhythm_draft(self, key, value):
        draft = self._rhythm_draft
        if key == 'meter':
            draft['time_sig_num'], draft['time_sig_den'] = value
        elif key == 'resolution':
            if draft['grid_selection_mode'] == 'single':
                draft['grid_resolution'] = value
                draft['grid_resolutions'] = [value]
            else:
                selected = set(draft['grid_resolutions'])
                if value in selected and len(selected) > 1:
                    selected.remove(value)
                else:
                    selected.add(value)
                draft['grid_resolutions'] = sorted(selected)
                draft['grid_resolution'] = max(draft['grid_resolutions'])
        elif key == 'grid_selection_mode':
            draft['grid_selection_mode'] = value
            if value == 'single':
                draft['grid_resolutions'] = [draft['grid_resolution']]
            elif not draft['grid_resolutions']:
                draft['grid_resolutions'] = [draft['grid_resolution']]
        else:
            draft[key] = value

        c = self._rhythm_controls
        for meter, btn in c.get('meters', {}).items():
            btn.background_color = GREEN if meter == (draft['time_sig_num'], draft['time_sig_den']) else PANEL_LIGHT
        for mode, btn in c.get('modes', {}).items():
            btn.background_color = GREEN if mode == draft['grid_selection_mode'] else PANEL_LIGHT
        for resolution, btn in c.get('resolutions', {}).items():
            btn.background_color = GREEN if resolution in draft['grid_resolutions'] else PANEL_LIGHT
        for count, btn in c.get('counts', {}).items():
            btn.background_color = GREEN if count == draft['step_count'] else PANEL_LIGHT
        if 'step' in c:
            c['step'].text = 'STEP ON' if draft['step_mode'] else 'STEP OFF'
            c['step'].background_color = GREEN if draft['step_mode'] else PANEL_LIGHT
        if 'triplet' in c:
            c['triplet'].text = 'TRIPLET ON' if draft['triplet_enabled'] else 'TRIPLET OFF'
            c['triplet'].background_color = GREEN if draft['triplet_enabled'] else PANEL_LIGHT
        if 'swing' in c and key != 'swing_amount':
            c['swing'].value = draft['swing_amount']
        # Update the step-count caption without rebuilding or losing scroll position.
        if 'step_count_label' in c:
            c['step_count_label'].text = 'STEP COUNT: {}'.format(draft['step_count'])

    def _cancel_rhythm_settings(self, *_):
        self._close_rhythm_popup()
        self._rhythm_draft = None

    def _accept_rhythm_settings(self, *_):
        draft = dict(self._rhythm_draft)
        old_steps = self.piano_total_steps
        self.time_sig_num = draft['time_sig_num']
        self.time_sig_den = draft['time_sig_den']
        self.grid_selection_mode = draft['grid_selection_mode']
        self.grid_resolution = draft['grid_resolution']
        self.grid_resolutions = list(draft['grid_resolutions'])
        self.step_mode = bool(draft['step_mode'])
        self.triplet_enabled = bool(draft['triplet_enabled'])
        self.step_count = int(draft['step_count'])
        self.swing_amount = float(draft['swing_amount'])

        new_steps = self.piano_total_steps
        if old_steps and new_steps != old_steps:
            ratio = float(new_steps) / old_steps
            for row in self.rows:
                for clip in row.patterns:
                    if not clip.get('is_audio'):
                        for note in clip.get('notes', []):
                            note['start'] *= ratio
                            note['length'] *= ratio
            if self.piano_editor is not None:
                self.piano_editor.steps = new_steps
        for lane in self.drum_lanes:
            old = list(lane.get('steps', []))
            lane['steps'] = (old + [False] * self.step_count)[:self.step_count]

        self.piano_view_mode = 'PIANO'
        self._close_rhythm_popup()
        self._rhythm_draft = None
        self._refresh_rhythm_views()
        self.status.text = 'RHYTHM / GRID SETTINGS APPLIED'

    def _close_rhythm_popup(self):
        popup = getattr(self, '_rhythm_popup', None)
        if popup:
            popup.dismiss()
        self._rhythm_popup = None

    def _set_time_signature(self,num,den):
        old_steps=self.piano_total_steps
        self.time_sig_num,self.time_sig_den=num,den
        new_steps=self.piano_total_steps
        if old_steps and new_steps!=old_steps:
            ratio=float(new_steps)/old_steps
            for row in self.rows:
                for clip in row.patterns:
                    if clip.get('is_audio'):
                        continue
                    for note in clip.get('notes', []):
                        note['start']*=ratio
                        note['length']*=ratio
            if self.piano_editor is not None:
                self.piano_editor.steps=new_steps
                self._sync_piano_notes_to_clip()
        self._close_rhythm_popup(); self._refresh_rhythm_views()
        self.status.text='TIME SIGNATURE: {}/{}'.format(num,den)

    def _set_grid_selection_mode(self, mode):
        self.grid_selection_mode = mode
        if mode == 'single':
            self.grid_resolutions = [self.grid_resolution]
        elif not self.grid_resolutions:
            self.grid_resolutions = [self.grid_resolution]
        self._close_rhythm_popup(); self._refresh_rhythm_views()
        self.open_rhythm_settings()

    def _toggle_grid_resolution(self, value):
        if self.grid_selection_mode == 'single':
            self.grid_resolution = value
            self.grid_resolutions = [value]
        else:
            selected = set(self.active_grid_resolutions)
            if value in selected:
                if len(selected) > 1:
                    selected.remove(value)
            else:
                selected.add(value)
            self.grid_resolutions = sorted(selected)
            self.grid_resolution = max(self.grid_resolutions)
        self._close_rhythm_popup(); self._refresh_rhythm_views()
        self.open_rhythm_settings()
        self.status.text='GRID: '+', '.join('1/{}'.format(v) for v in self.active_grid_resolutions)

    def _set_grid_resolution(self,value):
        self.grid_resolution=value; self.grid_resolutions=[value]
        self._close_rhythm_popup(); self._refresh_rhythm_views()
        self.status.text='GRID: 1/{}'.format(value)

    def _set_step_mode(self,value):
        self.step_mode=bool(value)
        self.piano_view_mode='PIANO'
        self._close_rhythm_popup(); self._refresh_rhythm_views()
        self.status.text='STEP SEQUENCER '+('ON' if value else 'OFF')

    def _set_triplet(self,value):
        self.triplet_enabled=bool(value); self._close_rhythm_popup(); self._refresh_rhythm_views()
        self.status.text='TRIPLET '+('ON' if value else 'OFF')

    def _set_step_count(self,value):
        self.step_count=value
        for lane in self.drum_lanes:
            old=list(lane.get('steps', []))
            lane['steps']=(old+[False]*value)[:value]
        self._close_rhythm_popup(); self._refresh_rhythm_views()
        self.status.text='STEP COUNT: {}'.format(value)

    def _set_swing(self,value):
        self.swing_amount=float(value)
        if self.piano_editor: self.piano_editor.redraw()

    # ------------------------------------------------------------------
    def _first_layout(self, *_):
        self._layout_guides()

    def _layout_guides(self, *_):
        self.ruler.redraw()
        for row in self.rows:
            row.redraw()

    def _bind_v_sync(self, src, dst):
        """Lock two vertical ScrollViews together by real pixels."""
        def handler(*_):
            if self._sync_guard:
                return
            self._sync_guard = True
            try:
                src_content = src.children[0].height if src.children else 0
                dst_content = dst.children[0].height if dst.children else 0
                src_range = max(1.0, src_content - src.height)
                dst_range = max(1.0, dst_content - dst.height)
                px = src.scroll_y * src_range
                dst.scroll_y = min(1.0, max(0.0, px / dst_range))
            except Exception:
                pass
            finally:
                self._sync_guard = False
            self._layout_guides()

        src.bind(scroll_y=handler)

    # ------------------------------------------------------------------
    def _track_accepts_clips(self, track):
        return bool(track and track.get('type') in (
            TRACK_AUDIO, TRACK_DRUMS, TRACK_INSTRUMENT,
            TRACK_DRUMMACHINE, TRACK_SAMPLER, TRACK_SAMPLER2))

    def open_midi_clip(self, clip):
        if not clip or clip.get('is_audio'):
            return
        self.selected_clip = clip
        if 'notes' not in clip:
            clip['notes'] = []
        if self.piano_editor is None:
            self.piano_editor = PianoRollEditor(self, size_hint=(None, None))
        self.piano_editor.notes = clip['notes']
        self._update_midi_editor_length(clip)
        self.show_bottom_tab('Piano Roll')
        self.status.text = 'MIDI CLIP OPEN - EDIT NOTES BELOW'

    def _update_midi_editor_length(self, clip):
        if not clip or clip.get('is_audio') or self.piano_editor is None:
            return
        bars_in_clip = max(1.0 / float(BARS),
                          float(clip.get('length', 1.0 / BARS)) * BARS)
        self.piano_editor.steps = max(
            1, int(round(bars_in_clip * self.beats_per_bar)))
        self.piano_editor.redraw()

    def _sync_piano_notes_to_clip(self):
        clip = self.selected_clip
        if clip and not clip.get('is_audio') and self.piano_editor:
            clip['notes'] = self.piano_editor.notes
            row = self._find_clip_row(clip)
            if row:
                row.redraw()

    def select_track(self, track):
        self.selected_track = track
        if track and track.get('size_button'):
            mode = int(track.get('height_mode', 0))
            track['size_button'].text = ('↕' if mode == 0 else '▲' if mode == 1 else '▼')
        for t, btn in self.track_buttons:
            if hasattr(btn, '_bg_color_instruction'):
                btn._bg_color_instruction.rgba = self._channel_surface(t['color'], .48)
        if self.right_tab == 'METER' and hasattr(self, 'right_body'):
            self._build_right_tab()
        if self.side_open:
            self._build_side_panel()
        self._layout_guides()

    def open_channel(self, track):
        self.select_track(track)
        if track['type'] in (TRACK_SAMPLER, TRACK_SAMPLER2):
            self.show_bottom_tab('Sampler')
        elif track['type'] in (TRACK_INSTRUMENT, TRACK_DRUMMACHINE):
            self.show_bottom_tab('Instrument')
        else:
            self.show_bottom_tab('Mixer')

    def add_track(self, *_):
        """First ADD CHANNEL page: choose a type, then ACCEPT or CANCEL."""
        self._add_selected_type = None
        content = BoxLayout(orientation='vertical', padding=dp(6), spacing=dp(4))
        popup = Popup(title='ADD CHANNEL', content=content, size_hint=(.92, .9),
                      auto_dismiss=False)
        content.add_widget(label('CHOOSE A CHANNEL TYPE', 10, MUTED,
                                 size_hint_y=None, height=dp(22)))
        choices_box = BoxLayout(orientation='vertical', spacing=dp(3))
        choices = [('INSTRUMENT', 'INSTRUMENT'), ('DRUMS', TRACK_DRUMS),
                   ('AUDIO', TRACK_AUDIO), ('FX', TRACK_FX), ('AUX', TRACK_AUX),
                   ('GROUP TRACK', TRACK_GROUP), ('FOLDER TRACK', TRACK_FOLDER)]
        self._add_type_buttons = {}
        for title, track_type in choices:
            btn = make_button(title, bg=PANEL_LIGHT, height=dp(39))
            btn.bind(on_release=lambda _b, t=track_type: self._select_add_type(t))
            self._add_type_buttons[track_type] = btn
            choices_box.add_widget(btn)
        choices_box.size_hint_y = None
        choices_box.bind(minimum_height=choices_box.setter('height'))
        choices_scroll = make_scroll(do_scroll_x=False)
        choices_scroll.add_widget(choices_box)
        content.add_widget(choices_scroll)
        actions = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(5))
        actions.add_widget(make_button('ACCEPT', lambda *_: self._accept_add_type(popup),
                                       bg=GREEN, height=dp(36), font=9))
        actions.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(),
                                       bg=RED, height=dp(36), font=9))
        content.add_widget(actions)
        popup.open()

    def _select_add_type(self, track_type):
        self._add_selected_type = track_type
        for key, btn in getattr(self, '_add_type_buttons', {}).items():
            btn.background_color = GREEN if key == track_type else PANEL_LIGHT
        self.status.text = 'CHANNEL TYPE: ' + str(track_type)

    def _accept_add_type(self, popup):
        track_type = getattr(self, '_add_selected_type', None)
        if not track_type:
            self.status.text = 'SELECT A CHANNEL TYPE FIRST'
            return
        popup.dismiss()
        if track_type == 'INSTRUMENT':
            self.open_instrument_popup()
        else:
            self.open_channel_setup(track_type)

    def open_instrument_popup(self):
        """Instrument type selection page, followed by the common setup page."""
        content = BoxLayout(orientation='vertical', padding=dp(6), spacing=dp(5))
        popup = Popup(title='INSTRUMENT', content=content, size_hint=(.88, .42),
                      auto_dismiss=False)
        content.add_widget(label('PICK AN INSTRUMENT', 10, MUTED,
                                 size_hint_y=None, height=dp(22)))
        self._instrument_choice = None
        for title, track_type in (('DRUM MACHINE', TRACK_DRUMMACHINE),
                                  ('SAMPLER', TRACK_SAMPLER2)):
            btn = make_button(title, bg=PANEL_LIGHT, height=dp(42))
            btn.bind(on_release=lambda _b, t=track_type: self._choose_instrument_type(t))
            content.add_widget(btn)
        actions = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        actions.add_widget(make_button('ACCEPT', lambda *_: self._accept_instrument_type(popup),
                                       bg=GREEN, height=dp(34), font=8))
        actions.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(),
                                       bg=RED, height=dp(34), font=8))
        content.add_widget(actions)
        popup.open()

    def _choose_instrument_type(self, track_type):
        self._instrument_choice = track_type
        self.status.text = 'INSTRUMENT: ' + TRACK_NAMES[track_type].upper()

    def _accept_instrument_type(self, popup):
        if not self._instrument_choice:
            self.status.text = 'SELECT AN INSTRUMENT FIRST'
            return
        track_type = self._instrument_choice
        popup.dismiss()
        self.open_channel_setup(track_type)

    def open_channel_setup(self, track_type):
        """Second ADD page: configure count, input, output and channel name."""
        content = BoxLayout(orientation='vertical', padding=dp(7), spacing=dp(5))
        popup = Popup(title='CHANNEL SETUP', content=content, size_hint=(.92, .72),
                      auto_dismiss=False)
        content.add_widget(label('CHANNEL CONFIGURATION', 9, MUTED,
                                 size_hint_y=None, height=dp(22)))
        count_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        count_row.add_widget(label('CHANNEL COUNT', 8, TEXT, size_hint_x=.48))
        count_input = TextInput(text='1', multiline=False, input_filter='int',
                                font_size=dp(12), size_hint_x=.52,
                                background_normal='', background_active='',
                                background_color=PANEL_LIGHT, foreground_color=TEXT)
        count_row.add_widget(count_input)
        content.add_widget(count_row)

        def route_row(caption, initial):
            row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
            row.add_widget(label(caption, 8, TEXT, size_hint_x=.32))
            btn = make_button(initial, height=dp(32), font=8)
            row.add_widget(btn)
            options = ['1/2', '3/4', '5/6', '7/8']
            btn.bind(on_release=lambda *_: self._cycle_setup_route(btn, options))
            return row, btn
        in_row, input_btn = route_row('INPUT', 'INPUT 1/2')
        out_row, output_btn = route_row('OUTPUT', 'OUTPUT 1/2')
        content.add_widget(in_row)
        content.add_widget(out_row)

        name_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(5))
        name_row.add_widget(label('CHANNEL NAME', 8, TEXT, size_hint_x=.32))
        name_input = TextInput(text=TRACK_NAMES[track_type], multiline=False,
                               font_size=dp(11), background_normal='',
                               background_active='', background_color=PANEL_LIGHT,
                               foreground_color=TEXT)
        name_row.add_widget(name_input)
        content.add_widget(name_row)
        actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        actions.add_widget(make_button('ACCEPT',
            lambda *_: self._finish_channel_setup(
                popup, track_type, count_input.text, 'INPUT ' + getattr(input_btn, 'route', '1/2'),
                'OUTPUT ' + getattr(output_btn, 'route', '1/2'), name_input.text),
            bg=GREEN, height=dp(38), font=9))
        actions.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(),
                                       bg=RED, height=dp(38), font=9))
        content.add_widget(actions)
        popup.open()

    def _cycle_setup_route(self, button, options):
        current = getattr(button, 'route', '1/2')
        try:
            index = options.index(current)
        except ValueError:
            index = 0
        prefix = 'INPUT' if button.text.startswith('INPUT') else 'OUTPUT'
        button.route = ('{} {}'.format(prefix, options[(index + 1) % len(options)])).split()[-1]
        self.status.text = 'ROUTE ' + button.route

    def _finish_channel_setup(self, popup, track_type, count_text,
                              input_mode, output_mode, base_name):
        try:
            count = max(1, min(32, int(count_text or '1')))
        except ValueError:
            self.status.text = 'INVALID CHANNEL COUNT'
            return
        popup.dismiss()
        color = TRACK_COLORS.get(track_type, (.4, .4, .4, 1))
        for index in range(count):
            name = (base_name.strip() or TRACK_NAMES[track_type])
            if count > 1:
                name = '{} {}'.format(name, index + 1)
            self._create_track((track_type, name, track_type, color),
                               input_mode=input_mode, output_mode=output_mode)

    def new_channel(self, track_type, popup):
        # Compatibility for older callbacks: always use the common setup page.
        popup.dismiss()
        self.open_channel_setup(track_type)

    def _create_track(self, data, input_mode='INPUT 1/2', output_mode='OUTPUT 1/2'):
        key, name, kind, color = data
        number = sum(1 for t in self.tracks if t['type'] == key) + 1
        display_name = name if name != TRACK_NAMES.get(key) else '{} {}'.format(name, number)
        track = {'type': key, 'name': display_name, 'kind': kind,
                 'color': color, 'volume_db': 0.0, 'muted': False, 'solo': False,
                 'rec_armed': False, 'automation_write': False,
                 'freeze_pending': False, 'height_mode': 0,
                 'output_mode': output_mode, 'input_mode': input_mode,
                 'children': [], 'parent': None, 'sample': '',
                 'aux_members': [], 'aux_parent': None, 'inserts': [], 'sends': [],
                 'folder_members': []}
        self.tracks.append(track)

        # Cubase-inspired Playlist channel header: fixed type, editable name,
        # and consistent M / S / OPEN controls for every channel.
        track_btn = PlaylistTrackHeader(self, track, orientation='vertical',
                              spacing=dp(2), padding=(dp(3), dp(2)),
                              size_hint_y=None, height=ROW_H)
        with track_btn.canvas.before:
            track_btn._bg_color_instruction = Color(*self._channel_surface(track['color'], .48))
            track_btn._bg = Rectangle(pos=track_btn.pos, size=track_btn.size)
            Color(*track['color'])
            track_btn._accent = Rectangle(pos=(track_btn.x, track_btn.y),
                                          size=(dp(4), track_btn.height))
        def _sync_track_bg(w, *_):
            w._bg.pos, w._bg.size = w.pos, w.size
            w._accent.pos = (w.x, w.y)
            w._accent.size = (dp(4), w.height)
        track_btn.bind(pos=_sync_track_bg, size=_sync_track_bg)
        top_line = BoxLayout(size_hint_y=None, height=dp(15), spacing=dp(2))
        type_badge = label(track_type_label(key), 7, TEXT,
                           size_hint_x=None, width=dp(28))
        top_line.add_widget(type_badge)
        top_line.add_widget(Widget())
        freeze_btn = make_button('*', height=dp(14), font=9,
                                 bg=PANEL_LIGHT)
        freeze_btn.size_hint = (None, None)
        freeze_btn.width = dp(18)
        freeze_btn.bind(on_release=lambda b, t=track: self._request_track_freeze(t, b))
        top_line.add_widget(freeze_btn)
        track['freeze_button'] = freeze_btn
        track_btn.add_widget(top_line)

        # Let the name field consume the channel's remaining width instead of
        # reserving a fixed 72dp and leaving unused space on wider devices.
        name_input = TextInput(text=track['name'], multiline=False,
                               size_hint=(1, None), height=dp(18), font_size=dp(9),
                               foreground_color=TEXT, background_normal='',
                               background_active='', background_color=(.12,.13,.15,1),
                               padding=(dp(4), dp(2)))
        name_input.bind(text=lambda _w, value, t=track: t.update(name=value))
        track['name_input'] = name_input
        name_row = BoxLayout(size_hint_y=None, height=dp(18), spacing=dp(2))
        name_row.add_widget(name_input)
        track_btn.add_widget(name_row)

        controls = BoxLayout(size_hint_y=None, height=dp(17), spacing=dp(2))
        mute_btn = make_button('M', height=dp(16), font=7)
        mute_btn.size_hint_x = 1
        mute_btn.bind(on_release=lambda b, t=track: self._toggle_track_flag(t, 'muted', b))
        solo_btn = make_button('S', height=dp(16), font=7)
        solo_btn.size_hint_x = 1
        solo_btn.bind(on_release=lambda b, t=track: self._toggle_track_flag(t, 'solo', b))
        open_btn = make_button('OPEN', height=dp(16), font=6)
        open_btn.size_hint_x = 1.35
        open_btn.bind(on_release=lambda *_: self.open_channel(track))
        size_btn = make_button('RESIZE', height=dp(16), font=8, bg=PANEL_LIGHT)
        size_btn.size_hint = (None, None)
        size_btn.width = dp(18)
        size_btn.bind(on_release=lambda b, t=track: self._cycle_track_height(t, b))
        track['size_button'] = size_btn
        delete_btn = make_button('DELETE', height=dp(16), font=9, bg=(.48, .12, .15, 1))
        delete_btn.size_hint = (None, None)
        delete_btn.width = dp(18)
        delete_btn.bind(on_release=lambda _b, t=track: self._confirm_delete_track(t))
        track['delete_button'] = delete_btn
        for control in (mute_btn, solo_btn, open_btn, size_btn, delete_btn):
            controls.add_widget(control)
        track_btn.add_widget(controls)
        track_btn.bind(on_touch_down=lambda w, touch, t=track:
                       self.select_track(t) if w.collide_point(*touch.pos) else None)
        self.track_list.add_widget(track_btn)
        self.track_buttons.append((track, track_btn))

        row = PatternLane(track, self, size_hint=(None, None),
                          size=(self.timeline_w, ROW_H))
        self.rows.append(row)
        self.rows_box.add_widget(row)
        self.select_track(track)

        if self.mixer_open:
            self._rebuild_mixer()
        self.status.text = (track['name'].upper()
                            + ' ADDED  -  HOLD IN ITS LANE TO CREATE CLIP')
        Clock.schedule_once(self._layout_guides, 0.05)

    # ------------------------------------------------------------------
    def _reorder_track_from_y(self, track, touch_y):
        """Reorder playlist headers and their matching timeline lanes together."""
        try:
            current = next((i for i, (item, _w) in enumerate(self.track_buttons)
                            if item is track), None)
            if current is None or len(self.track_buttons) < 2:
                return
            target = min(range(len(self.track_buttons)), key=lambda i:
                         abs(self.track_buttons[i][1].center_y - touch_y))
            if target == current:
                return
            pairs = list(self.track_buttons)
            pair = pairs.pop(current)
            pairs.insert(target, pair)
            row_by_track = {id(row.track): row for row in self.rows}
            ordered_rows = [row_by_track[id(item)] for item, _header in pairs
                            if id(item) in row_by_track]
            self.track_buttons = pairs
            self.tracks = [item for item, _header in pairs]
            self.rows = ordered_rows
            self._refresh_track_layout()
            if self.mixer_open:
                self._rebuild_mixer()
        except Exception as exc:
            self._report_ui_error('TRACK REORDER', exc)

    def _confirm_delete_track(self, track, *_):
        if track not in self.tracks:
            return
        for candidate in self.tracks:
            if track in candidate.get('folder_members', []):
                candidate['folder_members'].remove(track)
            if track in candidate.get('aux_members', []):
                candidate['aux_members'].remove(track)
        if track.get('parent') and track in track['parent'].get('folder_members', []):
            track['parent']['folder_members'].remove(track)
        if track.get('aux_parent') and track in track['aux_parent'].get('aux_members', []):
            track['aux_parent']['aux_members'].remove(track)
        body = BoxLayout(orientation='vertical', padding=dp(9), spacing=dp(8))
        body.add_widget(label('DELETE CHANNEL?', 11, TEXT,
                              size_hint_y=None, height=dp(28)))
        body.add_widget(label('This removes the channel and its playlist lane.',
                              8, MUTED, size_hint_y=None, height=dp(30)))
        actions = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        popup = Popup(title='REMOVE CHANNEL', content=body,
                      size_hint=(.84, .28), auto_dismiss=True)
        actions.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(),
                                       height=dp(36), font=8))
        actions.add_widget(make_button('DELETE',
            lambda *_: (popup.dismiss(), self._delete_track(track)),
            bg=(.48, .12, .15, 1), height=dp(36), font=8))
        body.add_widget(actions)
        popup.open()

    def _delete_track(self, track):
        """Remove a playlist channel, its timeline lane, and stale selections."""
        try:
            pair = next(((item, header) for item, header in self.track_buttons
                         if item is track), None)
            if pair is None:
                return
            _item, header = pair
            row = next((r for r in self.rows if r.track is track), None)
            if header.parent is not None:
                header.parent.remove_widget(header)
            if row is not None and row.parent is not None:
                row.parent.remove_widget(row)
            self.track_buttons = [(item, widget) for item, widget in self.track_buttons
                                  if item is not track]
            self.rows = [r for r in self.rows if r.track is not track]
            self.tracks = [item for item in self.tracks if item is not track]
            if self.selected_track is track:
                self.selected_track = self.tracks[0] if self.tracks else None
            if self.selected_clip is not None and row is not None and self.selected_clip in row.patterns:
                self.selected_clip = None
            if self.mixer_open:
                self._rebuild_mixer()
            if getattr(self, 'right_tab', None) in ('METER', 'preset'):
                self._build_right_tab()
            self.ruler.redraw()
            self._layout_guides()
            self.status.text = '{} DELETED'.format(track.get('name', 'CHANNEL').upper())
        except Exception as exc:
            self._report_ui_error('DELETE TRACK', exc)

    # ------------------------------------------------------------------
    def _build_right_mixer(self):
        """Compact MTR strip; controls update persistent channel state."""
        body = self.right_body
        track = self.selected_track
        body.add_widget(label(track['name'] if track else 'MASTER', 10, TEXT,
                              size_hint_y=None, height=dp(28)))
        output_mode = track.get('output_mode', 'STEREO') if track else 'STEREO'
        body.add_widget(make_button('OUT 1/2  |  ' + output_mode,
                                    lambda *_: self._right_action(self._cycle_output_route),
                                    height=dp(32), font=8))

        strip = BoxLayout(orientation='horizontal', size_hint_y=None,
                          height=dp(220), spacing=dp(3), padding=dp(2))
        controls = BoxLayout(orientation='vertical', size_hint_x=None,
                             width=dp(31), spacing=dp(4))
        muted = track['muted'] if track else self.master_muted
        mute_btn = make_button('M', height=dp(34), font=10,
                               bg=RED if muted else PANEL_LIGHT)
        mute_btn.bind(on_release=lambda *_: self._right_action(self._right_mute, track, mute_btn))
        controls.add_widget(mute_btn)

        rec_on = bool(track and track.get('rec_armed', False))
        rec_btn = make_button('R', height=dp(34), font=10,
                              bg=RED if rec_on else PANEL_LIGHT)
        rec_btn.bind(on_release=lambda *_: self._right_action(
            self._toggle_right_flag, track, 'rec_armed', rec_btn, RED, 'RECORD ARM'))
        controls.add_widget(rec_btn)

        write_on = bool(track and track.get('automation_write', False))
        write_btn = make_button('W', height=dp(34), font=10,
                                bg=GREEN if write_on else PANEL_LIGHT)
        write_btn.bind(on_release=lambda *_: self._right_action(
            self._toggle_right_flag, track, 'automation_write', write_btn, GREEN, 'AUTOMATION WRITE'))
        controls.add_widget(write_btn)
        strip.add_widget(controls)

        fader_col = BoxLayout(orientation='vertical', spacing=dp(2))
        value = track['volume_db'] if track else self.master_volume_db
        db_text = label(self._format_db(value), 8, MUTED,
                        size_hint_y=None, height=dp(18))
        fader_col.add_widget(db_text)
        fader = Slider(min=-36, max=6, value=value, orientation='vertical')
        if track:
            fader.bind(value=lambda _s, v, t=track, lbl=db_text:
                       self._right_action(self._set_track_volume, t, v, lbl))
        else:
            fader.bind(value=lambda _s, v, lbl=db_text:
                       self._right_action(self._set_master_volume, v, lbl))
        fader_col.add_widget(fader)
        fader_col.add_widget(label('dB', 8, MUTED,
                                   size_hint_y=None, height=dp(16)))
        strip.add_widget(fader_col)

        meter_col = BoxLayout(orientation='vertical', size_hint_x=None,
                              width=dp(17), spacing=dp(2))
        meter_col.add_widget(label('0', 7, MUTED,
                                   size_hint_y=None, height=dp(14)))
        self.channel_meter = Meter(size_hint=(1, 1))
        meter_col.add_widget(self.channel_meter)
        meter_col.add_widget(label('-∞', 7, MUTED,
                                   size_hint_y=None, height=dp(14)))
        strip.add_widget(meter_col)
        body.add_widget(strip)
        body.add_widget(label('MIXER CONTROLS', 7, MUTED,
                              size_hint_y=None, height=dp(18)))
        body.add_widget(label('Signal meter needs audio engine',
                              7, MUTED, size_hint_y=None, height=dp(22)))

    def _right_mute(self, track, button):
        if track:
            self._toggle_track_flag(track, 'muted', button)
        else:
            self._toggle_mixer_master_mute(button)
        button.text = 'M'
        self._build_right_tab()

    def _toggle_right_flag(self, track, flag, button, active_color, title):
        if not track:
            self.status.text = 'SELECT A CHANNEL TO USE ' + title
            return
        track[flag] = not track.get(flag, False)
        button.background_color = active_color if track[flag] else PANEL_LIGHT
        self.status.text = '{} {} {}'.format(
            track['name'].upper(), title, 'ON' if track[flag] else 'OFF')

    def _cycle_output_route(self, *_):
        if self.selected_track:
            current = self.selected_track.get('output_mode', 'OUTPUT 1/2')
            self.selected_track['output_mode'] = (
                'OUTPUT 3/4' if current in ('OUTPUT 1/2', 'STEREO') else 'OUTPUT 1/2')
            self.status.text = 'OUTPUT MODE: ' + self.selected_track['output_mode']
            if self.side_open:
                self._build_side_panel()
        else:
            self.status.text = 'MASTER OUTPUT: 1/2 STEREO'

    def _report_ui_error(self, area, exc):
        """Record a UI callback/build failure without terminating the app."""
        detail = '{}: {}: {}'.format(area, type(exc).__name__, exc)
        try:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'KAWEX_error.log')
            with open(path, 'a', encoding='utf-8') as log:
                log.write('\n' + '=' * 60 + '\n' + detail + '\n')
                log.write(traceback.format_exc())
        except Exception:
            pass
        try:
            if hasattr(self, 'status'):
                self.status.text = detail[:180]
        except Exception:
            pass

    def _right_action(self, callback, *args):
        """Run a right-panel action safely; never leak its exception to Kivy."""
        try:
            return callback(*args)
        except Exception as exc:
            self._report_ui_error('RIGHT ACTION', exc)
            return None

    # ---------------- Right panel tabs ----------------
    def show_right_tab(self, tab):
        try:
            if tab not in ('METER', 'SAMPLE', 'preset', '+'):
                raise ValueError('Unknown right-panel tab: {}'.format(tab))
            self.right_tab = tab
            for key, btn in self.tab_buttons.items():
                btn.background_color = GREEN if key == tab else PANEL_LIGHT
            self._build_right_tab()
        except Exception as exc:
            self._report_ui_error('RIGHT TAB {}'.format(tab), exc)

    def _build_right_tab(self):
        """Build the utility panel behind an exception boundary (Android-safe)."""
        try:
            self._build_right_tab_impl()
        except Exception as exc:
            self._report_ui_error('RIGHT PANEL', exc)
            try:
                self.right_body.clear_widgets()
                self.right_body.add_widget(label('PANEL ERROR', 9, RED,
                    size_hint_y=None, height=dp(24)))
                self.right_body.add_widget(label(str(exc)[:180], 7, MUTED,
                    size_hint_y=None, height=dp(52)))
            except Exception:
                pass

    def _build_right_tab_impl(self):
        self.right_body.clear_widgets()
        tab = self.right_tab

        if tab == 'METER':
            self._build_right_mixer()
            return

        if tab == 'SAMPLE':
            self.right_body.add_widget(label('SAMPLE TOOLS', 9, MUTED,
                                             size_hint_y=None, height=dp(22)))
            self.right_body.add_widget(make_button('BROWSER', lambda *_: self._right_action(self.browser), height=dp(32), font=8))
            return
        if tab == 'preset':
            # Presets is intentionally an empty workspace for now.
            return

        # '+' tab: every former bottom-panel section is selected here.
        self.right_body.add_widget(label('WORKSPACES / SETTINGS', 9, MUTED,
                                         size_hint_y=None, height=dp(24)))
        self.right_body.add_widget(label('Select a section; its full controls open below.', 7, MUTED,
                                         size_hint_y=None, height=dp(34)))
        for tabname in ('Rack', 'Instrument', 'Sampler', 'Piano Roll',
                        'Control', 'Mixer', 'Marker'):
            caption = 'CONTROLLER' if tabname == 'Control' else tabname.upper()
            b = make_button(caption,
                            lambda _b, n=tabname: self._right_action(self.show_bottom_tab, n),
                            bg=GREEN if self.mixer_open and self.bottom_tab == tabname else PANEL_LIGHT,
                            height=dp(34), font=9)
            self.right_body.add_widget(b)
        self.right_body.add_widget(make_button('BROWSER', lambda *_: self._right_action(self.browser),
                                               height=dp(34), font=9))

    def _build_color_panel(self):
        track = self.selected_track
        self.right_body.add_widget(label('CHANNEL COLOR', 9, MUTED,
                                         size_hint_y=None, height=dp(24)))
        if not track:
            self.right_body.add_widget(label('Select a channel first', 8, MUTED))
            return
        self.right_body.add_widget(label(track['name'], 10, TEXT,
                                         size_hint_y=None, height=dp(25)))
        palette = CHANNEL_PALETTE
        for row_start in range(0, len(palette), 4):
            row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(3))
            for color in palette[row_start:row_start + 4]:
                swatch = make_button('COLOR', lambda _b, c=color: self._right_action(self.set_track_color, track, c),
                                     bg=color, height=dp(30), font=13)
                swatch.size_hint_x = 1
                row.add_widget(swatch)
            self.right_body.add_widget(row)
        self.right_body.add_widget(make_button('DEFAULT COLOR',
            lambda *_: self._right_action(self.set_track_color, track, TRACK_COLORS.get(track['type'], (.4,.4,.4,1))),
            height=dp(32), font=8))

    def set_track_color(self, track, color):
        track['color'] = tuple(color)
        self._refresh_track_color(track)
        if self.side_open:
            self._build_side_panel()
        self.status.text = 'COLOR UPDATED - ' + track['name'].upper()

    @staticmethod
    def _channel_surface(color, factor=.58):
        return (min(1, color[0]*factor), min(1, color[1]*factor),
                min(1, color[2]*factor), 1)

    def _refresh_track_color(self, track):
        for t, btn in self.track_buttons:
            if t is track:
                btn._channel_bg_color = self._channel_surface(track['color'], .48)
                if hasattr(btn, '_bg_color_instruction'):
                    btn._bg_color_instruction.rgba = btn._channel_bg_color
                break
        for row in self.rows:
            if row.track is track:
                row.redraw()
        if self.mixer_open:
            self._rebuild_mixer()

    def _push_undo(self):
        snapshot = [[dict(c) for c in row.patterns] for row in self.rows]
        self.undo_stack.append(snapshot)
        if len(self.undo_stack) > 60:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def _restore_clip_snapshot(self, snapshot):
        for row, clips in zip(self.rows, snapshot):
            row.patterns = [dict(c) for c in clips]
            row.redraw()
        self.selected_clip = None

    def _find_clip_row(self, clip):
        for row in self.rows:
            if clip in row.patterns:
                return row
        return None

    def split_clip(self, track, clip, position):
        row = next((r for r in self.rows if r.track is track), None)
        if not row:
            return
        cut = max(clip['start'] + PatternLane.MIN_CLIP,
                  min(clip['start'] + clip['length'] - PatternLane.MIN_CLIP, position))
        if cut <= clip['start'] or cut >= clip['start'] + clip['length']:
            self.status.text = 'MOVE THE SPLIT POINT INSIDE THE CLIP'
            return
        self._push_undo()
        old_end = clip['start'] + clip['length']
        old_length = clip['length']
        left_length = cut - clip['start']
        right_length = old_end - cut
        right = dict(clip)
        if clip.get('is_audio'):
            source_offset = clip.get('source_offset', 0.0)
            source_length = clip.get('source_length', old_length)
            ratio = source_length / max(PatternLane.MIN_CLIP, old_length)
            clip['source_length'] = left_length * ratio
            right['source_offset'] = source_offset + left_length * ratio
            right['source_length'] = right_length * ratio
        clip['length'] = left_length
        right['start'] = cut
        right['length'] = right_length
        row.patterns.insert(row.patterns.index(clip) + 1, right)
        self.selected_clip = right
        row.redraw()
        self.status.text = 'CLIP SPLIT'

    def delete_selected_clip(self):
        clip = self.selected_clip
        row = self._find_clip_row(clip) if clip else None
        if not row:
            self.status.text = 'SELECT A CLIP FIRST'
            return
        self._push_undo()
        row.patterns.remove(clip)
        self.selected_clip = None
        row.redraw()
        self.status.text = 'CLIP DELETED'

    def copy_selected_clip(self):
        clip = self.selected_clip
        if not clip:
            self.status.text = 'SELECT A CLIP FIRST'
            return
        self.clipboard = dict(clip)
        self.status.text = 'CLIP COPIED'

    def paste_clip(self):
        if not self.clipboard or not self.selected_track:
            self.status.text = 'COPY A CLIP AND SELECT A CHANNEL FIRST'
            return
        if not self._track_accepts_clips(self.selected_track):
            self.status.text = 'CLIPS ONLY ON MIDI / AUDIO TRACKS'
            return
        row = next((r for r in self.rows if r.track is self.selected_track), None)
        if not row:
            return
        self._push_undo()
        clip = dict(self.clipboard)
        clip['start'] = min(1 - clip['length'], clip['start'] + clip['length'])
        row.patterns.append(clip)
        self.selected_clip = clip
        row.redraw()
        self.status.text = 'CLIP PASTED'

    def duplicate_selected_clip(self):
        clip = self.selected_clip
        row = self._find_clip_row(clip) if clip else None
        if not row:
            self.status.text = 'SELECT A CLIP FIRST'
            return
        if not self._track_accepts_clips(row.track):
            self.status.text = 'CLIPS ONLY ON MIDI / AUDIO TRACKS'
            return
        self._push_undo()
        duplicate = dict(clip)
        duplicate['start'] = min(1 - duplicate['length'],
                                duplicate['start'] + duplicate['length'])
        row.patterns.append(duplicate)
        self.selected_clip = duplicate
        row.redraw()
        self.status.text = 'CLIP DUPLICATED'

    def undo_edit(self):
        if not self.undo_stack:
            self.status.text = 'NOTHING TO UNDO'
            return
        current = [[dict(c) for c in row.patterns] for row in self.rows]
        self.redo_stack.append(current)
        self._restore_clip_snapshot(self.undo_stack.pop())
        self.status.text = 'UNDO'

    def redo_edit(self):
        if not self.redo_stack:
            self.status.text = 'NOTHING TO REDO'
            return
        current = [[dict(c) for c in row.patterns] for row in self.rows]
        self.undo_stack.append(current)
        self._restore_clip_snapshot(self.redo_stack.pop())
        self.status.text = 'REDO'

    # ------------------------------------------------------------------
    # ---------------- Shared editing toolbar ----------------
    def _toolbar_action(self, action):
        tool_modes = ('SELECT', 'DRAW', 'SPLIT', 'MOVE', 'TRIM', 'RANGE')
        if action in tool_modes:
            # Arrange/timeline tools are independent from Piano Roll tools.
            # Changing one must not overwrite the Piano Roll editor's tool.
            self.active_tool = action
            for name, button in self.tool_buttons.items():
                button.background_color = GREEN if name == action else PANEL_LIGHT
            self.status.text = 'ACTIVE TOOL: ' + action
        elif action == 'SNAP':
            self.snap_enabled = not self.snap_enabled
            self.tool_buttons['SNAP'].background_color = GREEN if self.snap_enabled else PANEL_LIGHT
            self.status.text = 'SNAP ' + ('ON' if self.snap_enabled else 'OFF')
            if self.piano_snap_button is not None:
                self.piano_snap_button.text = 'SNAP ON' if self.snap_enabled else 'SNAP OFF'
                self.piano_snap_button.background_color = GREEN if self.snap_enabled else PANEL_LIGHT
            if self.fullscreen_layer:
                self._build_fullscreen_piano_controls()
        elif action == 'FIT':
            self.zoom = 1.0
            self.timeline_w = BASE_TIMELINE_W
            self.rows_box.width = self.timeline_w
            for row in self.rows:
                row.width = self.timeline_w
                row.redraw()
            self.ruler.redraw()
            self._update_playlist_playhead_line()
            self.status.text = 'TIMELINE FIT'
        elif action == 'COPY':
            self.copy_selected_clip()
        elif action == 'PASTE':
            self.paste_clip()
        elif action in ('DELETE',):
            self.delete_selected_clip()
        elif action == 'DUPLICATE':
            self.duplicate_selected_clip()
        elif action == 'UNDO':
            self.undo_edit()
        elif action == 'REDO':
            self.redo_edit()
        else:
            self.status.text = action

    # ------------------------------------------------------------------
    def timeline_fraction_to_screen_x(self, fraction, viewport_widget):
        """One coordinate transform shared by ruler, clips and full-height playhead."""
        content_w = max(1.0, float(getattr(self, 'timeline_w', viewport_widget.width)))
        visible_w = max(1.0, float(viewport_widget.width))
        scroll_range = max(0.0, content_w - visible_w)
        scroll_offset = scroll_range * float(getattr(self.timeline_scroll, 'scroll_x', 0.0)) \
            if hasattr(self, 'timeline_scroll') else 0.0
        return viewport_widget.x + content_w * max(0.0, min(1.0, fraction)) - scroll_offset

    def _update_playlist_playhead_line(self, *_):
        if not hasattr(self, 'playhead_line') or not hasattr(self, 'timeline_scroll'):
            return
        viewport = self.timeline_scroll
        x = self.timeline_fraction_to_screen_x(self.playhead, viewport)
        # Opaque foreground rectangle: solid and uninterrupted over all grid lines.
        self.playhead_line.pos = (x - dp(1.75), viewport.y)
        self.playhead_line.size = (dp(3.5), viewport.height)

    def _refresh_playhead_views(self):
        self._update_playlist_playhead_line()
        if hasattr(self, 'ruler') and self.ruler:
            self.ruler.redraw()
        for row in getattr(self, 'rows', []):
            row.redraw()
        if self.piano_editor:
            self.piano_editor.redraw()
        if self.fullscreen_ruler:
            self.fullscreen_ruler.redraw()

    def toggle_follow_playhead(self, *_):
        self.follow_playhead = not getattr(self, 'follow_playhead', False)
        self.follow_btn.background_color = GREEN if self.follow_playhead else PANEL_LIGHT
        self.status.text = 'PLAYHEAD FOLLOW ON' if self.follow_playhead \
            else 'PLAYHEAD FOLLOW OFF'

    def toggle_all_mute(self, *_):
        self.all_tracks_muted = not getattr(self, 'all_tracks_muted', False)
        for track in self.tracks:
            track['muted'] = self.all_tracks_muted
            track['solo'] = False
        self.all_ms_btn.background_color = PANEL_LIGHT
        self.all_ms_btn._icon_kind = 'mute_solo'; self.all_ms_btn.text = ''
        if self.mixer_open:
            self._rebuild_mixer()
        self.status.text = 'ALL TRACKS MUTED' if self.all_tracks_muted \
            else 'ALL TRACKS UNMUTED'

    def toggle_playlist(self, *_):
        """MENU button: open / close the Playlist panel."""
        self.left_open = not self.left_open
        self.left_panel.width = self.left_w if self.left_open else 0
        self.left_panel.opacity = 1 if self.left_open else 0
        self.left_panel.disabled = not self.left_open
        self.status.text = 'PLAYLIST OPEN' if self.left_open else 'PLAYLIST CLOSED'
        self._layout_guides()

    def toggle_side(self, *_):
        """< button inside the Playlist: open / close the hidden panel."""
        self.side_open = not self.side_open
        if self.side_open:
            self._build_side_panel()
        self.side_panel.width = self.side_w if self.side_open else 0
        self.side_panel.opacity = 1 if self.side_open else 0
        self.side_panel.disabled = not self.side_open
        self.side_btn._icon_kind = 'panel_left'; self.side_btn.text = ''; self.side_btn._redraw_skin()
        self.status.text = 'SIDE PANEL OPEN' if self.side_open else 'SIDE PANEL CLOSED'
        self._layout_guides()

    def _build_side_panel(self):
        self.side_panel.clear_widgets()
        track = self.selected_track
        self.side_panel.add_widget(label('CHANNEL', 9, MUTED,
                                         size_hint_y=None, height=dp(22)))
        if not track:
            self.side_panel.add_widget(label('Select a channel', 8, MUTED))
            return
        self.side_panel.add_widget(label(track['name'], 9, TEXT,
                                         size_hint_y=None, height=dp(24)))

        if track['type'] == TRACK_AUX:
            self._build_aux_side_panel(track)
            return
        if track['type'] == TRACK_FOLDER:
            self._build_folder_side_panel(track)
            return

        if track['type'] == TRACK_FX:
            self.side_panel.add_widget(make_button(
                track.get('input_mode', 'INPUT 1/2'),
                lambda *_: self._cycle_input_route(), height=dp(30), font=8))
            self.side_panel.add_widget(make_button(
                track.get('output_mode', 'OUTPUT 1/2'),
                lambda *_: self._cycle_output_route(), height=dp(30), font=8))
            self._build_slot_section(track, 'sends', 'SENDS')
            self._build_slot_section(track, 'inserts', 'INSERTS')
        elif track['type'] == TRACK_GROUP:
            self.side_panel.add_widget(make_button(
                track.get('input_mode', 'INPUT 1/2'),
                lambda *_: self._cycle_input_route(), height=dp(30), font=8))
            self.side_panel.add_widget(make_button(
                track.get('output_mode', 'OUTPUT 1/2'),
                lambda *_: self._cycle_output_route(), height=dp(30), font=8))
            self._build_slot_section(track, 'inserts', 'INSERTS')
            self._build_slot_section(track, 'sends', 'SENDS')
        else:
            self.side_panel.add_widget(make_button(
                track.get('input_mode', 'INPUT 1/2'),
                lambda *_: self._cycle_input_route(), height=dp(30), font=8))
            self.side_panel.add_widget(make_button(
                track.get('output_mode', 'OUTPUT 1/2'),
                lambda *_: self._cycle_output_route(), height=dp(30), font=8))

        self._build_side_palette(track)

    def _build_side_palette(self, track):
        self.side_panel.add_widget(label('CHANNEL COLOR', 8, MUTED,
                                         size_hint_y=None, height=dp(22)))
        if not track.get('palette_open', False):
            self.side_panel.add_widget(make_button(
                'SHOW COLOR PALETTE', lambda *_: self._toggle_side_palette(track),
                height=dp(29), font=7))
            return
        self.side_panel.add_widget(make_button(
            'HIDE COLOR PALETTE', lambda *_: self._toggle_side_palette(track),
            height=dp(25), font=7))
        palette_scroll = make_scroll(
            do_scroll_x=False, do_scroll_y=True, size_hint_y=None,
            height=min(dp(156), max(dp(96), Window.height * .22)),
            bar_width=dp(3), scroll_type=['bars', 'content'])
        palette_rows = BoxLayout(orientation='vertical', size_hint_y=None,
                                 spacing=dp(2), padding=(dp(1), dp(1)))
        palette_rows.bind(minimum_height=palette_rows.setter('height'))
        for start in range(0, len(CHANNEL_PALETTE), 4):
            row = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(2))
            for color in CHANNEL_PALETTE[start:start+4]:
                row.add_widget(make_button(
                    '●', lambda _b, c=color, t=track: self.set_track_color(t, c),
                    bg=color, height=dp(28), font=11))
            palette_rows.add_widget(row)
        palette_scroll.add_widget(palette_rows)
        self.side_panel.add_widget(palette_scroll)
        self.side_panel.add_widget(make_button(
            'DEFAULT COLOR',
            lambda *_: self.set_track_color(
                track, TRACK_COLORS.get(track['type'], (.4,.4,.4,1))),
            height=dp(29), font=7))

    def _toggle_side_palette(self, track):
        track['palette_open'] = not track.get('palette_open', False)
        if self.side_open:
            self._build_side_panel()

    def _build_slot_section(self, track, key, title):
        self.side_panel.add_widget(label(title, 8, MUTED,
                                         size_hint_y=None, height=dp(20)))
        slots = track.setdefault(key, [])
        for index in range(max(4, len(slots))):
            value = slots[index] if index < len(slots) else ''
            caption = value if value else '+ EMPTY'
            self.side_panel.add_widget(set_icon(make_button(
                caption, lambda _b, t=track, k=key, i=index:
                self._edit_plugin_slot(t, k, i), height=dp(29), font=7),
                'plug' if value else 'slot_empty'))

    def _edit_plugin_slot(self, track, key, index):
        slots = track.setdefault(key, [])
        current = slots[index] if index < len(slots) else ''
        content = BoxLayout(orientation='vertical', padding=dp(6), spacing=dp(4))
        popup = Popup(title='{} SLOT {}'.format(key.upper(), index + 1),
                      content=content, size_hint=(.82, .42))
        content.add_widget(label('PLUGIN NAME', 8, MUTED,
                                 size_hint_y=None, height=dp(22)))
        field = TextInput(text=current, multiline=False, font_size=dp(11),
                          background_normal='', background_active='',
                          background_color=PANEL_LIGHT, foreground_color=TEXT)
        content.add_widget(field)
        actions = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        def save(*_):
            while len(slots) <= index:
                slots.append('')
            slots[index] = field.text.strip()
            popup.dismiss()
            self._build_side_panel()
        actions.add_widget(make_button('ACCEPT', save, bg=GREEN, height=dp(34), font=8))
        actions.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(),
                                       bg=RED, height=dp(34), font=8))
        content.add_widget(actions)
        popup.open()

    def _build_aux_side_panel(self, track):
        self._build_side_palette(track)
        self.side_panel.add_widget(label('AUX CHANNEL ASSIGNMENTS', 8, MUTED,
                                         size_hint_y=None, height=dp(24)))
        members = track.setdefault('aux_members', [])
        for index in range(max(6, len(members))):
            member = members[index] if index < len(members) else None
            caption = member.get('name', '＋ EMPTY') if member else '＋ EMPTY'
            self.side_panel.add_widget(set_icon(make_button(
                caption, lambda _b, t=track, i=index: self._choose_aux_member(t, i),
                height=dp(30), font=7), 'link' if member else 'slot_empty'))

    def _choose_aux_member(self, aux_track, slot_index):
        candidates = [t for t in self.tracks
                      if t is not aux_track and t['type'] not in (TRACK_FOLDER, TRACK_AUX)
                      and t.get('aux_parent') is not aux_track]
        content = BoxLayout(orientation='vertical', padding=dp(6), spacing=dp(3))
        popup = Popup(title='CONNECT CHANNEL TO AUX', content=content,
                      size_hint=(.88, .75))
        sc = make_scroll(do_scroll_x=False, do_scroll_y=True, size_hint=(1, 1))
        listing = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(3))
        listing.bind(minimum_height=listing.setter('height'))
        for candidate in candidates:
            listing.add_widget(set_icon(make_button(candidate['name'],
                lambda _b, c=candidate: self._assign_aux_member(aux_track, slot_index, c, popup),
                height=dp(34), font=8), 'link'))
        sc.add_widget(listing)
        content.add_widget(sc)
        content.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(),
                                       bg=RED, height=dp(34), font=8))
        popup.open()

    def _assign_aux_member(self, aux_track, slot_index, member, popup):
        members = aux_track.setdefault('aux_members', [])
        old_aux = member.get('aux_parent')
        if old_aux and member in old_aux.get('aux_members', []):
            old_aux['aux_members'].remove(member)
        while len(members) <= slot_index:
            members.append(None)
        members[slot_index] = member
        member['aux_parent'] = aux_track
        member['aux_base_volume_db'] = float(member.get('volume_db', 0.0))
        aux_delta = float(aux_track.get('volume_db', 0.0))
        member['volume_db'] = max(-36.0, min(6.0,
            member['aux_base_volume_db'] + aux_delta))
        popup.dismiss()
        self._build_side_panel()
        if self.mixer_open:
            self._rebuild_mixer()
        self.status.text = member['name'].upper() + ' CONNECTED TO AUX'

    def _build_folder_side_panel(self, folder):
        self.side_panel.add_widget(label('FOLDER MEMBERS', 8, MUTED,
                                         size_hint_y=None, height=dp(22)))
        members = folder.setdefault('folder_members', [])
        for candidate in self.tracks:
            if candidate is folder or candidate['type'] == TRACK_FOLDER:
                continue
            active = candidate in members
            self.side_panel.add_widget(make_button(
                ('✓ ' if active else '+ ') + candidate['name'],
                lambda _b, c=candidate, f=folder: self._toggle_folder_member(f, c),
                bg=GREEN if active else PANEL_LIGHT, height=dp(31), font=7))

    def _toggle_folder_member(self, folder, member):
        if member in folder.setdefault('folder_members', []):
            folder['folder_members'].remove(member)
            member['parent'] = None
        else:
            old_parent = member.get('parent')
            if old_parent and member in old_parent.get('folder_members', []):
                old_parent['folder_members'].remove(member)
            folder['folder_members'].append(member)
            member['parent'] = folder
        self._refresh_track_layout()
        if self.side_open:
            self._build_side_panel()
        if self.mixer_open:
            self._rebuild_mixer()
        self.status.text = 'FOLDER MEMBERS UPDATED'

    def _refresh_track_layout(self):
        """Rebuild Playlist rows with visible gaps around folder member blocks."""
        pair_by_track = {id(t): (t, h) for t, h in self.track_buttons}
        row_by_track = {id(r.track): r for r in self.rows}
        self.track_list.clear_widgets()
        self.rows_box.clear_widgets()
        ordered = []
        emitted = set()
        for track in self.tracks:
            if track.get('parent') is not None or id(track) in emitted:
                continue
            ordered.append(track)
            emitted.add(id(track))
            if track['type'] == TRACK_FOLDER:
                for member in track.get('folder_members', []):
                    if id(member) not in emitted and member in self.tracks:
                        ordered.append(member)
                        emitted.add(id(member))
        for track in self.tracks:
            if id(track) not in emitted:
                ordered.append(track)
        for index, track in enumerate(ordered):
            if index:
                previous = ordered[index - 1]
                previous_block = (previous if previous['type'] == TRACK_FOLDER
                                  else previous.get('parent'))
                current_block = (track if track['type'] == TRACK_FOLDER
                                 else track.get('parent'))
                if previous_block is not current_block and (
                        previous_block is not None or current_block is not None):
                    self._add_playlist_gap()
            pair = pair_by_track.get(id(track))
            row = row_by_track.get(id(track))
            if pair:
                self.track_list.add_widget(pair[1])
            if row:
                self.rows_box.add_widget(row)
        self._layout_guides()

    def _add_playlist_gap(self):
        gap_h = dp(5)
        spacer_left = Widget(size_hint_y=None, height=gap_h)
        spacer_timeline = Widget(size_hint_y=None, height=gap_h)
        self.track_list.add_widget(spacer_left)
        self.rows_box.add_widget(spacer_timeline)

    def _cycle_input_route(self, *_):
        if self.selected_track:
            mode = self.selected_track.get('input_mode', 'INPUT 1/2')
            self.selected_track['input_mode'] = 'INPUT 3/4' if mode == 'INPUT 1/2' else 'INPUT 1/2'
            self.status.text = 'INPUT: ' + self.selected_track['input_mode']
            if self.side_open:
                self._build_side_panel()

    def toggle_right(self, *_):
        """TOOLS button: open / close the right panel."""
        self.right_open = not self.right_open
        self.right_panel.width = self.right_w if self.right_open else 0
        self.right_panel.opacity = 1 if self.right_open else 0
        self.right_panel.disabled = not self.right_open
        self._layout_guides()

# enter part3
    # ------------------------------------------------------------------
    # ---------------- Transport ----------------
    def _build_top_transport(self):
        def button(kind, action):
            b = make_icon_button(kind, action, width=dp(34))
            set_lit(b, False, PANEL_LIGHT)
            return b
        row = BoxLayout(spacing=dp(3), size_hint_x=None)
        row.add_widget(Widget())
        for kind, action in (('rewind', lambda *_: self.step_bar(-1)), ('forward', lambda *_: self.step_bar(1)),
                             ('prev_marker', lambda *_: self.jump_marker(-1)), ('next_marker', lambda *_: self.jump_marker(1))):
            row.add_widget(button(kind, action))
        row.add_widget(Widget(size_hint_x=None, width=dp(6)))
        row.add_widget(button('to_start', lambda *_: self.seek(0.0)))
        self.stop_btn = button('stop', self.stop)
        self.play_btn = button('play', self.toggle_play)
        self.rec_top_btn = button('record', self.record)
        self.loop_btn = button('loop', self.toggle_loop)
        for b in (self.stop_btn, self.play_btn, self.rec_top_btn, self.loop_btn):
            row.add_widget(b)
        row.add_widget(Widget(size_hint_x=None, width=dp(6)))
        self.click_btn = button('click', self.toggle_click)
        self.countin_btn = button('countin', self.toggle_count_in)
        for b in (self.click_btn, self.countin_btn, button('tap', self.tap_tempo),
                  button('quantize', self.quantize_notes), button('save', lambda *_: self.save_project()),
                  button('load', self.confirm_load)):
            row.add_widget(b)
        row.add_widget(Widget())
        set_lit(self.stop_btn, True, (.42, .45, .50, 1))
        scroll = make_scroll(do_scroll_x=True, do_scroll_y=False, bar_width=dp(2))
        scroll.add_widget(row)
        scroll.bind(width=lambda _w, v: setattr(row, 'width', max(v, dp(580))))
        row.width = dp(580)
        return scroll

    def seek(self, position):
        self.playhead = max(0.0, min(1.0 - 1e-6, position))
        self._last_rack_step = self._last_beat = -1
        self._last_pos = None
        for row in self.rows:
            row.progress = self.playhead
        self._refresh_playhead_views()

    def step_bar(self, direction):
        self.seek((round(self.playhead * BARS) + direction) / float(BARS))

    def jump_marker(self, direction):
        starts = sorted(m['start'] for m in self.markers)
        if direction > 0:
            found = [s for s in starts if s > self.playhead + 1e-6]
        else:
            found = [s for s in reversed(starts) if s < self.playhead - 1e-6]
        if found:
            self.seek(found[0])
        else:
            self.status.text = 'NO MARKER THERE'

    def toggle_click(self, *_):
        self.click_on = not self.click_on
        self._last_beat = -1
        set_lit(self.click_btn, self.click_on, (.12, .48, .80, 1))

    def toggle_count_in(self, *_):
        self.count_in = not self.count_in
        set_lit(self.countin_btn, self.count_in, (.12, .48, .80, 1))

    def _click(self, beat):
        kind = 'PERC' if beat % self.beats_per_bar == 0 else 'RIM'
        self.sound_bank.play(self.sound_bank.drum(kind), .8)

    def tap_tempo(self, *_):
        now = time.time()
        if self._taps and now - self._taps[-1] > 2.0:
            self._taps = []
        self._taps = (self._taps + [now])[-5:]
        if len(self._taps) > 1:
            gap = (self._taps[-1] - self._taps[0]) / (len(self._taps) - 1)
            self.bpm = max(30, min(300, int(round(60.0 / max(.05, gap)))))
            self.status.text = '{} BPM'.format(self.bpm)

    def quantize_notes(self, *_):
        clip_ = self.selected_clip
        if not clip_ or not clip_.get('notes'):
            self.status.text = 'SELECT A MIDI CLIP WITH NOTES'
            return
        self._push_undo()
        unit = self.grid_unit
        clip_['notes'] = [dict(n, start=round(n.get('start', 0) / unit) * unit) for n in clip_['notes']]
        if self.piano_editor is not None:
            self.piano_editor.notes = clip_['notes']
            self.piano_editor.redraw()
        for row in self.rows:
            row.redraw()

    def _start_playing(self, *_):
        self._count_event = None
        self.is_playing = True
        self._last_rack_step = self._last_beat = -1
        self._last_pos = None
        set_lit(self.play_btn, True, (.10, .62, .28, 1))
        set_lit(self.stop_btn, False, PANEL_LIGHT)
        self._clock = Clock.schedule_interval(self.advance_playhead, 1 / 60)

    def toggle_play(self, *_):
        if self.is_playing or self._count_event:
            self.pause()
        elif not self.count_in:
            self._start_playing()
        else:
            beats = [0]

            def tick(*_):
                if beats[0] >= self.beats_per_bar:
                    self._count_event.cancel()
                    self._start_playing()
                    return
                self._click(beats[0])
                beats[0] += 1

            set_lit(self.play_btn, True, (.75, .55, .10, 1))
            self._count_event = Clock.schedule_interval(tick, 60.0 / self.bpm)
            tick()

    def advance_playhead(self, dt):
        # One shared musical fraction drives every visible playhead.
        beats_per_project = max(1.0, BARS * self.beats_per_bar)
        self.playhead += (self.bpm / 60.0) * dt / beats_per_project
        if self.loop_enabled and self.loop_end > self.loop_start:
            if self.playhead >= self.loop_end or self.playhead < self.loop_start:
                self.playhead = self.loop_start
        elif self.playhead >= 1.0:
            self.playhead %= 1.0
        if self.follow_playhead and hasattr(self, 'timeline_scroll'):
            self.timeline_scroll.scroll_x = max(0.0, min(1.0, self.playhead))
        self._update_playlist_playhead_line()
        for row in self.rows:
            row.progress = self.playhead
            row.move_playhead()
        self._play_rack_step()
        self._play_notes()
        beat = int(self.playhead * BARS * self.beats_per_bar)
        if self.click_on and beat != self._last_beat:
            self._click(beat)
        self._last_beat = beat
        if hasattr(self, 'ruler'):
            self.ruler.redraw()
        if self.piano_editor is not None and self.piano_editor.parent:
            self.piano_editor.redraw()
        if self.fullscreen_ruler is not None:
            self.fullscreen_ruler.redraw()

    def pause(self):
        self.is_playing = False
        self._last_rack_step = -1
        if self._clock:
            self._clock.cancel()
            self._clock = None
        if self._count_event:
            self._count_event.cancel()
            self._count_event = None
        set_lit(self.play_btn, False, PANEL_LIGHT)
        set_lit(self.stop_btn, True, (.42, .45, .50, 1))
        if self.piano_editor is not None:
            self.piano_editor.redraw()
        if self.fullscreen_ruler is not None:
            self.fullscreen_ruler.redraw()
        if hasattr(self, 'ruler'):
            self.ruler.redraw()
        self.status.text = 'PAUSED'

    def stop(self, *_):
        self.pause()
        self.playhead = 0
        self._update_playlist_playhead_line()
        for row in self.rows:
            row.progress = 0
            row.redraw()
        if self.piano_editor is not None:
            self.piano_editor.redraw()
        if self.fullscreen_ruler is not None:
            self.fullscreen_ruler.redraw()
        if hasattr(self, 'ruler'):
            self.ruler.redraw()
        self.status.text = 'STOPPED  -  PLAYHEAD RESET'

    def record(self, *_):
        self.rec_armed_top = not getattr(self, 'rec_armed_top', False)
        set_lit(self.rec_top_btn, self.rec_armed_top, RED)
        self.status.text = 'RECORD UI ONLY  -  AUDIO ENGINE NOT CONNECTED'

    def edit_tempo(self, *_):
        box = BoxLayout(orientation='vertical', padding=dp(8), spacing=dp(6))
        field = TextInput(text=str(self.bpm), input_filter='int', multiline=False,
                          size_hint_y=None, height=dp(42))
        box.add_widget(label('Tempo (30-300 BPM)', 12))
        box.add_widget(field)
        popup = Popup(title='PROJECT TEMPO', content=box, size_hint=(.8, .34))

        def apply(*_):
            try:
                self.bpm = max(30, min(300, int(field.text)))
                self.tempo_btn.text = '{} BPM'.format(self.bpm)
                self.status.text = 'TEMPO SET TO {} BPM'.format(self.bpm)
            except ValueError:
                self.status.text = 'ENTER A VALID BPM VALUE'
            popup.dismiss()

        box.add_widget(make_button('APPLY', apply))
        popup.open()

    def _request_track_freeze(self, track, button):
        # UI placeholder only. Real rendering is intentionally deferred until
        # the audio engine can render MIDI/audio with the channel processing chain.
        track['freeze_pending'] = not track.get('freeze_pending', False)
        button.background_color = GREEN if track['freeze_pending'] else PANEL_LIGHT
        self.status.text = ('{} FREEZE QUEUED - AUDIO ENGINE PENDING'.format(track['name'].upper())
                            if track['freeze_pending'] else
                            '{} FREEZE REQUEST CLEARED'.format(track['name'].upper()))

    def _cycle_track_height(self, track, button):
        # Three per-track sizes: default -> maximum -> minimum -> default.
        mode = (int(track.get('height_mode', 0)) + 1) % 3
        track['height_mode'] = mode
        factors = (1.0, 2.0, .65)
        row_h = ROW_H * self.vertical_zoom * factors[mode]
        for row, (item, header) in zip(self.rows, self.track_buttons):
            if item is track:
                row.height = row_h
                header.height = row_h
                row.redraw()
                break
        button.text = ('↕' if mode == 0 else '▲' if mode == 1 else '▼')
        self.status.text = '{} TRACK SIZE: {}'.format(
            track['name'].upper(), ('DEFAULT', 'MAXIMUM', 'MINIMUM')[mode])

    def set_zoom(self, factor, update_status=True):
        self.zoom = max(0.5, min(6.0, self.zoom * factor))
        self.timeline_w = BASE_TIMELINE_W * self.zoom
        self.rows_box.width = self.timeline_w
        for row in self.rows:
            row.width = self.timeline_w
            row.redraw()
        self.ruler.redraw()
        self._update_playlist_playhead_line()
        if update_status:
            self.status.text = 'HORIZONTAL ZOOM  {:.0f}%'.format(self.zoom * 100)

    def set_vertical_zoom(self, factor, update_status=True):
        self.vertical_zoom = max(.65, min(2.5, self.vertical_zoom * factor))
        row_h = ROW_H * self.vertical_zoom
        for row, (track, header) in zip(self.rows, self.track_buttons):
            row.height = row_h
            header.height = row_h
            row.redraw()
        if update_status:
            self.status.text = 'TRACK HEIGHT  {:.0f}%'.format(self.vertical_zoom * 100)

    def toggle_loop(self, *_):
        self.loop_enabled = not self.loop_enabled
        set_lit(self.loop_btn, self.loop_enabled, (.10, .58, .36, 1))
        self.status.text = 'LOOP ON - DRAG RULER TO SET RANGE' if self.loop_enabled else 'LOOP OFF'
        self.ruler.redraw()
        if self.piano_editor:
            self.piano_editor.redraw()
        if getattr(self, 'piano_dock_ruler', None):
            self.piano_dock_ruler.redraw()
        if self.fullscreen_layer:
            self._build_fullscreen_piano_controls()
            if hasattr(self,'fullscreen_ruler') and self.fullscreen_ruler:
                self.fullscreen_ruler.redraw()

    # ------------------------------------------------------------------
    # ---------------- Bottom panel (Mixer / Piano Roll / Instrument) ----------------
    def show_bottom_tab(self, tab):
        # CONTROL is the user-facing name; keep Controllers as a backwards-compatible alias.
        if tab in ('Controller', 'Controllers', 'MIDI Controller'):
            tab = 'Control'
        # The right '+' panel selects the workspace; the bottom dock only shows its content.
        # Selecting the active workspace again should keep it open, not close it.
        self.bottom_tab = tab
        self.mixer_open = True
        try:
            self._rebuild_mixer()
        except Exception as exc:
            # Keep the app alive on Android and expose the failing workspace.
            self.mixer_open = False
            self.bottom_mixer.clear_widgets()
            self.bottom_mixer.height = 0
            self.bottom_mixer.opacity = 0
            self.bottom_resize_handle.height = 0
            self.bottom_resize_handle.opacity = 0
            self.bottom_resize_handle.disabled = True
            self.status.text = ('WORKSPACE ERROR [{}]: {}'.format(
                tab.upper(), str(exc)[:100]))
            return
        # Cancel a previous close animation before showing the dock again.  A
        # close animation left running can otherwise collapse a newly opened tab.
        Animation.cancel_all(self.bottom_mixer)
        self.bottom_resize_handle.height = dp(20)
        self.bottom_resize_handle.opacity = 1
        self.bottom_resize_handle.disabled = False
        self.bottom_resize_handle.pos = (dp(8), self.bottom_dock_base_y + max(dp(2), self.bottom_mixer.height - dp(25)))

        if self.bottom_mixer.height < dp(10):
            self.bottom_mixer.height = (
                min(dp(470), max(dp(365), Window.height * .54))
                if tab in ('Sampler', 'Marker') else self.mixer_height
            )
        self.bottom_mixer.opacity = 1

        # Keep a stable parent reference: remove_widget() clears widget.parent.
        # The old code dereferenced self.bottom_mixer.parent again immediately
        # after removal, so the second add_widget raised and the dock stayed hidden.
        dock_parent = self.bottom_mixer.parent
        handle_parent = self.bottom_resize_handle.parent
        if dock_parent is not None:
            dock_parent.remove_widget(self.bottom_mixer)
            dock_parent.add_widget(self.bottom_mixer)
        if handle_parent is not None:
            handle_parent.remove_widget(self.bottom_resize_handle)
            handle_parent.add_widget(self.bottom_resize_handle)

        # The resize grip is overlaid inside the lower edge of the dock.
        self.bottom_resize_handle.pos = (dp(8), self.bottom_dock_base_y + max(dp(2), self.bottom_mixer.height - dp(25)))
        # When switching workspaces, keep the user's manually chosen dock height.
        if getattr(self, 'right_tab', None) == '+':
            self._build_right_tab()

    def open_mixer(self, *_):
        if self.mixer_open and self.bottom_mixer.height > dp(10) \
                and self.bottom_tab == 'Mixer':
            self.close_bottom_mixer()
            return
        self.show_bottom_tab('Mixer')

    def close_bottom_mixer(self, *_):
        if not self.mixer_open:
            return
        self.mixer_open = False
        self.bottom_resize_handle.height = 0
        self.bottom_resize_handle.opacity = 0
        self.bottom_resize_handle.disabled = True
        Animation.cancel_all(self.bottom_mixer)
        Animation(height=0, opacity=0, duration=.20, t='in_cubic').start(self.bottom_mixer)

    def set_mixer_width(self, mode, *_):
        if mode not in ('compact', 'medium', 'normal'):
            return
        self.mixer_width_mode = mode
        self._rebuild_mixer()

    def _rebuild_mixer(self):
        panel = self.bottom_mixer
        panel.clear_widgets()
        dock_header = BoxLayout(orientation='horizontal', size_hint_y=None,
                                height=dp(27), spacing=dp(3))
        dock_header.add_widget(label(self.bottom_tab.upper(), 8, MUTED))
        dock_header.add_widget(Widget())
        close_btn = make_button('CLOSE', self.close_bottom_mixer, bg=(.48, .12, .15, 1),
                                height=dp(25), font=15)
        close_btn.size_hint_x = None
        close_btn.width = dp(34)
        dock_header.add_widget(close_btn)
        panel.add_widget(dock_header)
        self.bottom_content = BoxLayout(orientation='vertical', spacing=dp(3),
                                        size_hint=(1, 1))
        panel.add_widget(self.bottom_content)
        self.bottom_content.clear_widgets()

        if self.bottom_tab == 'Rack':
            self._build_channel_rack(self.bottom_content)
            return
        if self.bottom_tab == 'Piano Roll':
            if self.selected_clip and not self.selected_clip.get('is_audio'):
                if self.piano_editor is None:
                    self.piano_editor = PianoRollEditor(self, size_hint=(None, None))
                self.piano_editor.notes = self.selected_clip.setdefault('notes', [])
                self._update_midi_editor_length(self.selected_clip)
            self._build_bottom_piano(self.bottom_content)
            return
        if self.bottom_tab == 'Instrument':
            self._build_bottom_instrument(self.bottom_content)
            return
        if self.bottom_tab == 'Sampler':
            self._build_sampler(self.bottom_content)
            return
        if self.bottom_tab in ('Controllers', 'Control'):
            self._build_controllers(self.bottom_content)
            self.status.text = 'CONTROL READY — KEYS / PADS'
            return
        if self.bottom_tab == 'Marker':
            self._build_marker_panel(self.bottom_content)
            return

        channels = BoxLayout(orientation='horizontal', spacing=dp(2),
                             size_hint_x=None, size_hint_y=1)
        channels.bind(minimum_width=channels.setter('width'))
        mixer_tracks = [t for t in self.tracks if t['type'] != TRACK_FOLDER]
        # Keep folder members adjacent and add vertical breathing space around each block.
        ordered_mixer_tracks = []
        emitted_mixer = set()
        for candidate in self.tracks:
            if candidate['type'] == TRACK_FOLDER:
                for member in candidate.get('folder_members', []):
                    if member in mixer_tracks and id(member) not in emitted_mixer:
                        ordered_mixer_tracks.append(member)
                        emitted_mixer.add(id(member))
            elif candidate.get('parent') is None and id(candidate) not in emitted_mixer:
                ordered_mixer_tracks.append(candidate)
                emitted_mixer.add(id(candidate))
        ordered_mixer_tracks.extend(t for t in mixer_tracks if id(t) not in emitted_mixer)
        previous_parent = object()
        for track in ordered_mixer_tracks:
            parent = track.get('parent')
            if ordered_mixer_tracks and track is not ordered_mixer_tracks[0] and parent is not previous_parent:
                gap = Widget(size_hint_x=None, width=dp(5))
                channels.add_widget(gap)
            previous_parent = parent
            channels.add_widget(MixerStrip(self, track, self.tracks.index(track) + 1,
                                           size_hint=(None, 1), width=dp(72)))

        channels.add_widget(MixerStrip(self, None, size_hint=(None, 1), width=dp(76)))

        scroll = make_scroll(do_scroll_x=True, do_scroll_y=False, bar_width=dp(3),
                             scroll_type=['bars', 'content'])
        scroll.add_widget(channels)
        self.bottom_content.add_widget(scroll)

        Animation.cancel_all(self.bottom_mixer)
        if self.bottom_mixer.height < dp(10):
            self.bottom_mixer.height = self.mixer_height
            self.bottom_mixer.opacity = 1

    def _toggle_channel_effects(self, track, button):
        track['effects_enabled'] = not track.get('effects_enabled', True)
        button.background_color = GREEN if track['effects_enabled'] else PANEL_LIGHT
        self.status.text = 'CHANNEL EFFECTS ON' if track['effects_enabled'] else 'CHANNEL EFFECTS BYPASSED'

    def _build_bottom_piano(self, container):
        # Compact horizontally scrollable toolbar; no controls are allowed to overlap.
        tool_scroll = make_scroll(do_scroll_x=True, do_scroll_y=False,
                                  size_hint_y=None, height=dp(38), bar_width=dp(2),
                                  scroll_type=['bars', 'content'])
        tools = BoxLayout(size_hint_x=None, size_hint_y=1, spacing=dp(3),
                          padding=(dp(2), dp(2)))
        tools.bind(minimum_width=tools.setter('width'))
        self.piano_tool_buttons = {}
        for tool, caption in (('DRAW','DRAW'), ('SELECT','SELECT'),
                              ('MOVE_H','MOVE X'), ('MOVE_V','MOVE Y'),
                              ('LENGTH','LENGTH'), ('VELOCITY','VELOCITY'),
                              ('ERASE','ERASE')):
            btn = make_button(caption, lambda _b, t=tool: self._set_piano_tool(t),
                              bg=GREEN if self.piano_tool == tool else PANEL_LIGHT,
                              height=dp(30), font=7)
            btn.size_hint_x = None
            btn.width = dp(68 if caption in ('SELECT','MOVE X','MOVE Y','VELOCITY') else 58)
            self.piano_tool_buttons[tool] = btn
            tools.add_widget(btn)
        self.piano_snap_button = make_button(
            'SNAP ON' if self.snap_enabled else 'SNAP OFF',
            lambda *_: self._toolbar_action('SNAP'),
            bg=GREEN if self.snap_enabled else PANEL_LIGHT, height=dp(30), font=7)
        self.piano_snap_button.size_hint_x = None
        self.piano_snap_button.width = dp(72)
        tools.add_widget(self.piano_snap_button)
        self.piano_view_lock_button = make_button(
            'VIEW LOCK' if self.piano_view_locked else 'VIEW FREE',
            self.toggle_piano_view_lock,
            bg=GREEN if self.piano_view_locked else PANEL_LIGHT,
            height=dp(30), font=7)
        self.piano_view_lock_button.size_hint_x = None
        self.piano_view_lock_button.width = dp(78)
        tools.add_widget(self.piano_view_lock_button)
        rhythm_btn = make_button('{}/{} GRID'.format(self.time_sig_num,self.time_sig_den),
                                 self.open_rhythm_settings, height=dp(30), font=7,
                                 bg=PANEL_LIGHT)
        rhythm_btn.size_hint_x = None; rhythm_btn.width = dp(78)
        tools.add_widget(rhythm_btn)
        clear_btn = make_button('CLEAR', self._clear_bottom_piano,
                                height=dp(30), font=7, bg=PANEL_LIGHT)
        clear_btn.size_hint_x = None
        clear_btn.width = dp(62)
        tools.add_widget(clear_btn)
        full_btn = make_button('FULL', self.open_piano_fullscreen,
                               height=dp(30), font=7, bg=PANEL_LIGHT)
        full_btn.size_hint_x = None; full_btn.width = dp(54)
        tools.add_widget(full_btn)
        tool_scroll.add_widget(tools)
        container.add_widget(tool_scroll)

        self.piano_workspace = BoxLayout(orientation='vertical', spacing=dp(2))
        container.add_widget(self.piano_workspace)
        self._render_piano_workspace()

    def _render_piano_workspace(self):
        workspace = getattr(self, 'piano_workspace', None)
        if workspace is None:
            return
        workspace.clear_widgets()
        if self.piano_editor is None:
            self.piano_editor = PianoRollEditor(self, size_hint=(None, None))
        elif self.piano_editor.parent:
            self.piano_editor.parent.remove_widget(self.piano_editor)
        self.piano_editor.external_ruler = True
        self.piano_editor.show_keys = False
        self.piano_editor.tool = self.piano_tool
        self.piano_editor.size = (dp(1000)*self.piano_zoom_x,
                                  dp(700)*self.piano_zoom_y)

        # The key rail has its own viewport at the left edge. Its vertical scroll
        # is synchronized with the note grid, so it stays visible while pitches move.
        fixed_ruler_row = BoxLayout(orientation='horizontal', size_hint_y=None,
                                    height=dp(30), spacing=dp(1))
        loop_fixed = make_button(
            'LOOP', self.toggle_loop,
            bg=GREEN if self.loop_enabled else PANEL_LIGHT,
            height=dp(28), font=7)
        loop_fixed.size_hint_x = None
        loop_fixed.width = dp(42)
        fixed_ruler_row.add_widget(loop_fixed)

        piano_row = BoxLayout(orientation='horizontal', spacing=dp(1))
        key_scroll = make_scroll(do_scroll_x=False, do_scroll_y=not self.piano_view_locked,
                                 size_hint_x=None, width=dp(42), bar_width=dp(2),
                                 scroll_type=['bars', 'content'])
        self.piano_key_rail = PianoKeyRail(self, rows_count=self.piano_editor.rows_count,
                                           size_hint=(None, None),
                                           size=(dp(42), self.piano_editor.height))
        key_scroll.add_widget(self.piano_key_rail)
        grid_scroll = PinchZoomScrollView(self, 'piano', do_scroll_x=not self.piano_view_locked,
                                  do_scroll_y=not self.piano_view_locked, bar_width=dp(3),
                                  scroll_type=['bars', 'content'])
        grid_scroll.add_widget(self.piano_editor)
        key_scroll.bind(scroll_y=lambda _w, value: setattr(grid_scroll, 'scroll_y', value))
        grid_scroll.bind(scroll_y=lambda _w, value: setattr(key_scroll, 'scroll_y', value))
        self.piano_key_scroll = key_scroll
        self.piano_grid_scroll = grid_scroll
        self.piano_dock_ruler = PianoDockRuler(
            self, self.piano_editor, grid_scroll, size_hint=(1, None), height=dp(30))
        fixed_ruler_row.add_widget(self.piano_dock_ruler)
        piano_row.add_widget(key_scroll)
        piano_row.add_widget(grid_scroll)
        workspace.add_widget(fixed_ruler_row)
        workspace.add_widget(piano_row)
        self.piano_editor.redraw()
        self.piano_key_rail.redraw()
        if getattr(self, 'piano_dock_ruler', None):
            self.piano_dock_ruler.redraw()
        if hasattr(self, 'piano_view_lock_button') and self.piano_view_lock_button:
            self.piano_view_lock_button.text = 'VIEW LOCK' if self.piano_view_locked else 'VIEW FREE'
            self.piano_view_lock_button.background_color = GREEN if self.piano_view_locked else PANEL_LIGHT

    def toggle_piano_view_mode(self, *_):
        """Legacy callback: Rack now lives outside Piano Roll."""
        self.show_bottom_tab('Rack')

    def toggle_drum_mute(self, lane):
        lane['muted'] = not lane.get('muted', False)
        self._render_drum_rack_if_visible()

    def toggle_drum_step(self, lane, index):
        if index >= len(lane['steps']):
            # Expand in blocks of four bars (64 sixteenth steps).
            new_length = ((index // 64) + 1) * 64
            lane['steps'].extend([False] * (new_length - len(lane['steps'])))
            self.status.text = 'RACK EXPANDED TO {} BARS'.format(new_length // 16)
        lane['steps'][index] = not lane['steps'][index]
        self._render_drum_rack_if_visible()

    def _render_drum_rack_if_visible(self):
        if self.bottom_tab == 'Rack' and self.mixer_open and not self.fullscreen_layer:
            self._rebuild_mixer()

    def clear_drum_steps(self, *_):
        for lane in self.drum_lanes:
            lane['steps'] = [False] * max(64, len(lane.get('steps', [])))
        self._render_drum_rack_if_visible()
        self.status.text = 'DRUM STEPS CLEARED'

    def choose_drum_sample(self, lane):
        start_path = '/storage/emulated/0'
        if not os.path.isdir(start_path):
            start_path = os.path.expanduser('~')
        chooser = FileChooserIconView(path=start_path,
                                      filters=['*.wav', '*.mp3', '*.ogg', '*.flac', '*.aiff'])
        box = BoxLayout(orientation='vertical', spacing=dp(4), padding=dp(5))
        popup = Popup(title='SELECT SAMPLE - ' + lane['name'],
                      content=box, size_hint=(.96, .92))
        box.add_widget(chooser)
        controls = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        def load_sample(*_):
            if chooser.selection:
                lane['sample'] = chooser.selection[0]
                popup.dismiss()
                self._render_drum_rack_if_visible()
                self.status.text = lane['name'] + ' SAMPLE: ' + os.path.basename(lane['sample'])
        controls.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(),
                                        height=dp(34), font=8))
        controls.add_widget(make_button('LOAD', load_sample, height=dp(34), font=8))
        box.add_widget(controls)
        popup.open()

    def toggle_piano_view_lock(self, *_):
        self.piano_view_locked = not self.piano_view_locked
        for scroll_name in ('fullscreen_scroll',):
            scroll = getattr(self, scroll_name, None)
            if scroll is not None:
                scroll.do_scroll_x = not self.piano_view_locked
                scroll.do_scroll_y = not self.piano_view_locked
        # The dock view is recreated on the next render; rebuild it now if visible.
        if self.bottom_tab == 'Piano Roll' and self.mixer_open and not self.fullscreen_layer:
            self._rebuild_mixer()
        if self.fullscreen_layer:
            self._build_fullscreen_piano_controls()
        self.status.text = 'PIANO ROLL VIEW LOCKED' if self.piano_view_locked else 'PIANO ROLL VIEW UNLOCKED'

    def _build_fullscreen_piano_controls(self):
        if not self.fullscreen_layer or self.fullscreen_controls is None: return
        bar=self.fullscreen_controls; bar.clear_widgets()
        self.piano_tool_buttons={}
        tool_specs=(('DRAW','DRAW',62),('SELECT','SELECT',66),('MOVE_H','MOVE X',68),
                    ('MOVE_V','MOVE Y',68),('LENGTH','LENGTH',68),
                    ('VELOCITY','VELOCITY',72),('ERASE','ERASE',64))
        for tool,caption,width in tool_specs:
            btn=make_button(caption,lambda _b,t=tool:self._set_piano_tool(t),
                bg=GREEN if self.piano_tool==tool else PANEL_LIGHT,height=dp(32),font=8)
            btn.size_hint_x=None; btn.width=dp(width)
            self.piano_tool_buttons[tool]=btn; bar.add_widget(btn)
        self.piano_snap_button=make_button('SNAP ON' if self.snap_enabled else 'SNAP OFF',
            lambda *_:self._toolbar_action('SNAP'),bg=GREEN if self.snap_enabled else PANEL_LIGHT,
            height=dp(32),font=8)
        self.piano_snap_button.size_hint_x=None; self.piano_snap_button.width=dp(76)
        bar.add_widget(self.piano_snap_button)
        self.piano_view_lock_button = make_button(
            'VIEW LOCK' if self.piano_view_locked else 'VIEW FREE',
            self.toggle_piano_view_lock,
            bg=GREEN if self.piano_view_locked else PANEL_LIGHT,
            height=dp(32), font=8)
        self.piano_view_lock_button.size_hint_x=None
        self.piano_view_lock_button.width=dp(82)
        bar.add_widget(self.piano_view_lock_button)
        rhythm=make_button('{}/{} GRID'.format(self.time_sig_num,self.time_sig_den),
                           self.open_rhythm_settings,bg=PANEL_LIGHT,height=dp(32),font=8)
        rhythm.size_hint_x=None; rhythm.width=dp(82); bar.add_widget(rhythm)
        clear=make_button('CLEAR',self._clear_bottom_piano,
                          bg=PANEL_LIGHT,height=dp(32),font=8)
        clear.size_hint_x=None; clear.width=dp(68); bar.add_widget(clear)

    def open_piano_fullscreen(self, *_):
        if self.fullscreen_layer:
            return
        if self.piano_editor is None:
            self.piano_editor=PianoRollEditor(self,size_hint=(None,None))
        if self.piano_editor.parent:
            self.piano_editor.parent.remove_widget(self.piano_editor)
        layer=FloatLayout(size_hint=(1,1))
        with layer.canvas.before:
            Color(*BG); layer._bg=Rectangle(pos=layer.pos,size=layer.size)
        layer.bind(pos=lambda w,p:setattr(w._bg,'pos',p),size=lambda w,z:setattr(w._bg,'size',z))
        root=BoxLayout(orientation='vertical',padding=dp(4),spacing=dp(3))
        title=BoxLayout(size_hint_y=None,height=dp(34),spacing=dp(3))
        title.add_widget(label('KAWEX  /  PIANO ROLL',10,TEXT))
        title.add_widget(make_button('EXIT',self.close_piano_fullscreen,height=dp(30),font=8))
        root.add_widget(title)
        controls_scroll=make_scroll(do_scroll_x=True,do_scroll_y=False,
            size_hint_y=None,height=dp(42),bar_width=dp(3),scroll_type=['bars','content'])
        controls=BoxLayout(size_hint_x=None,size_hint_y=1,spacing=dp(2))
        controls.bind(minimum_width=controls.setter('width'))
        self.fullscreen_controls=controls
        controls_scroll.add_widget(controls)
        root.add_widget(controls_scroll)
        self.fullscreen_workspace=BoxLayout(orientation='vertical',spacing=dp(2))
        root.add_widget(self.fullscreen_workspace)
        layer.add_widget(root)
        self.fullscreen_layer=layer
        self.fullscreen_scroll=None
        self.fullscreen_ruler=None
        self._render_fullscreen_piano_workspace()
        self._build_fullscreen_piano_controls()
        Window.add_widget(layer)
        self.status.text='PIANO ROLL FULL SCREEN'

    def _render_fullscreen_piano_workspace(self):
        workspace=getattr(self,'fullscreen_workspace',None)
        if workspace is None:
            return
        workspace.clear_widgets()
        self.fullscreen_scroll=None
        self.fullscreen_ruler=None
        scroll=PinchZoomScrollView(self, 'piano', do_scroll_x=not self.piano_view_locked,
                           do_scroll_y=not self.piano_view_locked,bar_width=dp(4),
                           scroll_type=['bars','content'])
        if self.piano_editor is None:
            self.piano_editor=PianoRollEditor(self,size_hint=(None,None))
        elif self.piano_editor.parent:
            self.piano_editor.parent.remove_widget(self.piano_editor)
        self.piano_editor.tool=self.piano_tool
        self.piano_editor.external_ruler=True
        self.piano_editor.show_keys=True
        self.piano_editor.size=(max(dp(1000),Window.width*1.8)*self.piano_zoom_x,
                                 max(dp(900),Window.height*1.35)*self.piano_zoom_y)
        self.fullscreen_ruler=PianoFullscreenRuler(self,self.piano_editor,scroll,
            size_hint_y=None,height=dp(30))
        workspace.add_widget(self.fullscreen_ruler)
        scroll.add_widget(self.piano_editor)
        workspace.add_widget(scroll)
        self.fullscreen_scroll=scroll
        if hasattr(self, 'piano_view_lock_button') and self.piano_view_lock_button:
            self.piano_view_lock_button.text = 'VIEW LOCK' if self.piano_view_locked else 'VIEW FREE'
            self.piano_view_lock_button.background_color = GREEN if self.piano_view_locked else PANEL_LIGHT

    def close_piano_fullscreen(self, *_):
        if not self.fullscreen_layer:
            return
        layer=self.fullscreen_layer
        if self.piano_editor and self.piano_editor.parent:
            self.piano_editor.parent.remove_widget(self.piano_editor)
        if self.piano_editor:
            self.piano_editor.external_ruler=False
            self.piano_editor.show_keys=False
            self.piano_editor.redraw()
        Window.remove_widget(layer)
        self.fullscreen_layer=None
        self.fullscreen_scroll=None
        self.fullscreen_controls=None
        self.fullscreen_workspace=None
        self.fullscreen_ruler=None
        if self.bottom_tab=='Piano Roll' and self.mixer_open:
            self._rebuild_mixer()
        self.status.text='PIANO ROLL'

    def set_piano_zoom(self, axis, factor, update_status=True):
        if axis == 'x':
            self.piano_zoom_x = max(.55, min(3.5, self.piano_zoom_x * factor))
        else:
            self.piano_zoom_y = max(.65, min(3.0, self.piano_zoom_y * factor))
        if self.piano_editor:
            base_w = max(dp(1000), Window.width*1.8) if self.fullscreen_layer else dp(1000)
            base_h = max(dp(900), Window.height*1.35) if self.fullscreen_layer else dp(700)
            self.piano_editor.size = (base_w*self.piano_zoom_x,base_h*self.piano_zoom_y)
            if not self.fullscreen_layer and getattr(self, 'piano_key_rail', None) is not None:
                self.piano_key_rail.height = self.piano_editor.height
                self.piano_key_rail.redraw()
            self.piano_editor.redraw()
        if self.fullscreen_ruler:
            self.fullscreen_ruler.redraw()
        if update_status:
            self.status.text = 'PIANO ROLL {} ZOOM'.format('HORIZONTAL' if axis == 'x' else 'VERTICAL')

    def _set_piano_tool(self, tool):
        self.piano_tool = tool
        if self.piano_editor:
            self.piano_editor.tool = tool
            self.piano_editor.redraw()
        self.status.text = 'PIANO ROLL TOOL: ' + tool
        for name, button in self.piano_tool_buttons.items():
            button.background_color = GREEN if name == tool else PANEL_LIGHT
        if self.fullscreen_ruler:
            self.fullscreen_ruler.redraw()

    def _clear_bottom_piano(self, *_):
        if self.piano_editor:
            self.piano_editor.notes = []
            self.piano_editor.redraw()
            self._sync_piano_notes_to_clip()
            self.status.text = 'PIANO ROLL CLEARED'

    def _build_bottom_instrument(self, container):
        container.add_widget(label('INSTRUMENT  -  SELECTED CHANNEL', 10, TEXT,
                                   size_hint_y=None, height=dp(22)))
        if not self.selected_track:
            container.add_widget(label('Select an instrument channel in the playlist.',
                                       9, MUTED))
            return
        container.add_widget(label(self.selected_track['name'], 11, TEXT,
                                   size_hint_y=None, height=dp(22)))
        row = BoxLayout(spacing=dp(5))
        for name, initial in [('ATTACK', .15), ('DECAY', .35),
                              ('SUSTAIN', .7), ('RELEASE', .2)]:
            col = BoxLayout(orientation='vertical', spacing=dp(2))
            val = label('{:.0f}%'.format(initial * 100), 8, MUTED,
                        size_hint_y=None, height=dp(16))
            col.add_widget(label(name, 8, TEXT, size_hint_y=None, height=dp(18)))
            slider = Slider(min=0, max=1, value=initial)
            slider.bind(value=lambda _s, v, lbl=val:
                        setattr(lbl, 'text', '{:.0f}%'.format(v * 100)))
            col.add_widget(slider)
            col.add_widget(val)
            row.add_widget(col)
        container.add_widget(row)

    def _set_controller_mode(self, mode, *_):
        if mode not in ('Keyboard', 'Pad'):
            return
        self.controller_mode = mode
        if self.mixer_open and self.bottom_tab in ('Controllers', 'Control'):
            self._rebuild_mixer()

    def _build_channel_rack(self, container):
        self.rack_widget = ChannelRack(self)
        container.add_widget(self.rack_widget)

    def _build_controllers(self, container):
        if not hasattr(self, 'controller_mode'):
            self.controller_mode = 'Keyboard'
        if not hasattr(self, 'controller_octave'):
            self.controller_octave = 4
        container.add_widget(PerformanceSurface(self))

    @property
    def sound_bank(self):
        if not hasattr(self, '_sound_bank'):
            self._sound_bank = SoundBank(self.user_data_dir)
        return self._sound_bank

    def set_rack_length(self, steps):
        self.rack_len = steps
        self.rack_page = min(self.rack_page, steps // 16 - 1)
        self._render_drum_rack_if_visible()

    def set_rack_page(self, page):
        self.rack_page = page
        self._render_drum_rack_if_visible()

    def audition_lane(self, lane):
        path = lane.get('sample') or self.sound_bank.drum(lane['name'])
        self.sound_bank.play(path, lane.get('volume', .8) * self._gain())

    def pad_name(self, n):
        lanes = self.drum_lanes
        return lanes[n]['name'] if n < len(lanes) else DRUM_KINDS[n % 8]

    def play_controller(self, ident, velocity):
        if self.controller_mode == 'Pad':
            if ident < len(self.drum_lanes) and self.drum_lanes[ident].get('sample'):
                path = self.drum_lanes[ident]['sample']
            else:
                path = self.sound_bank.drum(self.pad_name(ident))
        else:
            path = self.sound_bank.note(max(0, min(127, ident)))
        self.sound_bank.play(path, velocity)

    def _play_rack_step(self):
        """Fires the rack lanes each time the playhead enters a new 16th."""
        step = int(self.playhead * BARS * self.beats_per_bar * 4) % self.rack_len
        if step == self._last_rack_step:
            return
        self._last_rack_step = step
        for lane in self.drum_lanes:
            if lane['steps'][step] and not lane.get('muted'):
                self.audition_lane(lane)
        rack = getattr(self, 'rack_widget', None)
        if rack is not None and rack.parent:
            rack.show_step(step)

    def _change_controller_octave(self, amount):
        self.controller_octave = max(0, min(8, self.controller_octave + amount))
        if self.mixer_open and self.bottom_tab in ('Controllers', 'Control'):
            self._rebuild_mixer()

    def _controller_key_trigger(self, note):
        midi_note = max(0, min(127, 12 * (self.controller_octave + 1) + int(note)))
        self.status.text = 'MIDI NOTE {}  |  VELOCITY {}'.format(
            midi_note, int(getattr(self, 'controller_velocity', 100)))
        self._sampler_trigger('MIDI NOTE', midi_note)

    def _sampler_target_track(self):
        track = self.selected_track
        if track and track.get('type') in (TRACK_SAMPLER, TRACK_SAMPLER2):
            return track
        return None

    def _load_sampler_file(self, *_):
        start_path = '/storage/emulated/0'
        if not os.path.isdir(start_path):
            start_path = os.path.expanduser('~')
        chooser = FileChooserIconView(path=start_path,
                                      filters=['*.wav', '*.mp3', '*.ogg', '*.flac', '*.aiff'])
        box = BoxLayout(orientation='vertical', spacing=dp(4), padding=dp(5))
        popup = Popup(title='LOAD AUDIO SAMPLE', content=box, size_hint=(.96, .92))
        box.add_widget(chooser)
        controls = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        def load(*_args):
            if not chooser.selection:
                return
            path = chooser.selection[0]
            try:
                sound = SoundLoader.load(path)
                if sound is None:
                    self.status.text = 'UNSUPPORTED AUDIO FILE'
                    return
                if self.sampler_sound:
                    self.sampler_sound.stop()
                self.sampler_sound = sound
                self.sampler_path = path
                self.sampler_peaks = self._read_wav_peaks(path)
                target = self._sampler_target_track()
                if target is not None:
                    target['sample'] = path
                popup.dismiss()
                self._rebuild_mixer()
                self.status.text = 'SAMPLER LOADED: ' + os.path.basename(path)
            except Exception as exc:
                self.status.text = 'SAMPLE LOAD ERROR: ' + str(exc)[:70]
        controls.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(), height=dp(34), font=8))
        controls.add_widget(make_button('LOAD', load, height=dp(34), font=8))
        box.add_widget(controls)
        popup.open()

    @staticmethod
    def _read_wav_peaks(path):
        try:
            with wave.open(path, 'rb') as wf:
                channels, width, frames = wf.getnchannels(), wf.getsampwidth(), wf.getnframes()
                raw = wf.readframes(frames)
            if width not in (1, 2, 3, 4):
                return []
            frame_size = width * channels
            peaks = []
            bucket = max(1, int(len(raw) / max(1, frame_size * 500)))
            for offset in range(0, len(raw) - frame_size + 1, frame_size * bucket):
                chunk = raw[offset:offset+frame_size]
                if width == 1:
                    vals = [abs(b-128)/128 for b in chunk]
                elif width == 2:
                    vals = [abs(v)/32768 for v in struct.unpack('<' + 'h'*channels, chunk)]
                elif width == 4:
                    vals = [abs(v)/2147483648 for v in struct.unpack('<' + 'i'*channels, chunk)]
                else:
                    vals = [abs(int.from_bytes(chunk[i:i+3], 'little', signed=True))/8388608
                            for i in range(0, len(chunk), 3)]
                peaks.append(max(vals) if vals else 0)
            return peaks[:1200]
        except Exception:
            return []

    def _sampler_play(self, *_):
        if not self.sampler_sound:
            self.status.text = 'LOAD A SAMPLE FIRST'
            return
        try:
            self.sampler_sound.stop()
            self.sampler_sound.play()
            self.status.text = 'SAMPLER PLAYING'
        except Exception as exc:
            self.status.text = 'PLAYBACK ERROR: ' + str(exc)[:60]

    def _sampler_stop(self, *_):
        if self.sampler_sound:
            self.sampler_sound.stop()
        self.status.text = 'SAMPLER STOPPED'

    def _sampler_set(self, key, value, value_label=None, suffix=''):
        self.sampler_settings[key] = value
        if value_label is not None:
            value_label.text = '{}{}'.format(int(value) if isinstance(value, (int, float)) and key in ('cutoff', 'slices') else round(value, 2) if isinstance(value, float) else value, suffix)

    def _sampler_toggle(self, key, button):
        self.sampler_settings[key] = not self.sampler_settings[key]
        button.background_color = GREEN if self.sampler_settings[key] else PANEL_LIGHT
        button.text = key.upper() + (' ON' if self.sampler_settings[key] else ' OFF')

    def _sampler_trigger(self, source, index):
        """Touch feedback for the compact controller surface."""
        if not self.sampler_sound:
            self.status.text = 'LOAD A SAMPLE FIRST'
            return
        try:
            self.sampler_sound.stop()
            self.sampler_sound.play()
            self.status.text = '{} {} TRIGGERED'.format(source, index if source == 'MIDI NOTE' else index + 1)
        except Exception as exc:
            self.status.text = 'TRIGGER ERROR: ' + str(exc)[:50]

    def _sampler_controller_mode(self, mode):
        self.sampler_controller_mode = mode
        if self.bottom_tab == 'Sampler' and self.mixer_open and not self.fullscreen_layer:
            self._rebuild_mixer()

    def _build_sampler(self, container):
        """Phone-first sampler layout: fixed-height, no vertical scrolling."""
        track = self._sampler_target_track()
        if track is None:
            container.add_widget(label('SELECT A SAMPLER CHANNEL', 10, MUTED))
            return
        saved_path = track.get('sample', '')
        if saved_path and saved_path != self.sampler_path and os.path.isfile(saved_path):
            try:
                loaded = SoundLoader.load(saved_path)
                if loaded is not None:
                    if self.sampler_sound:
                        self.sampler_sound.stop()
                    self.sampler_sound = loaded
                    self.sampler_path = saved_path
                    self.sampler_peaks = self._read_wav_peaks(saved_path)
            except Exception:
                pass

        container.spacing = dp(2)
        container.padding = (dp(2), dp(2))
        # Compact instrument title / file transport row.
        title_row = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(3))
        title_row.add_widget(label(track['name'] + '  /  SAMPLER', 9, TEXT))
        title_row.add_widget(make_button('LOAD', self._load_sampler_file, height=dp(23), font=7))
        title_row.add_widget(make_button('PLAY', self._sampler_play, bg=GREEN, height=dp(23), font=7))
        title_row.add_widget(make_button('STOP', self._sampler_stop, height=dp(23), font=7))
        container.add_widget(title_row)
        name = os.path.basename(self.sampler_path) if self.sampler_path else 'NO SAMPLE LOADED'
        container.add_widget(label(name, 7, MUTED, size_hint_y=None, height=dp(14)))
        wave_box = SamplerWaveform(peaks=self.sampler_peaks, size_hint_y=None, height=dp(36))
        frame(wave_box)
        container.add_widget(wave_box)

        # Two-column compact parameter area; no ScrollView is used.
        params = GridLayout(cols=2, spacing=dp(3), size_hint_y=None, height=dp(58),
                            row_default_height=dp(27), row_force_default=True)
        for key, caption, lo, hi, suffix in (
            ('start', 'START', 0, 1, ''), ('end', 'END', 0, 1, ''),
            ('pitch', 'PITCH', -24, 24, ' st'), ('speed', 'SPEED', .25, 2, 'x')):
            line = BoxLayout(spacing=dp(2))
            line.add_widget(label(caption, 7, TEXT, size_hint_x=None, width=dp(38)))
            value = label('{:.2f}{}'.format(self.sampler_settings[key], suffix), 6, MUTED,
                          size_hint_x=None, width=dp(39))
            slider = Slider(min=lo, max=hi, value=self.sampler_settings[key])
            slider.bind(value=lambda _s, v, k=key, lbl=value, su=suffix:
                        self._sampler_set(k, float(v), lbl, su))
            line.add_widget(slider)
            line.add_widget(value)
            params.add_widget(line)
        container.add_widget(params)

        # Playback switches and envelope share one compact strip.
        env_row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(3))
        switch_col = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(92), spacing=dp(3))
        for key in ('loop', 'reverse'):
            b = make_button(key.upper() + (' ON' if self.sampler_settings[key] else ' OFF'),
                            height=dp(26), font=7,
                            bg=GREEN if self.sampler_settings[key] else PANEL_LIGHT)
            b.bind(on_release=lambda btn, k=key: self._sampler_toggle(k, btn))
            switch_col.add_widget(b)
        env_row.add_widget(switch_col)
        for key, short in (('attack','A'), ('decay','D'), ('sustain','S'), ('release','R')):
            col = BoxLayout(orientation='vertical', spacing=0)
            col.add_widget(label(short, 7, MUTED, size_hint_y=None, height=dp(12)))
            val = label('{:.2f}'.format(self.sampler_settings[key]), 6, TEXT,
                        size_hint_y=None, height=dp(11))
            sl = Slider(min=0, max=2 if key != 'sustain' else 1,
                        value=self.sampler_settings[key], orientation='vertical')
            sl.bind(value=lambda _s, v, k=key, lbl=val: self._sampler_set(k, float(v), lbl))
            col.add_widget(sl)
            col.add_widget(val)
            env_row.add_widget(col)
        container.add_widget(env_row)

        # Filter and slicing controls in a single compact row.
        fx_row = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(3))
        for key, caption, lo, hi in (('cutoff','CUT',100,20000), ('resonance','RES',0,1)):
            fx_row.add_widget(label(caption, 7, TEXT, size_hint_x=None, width=dp(25)))
            value = label(str(int(self.sampler_settings[key])), 6, MUTED,
                          size_hint_x=None, width=dp(34))
            slider = Slider(min=lo, max=hi, value=self.sampler_settings[key])
            slider.bind(value=lambda _s, v, k=key, lbl=value: self._sampler_set(k, float(v), lbl))
            fx_row.add_widget(slider)
            fx_row.add_widget(value)
        fx_row.add_widget(label('SL', 7, TEXT, size_hint_x=None, width=dp(14)))
        slice_val = label(str(self.sampler_settings['slices']), 7, MUTED,
                          size_hint_x=None, width=dp(20))
        slice_slider = Slider(min=1, max=32, step=1, value=self.sampler_settings['slices'])
        slice_slider.bind(value=lambda _s, v: self._sampler_set('slices', int(v), slice_val))
        fx_row.add_widget(slice_slider)
        fx_row.add_widget(slice_val)
        fx_row.add_widget(make_button('APPLY', self._sampler_apply_slices, height=dp(28), font=6))
        container.add_widget(fx_row)


    def _sampler_apply_slices(self, *_):
        if not self.sampler_path:
            self.status.text = 'LOAD A SAMPLE BEFORE SLICING'
            return
        count = int(self.sampler_settings['slices'])
        self.status.text = '{} SAMPLE SLICES DEFINED (VISUAL / MIDI TRIGGER UI)'.format(count)
        if hasattr(self, 'sampler_slice_status'):
            self.sampler_slice_status.text = '{} SLICES - TRIGGER MAPPING PENDING'.format(count)

    # ------------------------------------------------------------------
    # ---------------- Mixer helpers ----------------
    @staticmethod
    def _format_db(value):
        return '-INF dB' if value <= -35.9 else '{:.1f} dB'.format(value)

    def _set_track_volume(self, track, value, db_label):
        track['volume_db'] = float(value)
        db_label.text = self._format_db(value)
        if track.get('_syncing_aux'):
            return
        if track.get('type') == TRACK_AUX:
            delta = float(value)
            for member in track.get('aux_members', []):
                if member is None:
                    continue
                base = float(member.get('aux_base_volume_db',
                                        member.get('volume_db', 0.0)))
                effective = max(-36.0, min(6.0, base + delta))
                member['volume_db'] = effective
                member['_syncing_aux'] = True
                try:
                    if member.get('mixer_value_label'):
                        member['mixer_value_label'].text = self._format_db(effective)
                    if member.get('mixer_fader'):
                        member['mixer_fader'].value = effective
                finally:
                    member['_syncing_aux'] = False
        elif track.get('aux_parent'):
            # A manual member-fader move changes its own base level while
            # preserving the AUX offset in the displayed/effective level.
            aux = track['aux_parent']
            track['aux_base_volume_db'] = max(
                -36.0, min(6.0, float(value) - float(aux.get('volume_db', 0.0))))

    def _set_master_volume(self, value, db_label):
        self.master_volume_db = float(value)
        db_label.text = self._format_db(value)

    def _toggle_track_flag(self, track, flag, button):
        track[flag] = not track[flag]
        if flag == 'muted':
            button.background_color = RED if track[flag] else PANEL_LIGHT
            self.status.text = (track['name'].upper() + ' MUTED' if track[flag]
                                else track['name'].upper() + ' UNMUTED')
        else:
            button.background_color = GREEN if track[flag] else PANEL_LIGHT
            self.status.text = (track['name'].upper() + ' SOLO ON' if track[flag]
                                else track['name'].upper() + ' SOLO OFF')

    def _toggle_mixer_master_mute(self, button):
        self.master_muted = not self.master_muted
        button.text = 'MUTED' if self.master_muted else 'M'
        button.background_color = RED if self.master_muted else PANEL_LIGHT
        self.status.text = 'MASTER MUTED' if self.master_muted else 'MASTER UNMUTED'

    # ------------------------------------------------------------------
    # ---------------- Extras ----------------
    def add_marker(self, *_):
        self._marker_serial += 1
        start = max(0.0, min(1.0 - 1.0 / float(BARS), self.playhead))
        end = min(1.0, start + 1.0 / float(BARS))
        marker = {
            'id': self._marker_serial,
            'name': 'Marker {}'.format(self._marker_serial),
            'start': start, 'end': end,
            'color': CHANNEL_PALETTE[(self._marker_serial - 1) % len(CHANNEL_PALETTE)],
        }
        self.markers.append(marker)
        self.selected_marker = marker
        self.ruler.redraw()
        if self.mixer_open and self.bottom_tab == 'Marker' and self.bottom_mixer.height > dp(10):
            self._rebuild_mixer()
        else:
            self.show_bottom_tab('Marker')
        self.status.text = '{} ADDED'.format(marker['name'].upper())

    def _marker_length_bars(self, marker):
        return max(0.0, (marker['end'] - marker['start']) * BARS)

    def _build_marker_panel(self, container):
        marker = self.selected_marker
        top = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(4))
        top.add_widget(label('MARKERS', 9, TEXT))
        top.add_widget(make_button('+ ADD', self.add_marker, height=dp(27), font=8, bg=GREEN))
        container.add_widget(top)
        if not self.markers:
            container.add_widget(label('Press + ADD MARKER to create a range on the ruler.', 8, MUTED))
            return

        chooser_scroll = make_scroll(do_scroll_x=True, do_scroll_y=False,
                                     size_hint_y=None, height=dp(34), bar_width=dp(2))
        chooser = BoxLayout(size_hint_x=None, spacing=dp(3))
        chooser.bind(minimum_width=chooser.setter('width'))
        for item in self.markers:
            btn = make_button(item['name'], lambda _b, m=item: self.select_marker(m),
                              bg=item['color'] if item is marker else PANEL_LIGHT,
                              height=dp(30), font=7)
            set_icon(btn, 'flag')
            btn.size_hint_x = None; btn.width = dp(88)
            chooser.add_widget(btn)
        chooser_scroll.add_widget(chooser)
        container.add_widget(chooser_scroll)
        if marker is None:
            return

        name_row = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(4))
        name_row.add_widget(label('NAME', 7, MUTED, size_hint_x=None, width=dp(38)))
        name_input = TextInput(text=marker['name'], multiline=False, font_size=dp(10),
                               foreground_color=TEXT, background_normal='',
                               background_active='', background_color=PANEL_LIGHT,
                               size_hint_y=1)
        name_input.bind(text=lambda _w, value, m=marker: self._rename_marker(m, value))
        name_input.focus = False
        name_row.add_widget(name_input)
        container.add_widget(name_row)

        info = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(5))
        start_bar = marker['start'] * BARS + 1.0
        end_bar = marker['end'] * BARS + 1.0
        info.add_widget(label('START {:.2f}'.format(start_bar), 8, TEXT))
        info.add_widget(label('END {:.2f}'.format(end_bar), 8, TEXT))
        info.add_widget(label('{:.2f} BARS'.format(self._marker_length_bars(marker)), 8, GREEN))
        container.add_widget(info)
        container.add_widget(label('MARKER COLOR  /  {} OPTIONS'.format(len(CHANNEL_PALETTE)), 7, MUTED,
                                   size_hint_y=None, height=dp(18)))
        palette_scroll = make_scroll(do_scroll_x=True, do_scroll_y=False,
                                     size_hint_y=None, height=dp(34), bar_width=dp(2))
        palette_row = BoxLayout(size_hint_x=None, spacing=dp(3))
        palette_row.bind(minimum_width=palette_row.setter('width'))
        for color in CHANNEL_PALETTE:
            swatch = make_button(' ', lambda _b, c=color, m=marker: self.set_marker_color(m, c),
                                 bg=color, height=dp(28), font=7)
            swatch.size_hint_x = None; swatch.width = dp(28)
            palette_row.add_widget(swatch)
        palette_scroll.add_widget(palette_row)
        container.add_widget(palette_scroll)
        container.add_widget(make_button('DELETE MARKER',
            lambda *_: self.delete_marker(marker), height=dp(28), font=8, bg=RED))

    def select_marker(self, marker):
        self.selected_marker = marker
        self.ruler.redraw()
        if self.mixer_open and self.bottom_tab == 'Marker':
            self._rebuild_mixer()

    def _rename_marker(self, marker, value):
        marker['name'] = value
        self.ruler.redraw()

    def set_marker_color(self, marker, color):
        marker['color'] = tuple(color)
        self.ruler.redraw()
        if self.mixer_open and self.bottom_tab == 'Marker':
            self._rebuild_mixer()

    def delete_marker(self, marker):
        if marker in self.markers:
            self.markers.remove(marker)
        self.selected_marker = self.markers[-1] if self.markers else None
        self.ruler.redraw()
        self._rebuild_mixer()
        self.status.text = 'MARKER DELETED'

    def auto_split(self, *_):
        self.status.text = 'AUTO SPLIT  -  SELECT A CLIP FIRST'

    def browser(self, *_):
        Popup(title='BROWSER',
              content=label('Audio files and virtual instruments browser\n'
                            '(coming next)', 11),
              size_hint=(.85, .3)).open()

    # ---------------- Note playback ----------------
    def _gain(self, track=None):
        if self.master_muted:
            return 0.0
        db = self.master_volume_db
        if track:
            if track['muted'] or (any(t['solo'] for t in self.tracks) and not track['solo']):
                return 0.0
            db += track['volume_db']
        return min(1.0, .7 * 10 ** (db / 20.0))

    def _project_notes(self):
        beats = BARS * self.beats_per_bar
        for row in self.rows:
            for clip_ in row.patterns:
                first, size = clip_['start'] * beats, clip_['length'] * beats
                for n in clip_.get('notes', []):
                    if 0 <= n['start'] < size:
                        yield row.track, first + n['start'], min(n['length'], size - n['start']), n

    def _play_notes(self):
        pos = self.playhead * BARS * self.beats_per_bar
        last = self._last_pos
        if last is None:
            last = pos - .05
        elif pos < last:  # loop wrapped
            last = self.loop_start * BARS * self.beats_per_bar - 1e-6
        self._last_pos = pos
        for track, start, length, note in self._project_notes():
            volume = self._gain(track) * note.get('velocity', .8)
            if last < start <= pos and volume > 0:
                path = self.sound_bank.note(84 - note['row'])
                self.sound_bank.play(path, volume)
                sound = self.sound_bank.get(path)
                if sound:
                    Clock.schedule_once(lambda _dt, s=sound: s.stop(), length * 60.0 / self.bpm)

    # ---------------- Project save / load ----------------
    def _project_path(self, name):
        return os.path.join(self.user_data_dir, name + '.json')

    def save_project(self, name='project'):
        index = {id(t): i for i, t in enumerate(self.tracks)}
        rows = {id(r.track): r.patterns for r in self.rows}
        keys = ('type', 'name', 'kind', 'color', 'volume_db', 'muted', 'solo', 'pan', 'sample',
                'inserts', 'sends', 'input_mode', 'output_mode')
        tracks = []
        for t in self.tracks:
            item = {k: t[k] for k in keys if k in t}
            item['clips'] = rows.get(id(t), [])
            item['folder'] = [index[id(m)] for m in t.get('folder_members', []) if id(m) in index]
            item['aux'] = [index.get(id(m)) for m in t.get('aux_members', [])]
            tracks.append(item)
        data = {k: getattr(self, k) for k in ('bpm', 'time_sig_num', 'time_sig_den', 'loop_start', 'loop_end',
                'rack_len', 'drum_lanes', 'markers', 'master_volume_db', 'master_muted')}
        data['tracks'] = tracks
        try:
            path = self._project_path(name)
            with open(path + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(data, f)
            os.replace(path + '.tmp', path)
            self.status.text = 'PROJECT SAVED'
        except (OSError, TypeError, ValueError) as exc:
            self._report_ui_error('SAVE', exc)

    def load_project(self, name='project'):
        path = self._project_path(name)
        if not os.path.isfile(path):
            self.status.text = 'NO SAVED PROJECT'
            return True
        try:
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
            self.stop()
            for t in list(self.tracks):
                self._delete_track(t)
            items = data.pop('tracks')
            for key, value in data.items():
                setattr(self, key, value)
            for m in self.markers:
                m['color'] = tuple(m['color'])
            self._marker_serial = max([m['id'] for m in self.markers] or [0])
            self.selected_marker = self.selected_clip = None
            for item in items:
                self._create_track((item['type'], item['name'], item['kind'], tuple(item['color'])))
                t = self.tracks[-1]
                t.update({k: v for k, v in item.items() if k not in ('clips', 'folder', 'aux', 'color')})
                t['name_input'].text = item['name']
                self.rows[-1].patterns = item['clips']
                self.rows[-1].redraw()
            for item, t in zip(items, list(self.tracks)):
                members = [None if i is None else self.tracks[i] for i in item['aux']]
                t['aux_members'] = members
                for m in members:
                    if m:
                        m['aux_parent'] = t
                        m['aux_base_volume_db'] = m['volume_db'] - t['volume_db']
            originals = list(self.tracks)
            for item, t in zip(items, originals):
                for i in item['folder']:
                    self._toggle_folder_member(t, originals[i])
            self.undo_stack, self.redo_stack = [], []
            self.meter_btn.text = '{}/{}'.format(self.time_sig_num, self.time_sig_den)
            self.ruler.redraw()
            return True
        except Exception as exc:
            self._report_ui_error('LOAD', exc)
            return False

    def confirm_load(self, *_):
        box = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(8))
        box.add_widget(label('Open saved project? Unsaved changes will be lost.', 11))
        actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        popup = Popup(title='OPEN PROJECT', content=box, size_hint=(.7, .5))

        def accept(*_):
            popup.dismiss()
            self.load_project()

        actions.add_widget(make_button('ACCEPT', accept, height=dp(38)))
        actions.add_widget(make_button('CANCEL', lambda *_: popup.dismiss(), height=dp(38)))
        box.add_widget(actions)
        popup.open()

    def on_start(self):
        try:
            from android.permissions import request_permissions
            request_permissions(['android.permission.READ_MEDIA_AUDIO',
                                 'android.permission.READ_EXTERNAL_STORAGE'])
        except ImportError:
            pass
        # a damaged autosave is kept, never overwritten
        self._can_autosave = True
        if os.path.isfile(self._project_path('autosave')):
            self._can_autosave = self.load_project('autosave')

    def on_pause(self):
        if getattr(self, '_can_autosave', False):
            self.save_project('autosave')
        return True

    def on_stop(self):
        self.on_pause()
        if self._clock:
            self._clock.cancel()


if __name__ == '__main__':
    PocketDAW().run()
