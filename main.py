"""
libanogs Converter by rkzkee with CICADA
Kivy Android App - HOOK to MemoryPatch Converter
"""

import re
import os
import threading

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.filechooser import FileChooserListView
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from kivy.clock import Clock
from kivy.metrics import dp

# ── Colors ──────────────────────────────────────────────
BG       = get_color_from_hex("#0d0d0d")
SURFACE  = get_color_from_hex("#1a1a2e")
ACCENT   = get_color_from_hex("#00d4ff")
GREEN    = get_color_from_hex("#00ff88")
RED      = get_color_from_hex("#ff4444")
YELLOW   = get_color_from_hex("#ffd700")
DIM      = get_color_from_hex("#555577")
WHITE    = get_color_from_hex("#e8e8f0")

Window.clearcolor = BG


# ── Helpers ──────────────────────────────────────────────
def hex_color(c):
    return [c[0], c[1], c[2], 1]


def convert_lines(lines):
    """Core conversion logic: HOOK → MemoryPatch."""
    converted = []
    hook_count = 0
    pattern = re.compile(
        r'HOOK\s*\(\s*"([^"]+)"\s*,\s*(0x[0-9A-Fa-f]+)\s*,\s*"h([^"]+)"\s*,\s*\d+\s*\)\s*;?'
    )
    for line in lines:
        original = line.rstrip()
        match = pattern.search(line)
        if match:
            lib      = match.group(1)
            offset   = match.group(2)
            hex_str  = match.group(3)
            spaced   = ' '.join(hex_str[i:i+2].upper() for i in range(0, len(hex_str), 2))
            indent   = re.match(r'^\s*', line).group(0)
            new_line = f'{indent}MemoryPatch::createWithHex("{lib}", {offset}, "{spaced}").Modify();'
            converted.append(new_line)
            hook_count += 1
        else:
            converted.append(original)
    return converted, hook_count


# ── Custom Widgets ───────────────────────────────────────
class CyanButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal  = ''
        self.background_color   = ACCENT
        self.color              = BG
        self.bold               = True
        self.font_size          = dp(14)
        self.size_hint_y        = None
        self.height             = dp(44)


class DangerButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal  = ''
        self.background_color   = RED
        self.color              = WHITE
        self.bold               = True
        self.font_size          = dp(14)
        self.size_hint_y        = None
        self.height             = dp(44)


class LogView(ScrollView):
    """Auto-scrolling log output."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.label = Label(
            text='',
            markup=True,
            size_hint_y=None,
            halign='left',
            valign='top',
            padding=(dp(8), dp(8)),
            color=WHITE,
            font_size=dp(12),
            font_name='RobotoMono-Regular',
        )
        self.label.bind(texture_size=self._update_height)
        self.label.bind(width=lambda *a: self.label.setter('text_size')(self.label, (self.label.width, None)))
        self.add_widget(self.label)

    def _update_height(self, instance, value):
        instance.height = value[1]

    def log(self, msg, color=None):
        if color:
            msg = f'[color={color}]{msg}[/color]'
        self.label.text += msg + '\n'
        Clock.schedule_once(lambda dt: setattr(self, 'scroll_y', 0), 0.05)

    def clear(self):
        self.label.text = ''


# ── File Chooser Popup ───────────────────────────────────
class FilePickerPopup(Popup):
    def __init__(self, callback, start_path='/', filters=None, **kwargs):
        super().__init__(**kwargs)
        self.callback   = callback
        self.title      = 'Select File'
        self.size_hint  = (0.95, 0.85)

        layout = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(8))

        self.chooser = FileChooserListView(
            path=start_path,
            filters=filters or ['*'],
        )
        layout.add_widget(self.chooser)

        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        cancel_btn = DangerButton(text='Cancel')
        cancel_btn.bind(on_press=self.dismiss)
        select_btn = CyanButton(text='Select')
        select_btn.bind(on_press=self._select)
        btn_row.add_widget(cancel_btn)
        btn_row.add_widget(select_btn)
        layout.add_widget(btn_row)

        self.content = layout

    def _select(self, *_):
        if self.chooser.selection:
            self.callback(self.chooser.selection[0])
        self.dismiss()


# ── Main Screen ──────────────────────────────────────────
class ConverterScreen(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', spacing=dp(8), padding=dp(12), **kwargs)

        # ── Header ──
        self.add_widget(Label(
            text='[b][color=00d4ff]LIBANOGS CONVERTER[/color][/b]\n'
                 '[color=555577]by rkzkee  ·  with CICADA[/color]',
            markup=True, size_hint_y=None, height=dp(60),
            font_size=dp(16), halign='center',
        ))

        # ── Input file row ──
        in_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.input_path = TextInput(
            hint_text='Input file path…',
            multiline=False,
            background_color=SURFACE,
            foreground_color=WHITE,
            cursor_color=ACCENT,
            font_size=dp(13),
        )
        pick_in = CyanButton(text='Browse', size_hint_x=None, width=dp(90))
        pick_in.bind(on_press=self._pick_input)
        in_row.add_widget(self.input_path)
        in_row.add_widget(pick_in)
        self.add_widget(in_row)

        # ── Output file row ──
        out_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.output_path = TextInput(
            hint_text='Output file path (leave blank = auto)',
            multiline=False,
            background_color=SURFACE,
            foreground_color=WHITE,
            cursor_color=ACCENT,
            font_size=dp(13),
        )
        pick_out = CyanButton(text='Browse', size_hint_x=None, width=dp(90))
        pick_out.bind(on_press=self._pick_output)
        out_row.add_widget(self.output_path)
        out_row.add_widget(pick_out)
        self.add_widget(out_row)

        # ── Action buttons ──
        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        preview_btn = CyanButton(text='Preview')
        preview_btn.background_color = YELLOW
        preview_btn.color = BG
        preview_btn.bind(on_press=self._preview)
        convert_btn = CyanButton(text='Convert')
        convert_btn.background_color = GREEN
        convert_btn.color = BG
        convert_btn.bind(on_press=self._convert)
        clear_btn = DangerButton(text='Clear Log')
        clear_btn.bind(on_press=lambda *_: self.log.clear())
        btn_row.add_widget(preview_btn)
        btn_row.add_widget(convert_btn)
        btn_row.add_widget(clear_btn)
        self.add_widget(btn_row)

        # ── Progress bar ──
        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=dp(10))
        self.add_widget(self.progress)

        # ── Log ──
        self.log = LogView()
        self.add_widget(self.log)

        self.log.log('[color=00d4ff]Ready. Pick a file and press Convert.[/color]')

    # ── File pickers ──────────────────────────────────────
    def _pick_input(self, *_):
        start = os.path.dirname(self.input_path.text) or '/'
        popup = FilePickerPopup(
            callback=lambda p: setattr(self.input_path, 'text', p),
            start_path=start,
            filters=['*.txt', '*.cpp', '*'],
            title='Select Input File',
        )
        popup.open()

    def _pick_output(self, *_):
        start = os.path.dirname(self.output_path.text) or '/'
        popup = FilePickerPopup(
            callback=lambda p: setattr(self.output_path, 'text', p),
            start_path=start,
            title='Select Output File',
        )
        popup.open()

    # ── Preview ───────────────────────────────────────────
    def _preview(self, *_):
        path = self.input_path.text.strip()
        if not path or not os.path.exists(path):
            self.log.log('[color=ff4444]✗ Input file not found.[/color]')
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                lines = f.readlines()[:10]
            self.log.log('[color=ffd700]── Preview (first 10 lines) ──[/color]')
            _, count = convert_lines(lines)
            converted, _ = convert_lines(lines)
            for orig, new in zip(lines, converted):
                orig = orig.rstrip()
                new  = new.rstrip()
                if orig != new:
                    self.log.log(f'  [color=ff4444]- {orig[:60]}[/color]')
                    self.log.log(f'  [color=00ff88]+ {new[:60]}[/color]')
                else:
                    self.log.log(f'  [color=555577]  {orig[:60]}[/color]')
            self.log.log(f'[color=00d4ff]Detected {count} HOOK(s) in first 10 lines.[/color]')
        except Exception as e:
            self.log.log(f'[color=ff4444]✗ {e}[/color]')

    # ── Convert ───────────────────────────────────────────
    def _convert(self, *_):
        input_file  = self.input_path.text.strip()
        output_file = self.output_path.text.strip() or None

        if not input_file:
            self.log.log('[color=ff4444]✗ Please select an input file.[/color]')
            return
        if not os.path.exists(input_file):
            self.log.log(f'[color=ff4444]✗ File not found: {input_file}[/color]')
            return

        # Run in background thread so UI stays responsive
        threading.Thread(target=self._do_convert, args=(input_file, output_file), daemon=True).start()

    def _do_convert(self, input_file, output_file):
        def ui(fn): Clock.schedule_once(lambda dt: fn(), 0)

        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            total = len(lines)
            ui(lambda: self.log.log(f'[color=00d4ff]Converting {os.path.basename(input_file)} ({total} lines)…[/color]'))
            ui(lambda: setattr(self.progress, 'value', 0))

            converted, hook_count = convert_lines(lines)

            # Animate progress
            for pct in range(0, 101, 5):
                Clock.schedule_once(lambda dt, p=pct: setattr(self.progress, 'value', p), pct * 0.01)

            if output_file is None:
                base = os.path.splitext(input_file)[0]
                ext  = os.path.splitext(input_file)[1]
                output_file = f'{base}_memorypatch{ext}'

            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(converted))

            out_name = os.path.basename(output_file)
            ui(lambda: self.log.log(f'[color=00ff88]✓ Done! {hook_count} HOOK(s) converted.[/color]'))
            ui(lambda: self.log.log(f'[color=00d4ff]📁 Saved → {out_name}[/color]'))

        except Exception as e:
            ui(lambda: self.log.log(f'[color=ff4444]✗ Error: {e}[/color]'))


# ── App Entry Point ──────────────────────────────────────
class LibanogsApp(App):
    def build(self):
        self.title = 'libanogs Converter'
        return ConverterScreen()


if __name__ == '__main__':
    LibanogsApp().run()
