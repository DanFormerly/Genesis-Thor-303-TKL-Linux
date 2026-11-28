#!/usr/bin/python3
"""Thor 303 TKL Studio: per-key lighting and built-in effects for the Genesis Thor 303 TKL.

A design is saved as JSON {name: "#rrggbb"} ("#000000" is off), which keyboard.py understands.
A key's brightness is the brightness of its color, so it needs nothing extra in the file.
"""
import json, pathlib, sys, time
from PyQt6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (QColor, QFont, QIcon, QImage, QKeySequence, QPainter, QPainterPath, QPalette,
                         QPen, QPixmap, QShortcut)
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QColorDialog, QFileDialog, QFrame, QGridLayout,
                             QHBoxLayout, QLabel, QMessageBox, QPushButton, QSizePolicy, QSlider,
                             QStackedWidget, QVBoxLayout, QWidget)

sys.dont_write_bytecode = True
from layout import keys, Y, NAV
import keyboard
import preview

U, M, G = 80, 22, 4                       # board units: pixels per key unit, margin, half-gap
SAVED = pathlib.Path.home() / ".config" / "thor303-studio" / "colors.json"
DESKTOP = pathlib.Path.home() / "Desktop"
if not DESKTOP.is_dir():
    DESKTOP = pathlib.Path.home()
PALETTE = ["#ff0000", "#ff7f00", "#ffff00", "#7fff00", "#00ff00", "#00ffff",
           "#007fff", "#0000ff", "#7f00ff", "#ff00ff", "#ff69b4", "#ffffff"]
LEGENDS = {
    "Grave": "~\n`", "1": "!\n1", "2": "@\n2", "3": "#\n3", "4": "$\n4", "5": "%\n5",
    "6": "^\n6", "7": "&\n7", "8": "*\n8", "9": "(\n9", "0": ")\n0", "Minus": "_\n-",
    "Equal": "+\n=", "Backspace": "←", "LBracket": "{\n[", "RBracket": "}\n]",
    "Semicolon": ":\n;", "Quote": "\"\n'", "Backslash": "|\n\\", "Comma": "<\n,",
    "Period": ">\n.", "Slash": "?\n/", "LShift": "Shift", "RShift": "Shift",
    "LCtrl": "Ctrl", "RCtrl": "Ctrl", "LAlt": "Alt", "RAlt": "Alt", "Menu": "☰",
    "Space": "", "Enter": "↵", "Up": "↑", "Left": "←", "Down": "↓", "Right": "→",
}
RASTER = (181, 63)                        # size imported pictures are scaled to (10 px per key unit)
# evdev key codes (Qt reports them plus 8), so keys light up by position whatever the language layout is
SCANCODES = dict(zip(
    [1, *range(2, 16), *range(16, 29), *range(29, 59), *range(59, 69), 70, 87, 88, 97, 99, 100,
     *range(102, 112), 119, 125, 126, 127],
    "Esc 1 2 3 4 5 6 7 8 9 0 Minus Equal Backspace Tab Q W E R T Y U I O P LBracket RBracket Enter "
    "LCtrl A S D F G H J K L Semicolon Quote Grave LShift Backslash Z X C V B N M Comma Period Slash "
    "RShift - LAlt Space Caps F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 ScrLk F11 F12 RCtrl PrtSc RAlt "
    "Home Up PgUp Left Right End Down PgDn Ins Del Pause Win Win Menu".split()))
GREEN, YELLOW, RED, BLUE, MUTED = "#3fb950", "#d29922", "#f85149", "#58a6ff", "#8b949e"
RAINBOW = ("qconicalgradient(cx:0.5, cy:0.5, angle:90, stop:0 #ff3b3b, stop:0.17 #ffd23b, "
           "stop:0.33 #3bff5a, stop:0.5 #3bffe8, stop:0.67 #3b7bff, stop:0.83 #d23bff, stop:1 #ff3b3b)")
STYLE = """
#root { background: #0d1117; }
QWidget { color: #e6edf3; font-size: 13px; }
QLabel { background: transparent; }
QToolTip { background: #161b22; color: #e6edf3; border: 1px solid #30363d; padding: 4px 6px; }
QFrame#card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; }
QFrame#line { background: #30363d; border: none; }
QLabel#title { font-family: monospace; font-size: 17px; font-weight: 700; }
QLabel#heading { font-family: monospace; font-size: 12px; font-weight: 700; color: #8b949e; }
QLabel#big { font-family: monospace; font-size: 18px; font-weight: 700; }
QLabel#muted { color: #8b949e; }
QLabel#mono { font-family: monospace; font-size: 12px; color: #8b949e; }
QLabel#badge { font-family: monospace; font-size: 12px; border: 1px solid #30363d; border-radius: 13px;
               padding: 5px 12px; background: #161b22; }
QPushButton { background: #21262d; color: #e6edf3; border: 1px solid #30363d; border-radius: 6px;
              padding: 6px 14px; font-weight: 600; }
QPushButton:hover { background: #30363d; border-color: #8b949e; }
QPushButton:pressed { background: #282e33; }
QPushButton:checked { background: #0d1117; border-color: #58a6ff; color: #58a6ff; }
QPushButton:disabled { color: #484f58; background: #161b22; border-color: #21262d; }
QPushButton#tab { background: transparent; border: none; border-bottom: 2px solid transparent;
                  border-radius: 0; padding: 9px 16px; color: #8b949e; }
QPushButton#tab:hover { color: #e6edf3; }
QPushButton#tab:checked { color: #e6edf3; border-bottom-color: #f78166; }
QPushButton#primary { background: #238636; border-color: #2ea043; color: white; padding: 9px 24px; }
QPushButton#primary:hover { background: #2ea043; }
QPushButton#effect { text-align: left; padding: 8px 10px; font-weight: 400; }
QPushButton#effect:checked { color: #e6edf3; border-color: #3fb950; }
QSlider { background: transparent; min-height: 20px; }
QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: #30363d; }
QSlider::sub-page:horizontal { border-radius: 2px; background: #3fb950; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: #e6edf3; }
QSlider::sub-page:horizontal:disabled { background: #21262d; }
QSlider::handle:horizontal:disabled { background: #30363d; }
"""


def dot(color, text):
    return f"<span style='color:{color}'>●</span>&nbsp;&nbsp;{text}"


def dot_icon():
    """Gray dot that turns green when its button is checked."""
    icon = QIcon()
    for state, color in [(QIcon.State.Off, "#484f58"), (QIcon.State.On, GREEN)]:
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.GlobalColor.transparent)
        p = QPainter(pixmap)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(4, 4, 8, 8)
        p.end()
        icon.addPixmap(pixmap, QIcon.Mode.Normal, state)
    return icon


def recolor(old, new):
    """The color a key gets: a full-brightness color keeps the brightness the key already had."""
    return with_level(new, level_of(old)) if old and level_of(new) == 100 else new


def px(u):
    return M + u * U


def shapes():
    """name -> (outline path, rectangle that holds the legend)"""
    out = {}
    for name, x, y, w in keys:
        rect = QRectF(px(x) + G, px(y) + G, w * U - 2 * G, U - 2 * G)
        path = QPainterPath()
        path.addRoundedRect(rect, 9, 9)
        out[name] = (path, rect)
    top, mid, bottom = px(Y[2]) + G, px(Y[3]) - G, px(Y[4]) - G
    left, step, right = px(13.5) + G, px(13.75) + G, px(15) - G
    path = QPainterPath(QPointF(left, top))
    for x, y in [(right, top), (right, bottom), (step, bottom), (step, mid), (left, mid)]:
        path.lineTo(x, y)
    path.closeSubpath()
    out["Enter"] = (path, QRectF(left, top, right - left, mid - top))
    return out


def centers():
    """name -> key center in layout units"""
    out = {name: (x + w / 2, y + 0.5) for name, x, y, w in keys}
    out["Enter"] = (14.25, Y[2] + 0.5)
    return out


def shifted(colors, dx, dy):
    """The picture moved by (dx, dy) units; each key takes the color of the key it came from."""
    where = centers()
    out = {}
    for name, (x, y) in where.items():
        distance, source = min((abs(a - (x - dx)) + abs(b - (y - dy)), n) for n, (a, b) in where.items())
        if distance <= 0.75 and source in colors:
            out[name] = colors[source]
    return out


def level_of(color):
    """Brightness of "#rrggbb" in percent."""
    return round(max(bytes.fromhex(color[1:])) * 100 / 255)


def with_level(color, percent):
    """The same hue at another brightness."""
    rgb = bytes.fromhex(color[1:])
    top = max(rgb)
    if not top:
        return color
    return "#" + "".join(f"{round(c * percent * 255 / 100 / top):02x}" for c in rgb)


def import_picture(path):
    """Key colors sampled from a picture stretched over the keyboard."""
    image = QImage(str(path))
    if image.isNull():
        raise ValueError("that file is not a picture I can read")
    width, height = RASTER
    canvas = QImage(width, height, QImage.Format.Format_RGB32)
    canvas.fill(QColor("black"))                        # transparent parts become off
    p = QPainter(canvas)
    p.drawImage(0, 0, image.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation))
    p.end()
    out = {}
    for name, (x, y) in centers().items():
        color = canvas.pixelColor(min(int(x / 18.1 * width), width - 1),
                                  min(int(y / 6.25 * height), height - 1))
        if max(color.red(), color.green(), color.blue()) >= 24:     # nearly black means off
            out[name] = color.name()
    return out


def parse(data, names):
    """File contents -> {name: color} without the keys that are off."""
    out = {}
    if not isinstance(data, dict) or not data:
        raise ValueError("this is not a keyboard design")
    for name, value in data.items():
        color = QColor(value) if isinstance(value, str) else QColor()
        if name not in names or not color.isValid():
            raise ValueError("this is not a keyboard design")
        if color.name() != "#000000":
            out[name] = color.name()
    return out


def saved_colors():
    try:
        return [QColor(c).name() for c in json.loads(SAVED.read_text()) if QColor(c).isValid()]
    except (OSError, ValueError, TypeError):
        return []


class Board(QWidget):
    """A keyboard drawing. It only reports what the mouse does; the window decides what that means."""
    pressed = pyqtSignal(object, object, object)   # key name or None, mouse button, modifiers
    dragged = pyqtSignal(str, object)              # key name, mouse buttons
    wheeled = pyqtSignal(str, int)                 # key name, +1 or -1

    def __init__(self, typed, editable=False, minimum=(760, 270)):
        super().__init__()
        self.shapes = shapes()
        self.colors, self.selected, self.hover = {}, set(), None
        self.typed = typed                         # name -> strength 0..1 of a recent key press
        self.editable = editable
        self.size_units = (px(NAV + 3) + M, px(6.25) + M)
        self.setMinimumSize(*minimum)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(editable)

    def transform(self):
        width, height = self.size_units
        scale = min(self.width() / width, self.height() / height)
        return scale, (self.width() - width * scale) / 2, (self.height() - height * scale) / 2

    def key_at(self, pos):
        scale, left, top = self.transform()
        point = QPointF((pos.x() - left) / scale, (pos.y() - top) / scale)
        return next((n for n, (path, _) in self.shapes.items() if path.contains(point)), None)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        scale, left, top = self.transform()
        p.translate(left, top)
        p.scale(scale, scale)
        case = QRectF(0, 0, *self.size_units)
        p.setPen(QPen(QColor("#30363d"), 1.5))
        p.setBrush(QColor("#010409"))
        p.drawRoundedRect(case.adjusted(1, 1, -1, -1), 16, 16)
        for name, (path, rect) in self.shapes.items():
            self.draw_key(p, name, path, rect)

    def draw_key(self, p, name, path, rect):
        color = self.colors.get(name)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#21262d" if name == self.hover else "#161b22"))
        p.drawPath(path)
        legend_color, edge = QColor("#484f58"), QPen(QColor("#30363d"), 1.5)
        if color:
            level = level_of(color) / 100
            shown = QColor(with_level(color, 40 + 60 * level))     # dim keys stay visible on screen
            glow = QColor(shown)
            glow.setAlpha(round((18 + 62 * level) if self.editable else (30 + 120 * level)))
            p.setBrush(glow)
            p.drawPath(path)
            legend_color, edge = shown, QPen(shown, 2.5)
        pressed = self.typed.get(name, 0)
        if pressed:
            p.setBrush(QColor(255, 255, 255, round(150 * pressed)))
            p.drawPath(path)
            if pressed > 0.5:
                legend_color, edge = QColor("white"), QPen(QColor("white"), 3)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(edge)
        p.drawPath(path)
        legend = LEGENDS.get(name, name)
        font = QFont("monospace")
        font.setBold(True)
        font.setPixelSize(22 if len(legend) <= 3 else 15)
        p.setFont(font)
        p.setPen(legend_color)
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, legend)
        if color and self.editable:                                # the key's own brightness bar
            bar = QRectF(rect.center().x() - 20, rect.bottom() - 10, 40, 4)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 40))
            p.drawRoundedRect(bar, 2, 2)
            p.setBrush(legend_color)
            p.drawRoundedRect(QRectF(bar.x(), bar.y(), bar.width() * level_of(color) / 100, 4), 2, 2)
        if name in self.selected:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(BLUE), 4))
            p.drawPath(path)

    def mousePressEvent(self, e):
        if self.editable:
            self.pressed.emit(self.key_at(e.position()), e.button(), e.modifiers())

    def mouseMoveEvent(self, e):
        if not self.editable:
            return
        name = self.key_at(e.position())
        if name != self.hover:
            self.hover = name
            self.setToolTip(f"{name}: {level_of(self.colors[name])} %" if name in self.colors else name or "")
            self.update()
        if name and e.buttons() != Qt.MouseButton.NoButton:
            self.dragged.emit(name, e.buttons())

    def leaveEvent(self, _):
        self.hover = None
        self.update()

    def wheelEvent(self, e):
        name = self.key_at(e.position())
        if self.editable and name and e.angleDelta().y():
            self.wheeled.emit(name, 1 if e.angleDelta().y() > 0 else -1)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("root")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(STYLE)
        self.colors = {}                  # replaced on every change, so undo can keep old ones
        self.undos, self.redos = [], []
        self.dirty, self.path = False, None
        self.stroke = None
        self.adjusting = None             # (keys, colors before) while one brightness change goes on
        self.brush = PALETTE[0]
        self.tool = "paint"
        self.saved = []
        self.held, self.released, self.hits = set(), {}, []        # typing, for the key press lights
        self.typed = {}
        self.preview_source = "design"

        self.board = Board(self.typed, editable=True, minimum=(900, 330))
        self.board.pressed.connect(self.press_key)
        self.board.dragged.connect(self.drag_key)
        self.board.wheeled.connect(self.wheel_key)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(self.header())
        line = QFrame()
        line.setObjectName("line")
        line.setFixedHeight(1)
        layout.addWidget(line)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.design_page())
        self.pages.addWidget(self.effects_page())
        self.pages.addWidget(self.preview_page())
        body = QVBoxLayout()
        body.setContentsMargins(20, 14, 20, 16)
        body.addWidget(self.pages)
        layout.addLayout(body)
        self.shortcuts()
        QApplication.instance().installEventFilter(self)

        self.watch = QTimer(self)
        self.watch.timeout.connect(self.check_keyboard)
        self.watch.start(2000)
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.clock.start(33)
        self.was_lit = False
        self.check_keyboard()
        self.pick(self.brush)
        self.choose_effect(0)
        self.refresh()

    # ---- building blocks
    def button(self, label, action=None, tip=None, name=None, checkable=False):
        button = QPushButton(label)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(checkable)
        if action:
            button.clicked.connect(lambda _: action())
        if tip:
            button.setToolTip(tip)
        if name:
            button.setObjectName(name)
        return button

    def label(self, text, name=None):
        label = QLabel(text)
        if name:
            label.setObjectName(name)
        return label

    def row(self, *widgets, spacing=8):
        row = QHBoxLayout()
        row.setSpacing(spacing)
        for widget in widgets:
            if widget is None:
                row.addStretch()
            elif isinstance(widget, QWidget):
                row.addWidget(widget)
            else:
                row.addLayout(widget)
        return row

    def card(self, heading):
        card = QFrame()
        card.setObjectName("card")
        box = QVBoxLayout(card)
        box.setContentsMargins(14, 12, 14, 14)
        box.setSpacing(9)
        box.addWidget(self.label(dot(GREEN, heading.lower()), "heading"))
        return card, box

    def swatch(self, background, action, size=28):
        swatch = self.button("", action)
        swatch.setFixedSize(size, size)
        self.paint_swatch(swatch, background)
        return swatch

    def paint_swatch(self, swatch, background):
        radius = swatch.width() // 2
        swatch.setStyleSheet(
            f"QPushButton {{ background: {background}; border: 2px solid #30363d; border-radius: {radius}px;"
            f" padding: 0; }}"
            "QPushButton:hover { border-color: #8b949e; }"
            "QPushButton:checked { border: 3px solid white; }"
            "QPushButton:disabled { background: #21262d; border: 2px solid #30363d; }")

    def slider(self, low, high, value, step=1):
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        slider.setRange(low, high)
        slider.setSingleStep(step)
        slider.setPageStep(step)
        slider.setValue(value)
        return slider

    # ---- header
    def header(self):
        title = self.label(dot(GREEN, "thor303-studio"), "title")
        self.tabs = QButtonGroup(self)
        buttons = []
        for number, text in enumerate(["Design", "Effects", "Preview"]):
            tab = self.button(text, lambda n=number: self.show_page(n), name="tab", checkable=True)
            self.tabs.addButton(tab, number)
            buttons.append(tab)
        buttons[0].setChecked(True)
        self.connection = self.label("", "badge")
        row = self.row(title, *buttons, None, self.connection, spacing=4)
        row.insertSpacing(1, 24)
        row.setContentsMargins(20, 0, 20, 0)
        return row

    def show_page(self, number):
        self.tabs.button(number).setChecked(True)
        self.pages.setCurrentIndex(number)
        self.tick()

    def check_keyboard(self):
        try:
            keyboard.device()
            found = True
        except OSError:
            found = False
        self.connection.setText(dot(GREEN, "Keyboard connected") if found else dot(RED, "Keyboard not found"))

    # ---- typing and previews
    def eventFilter(self, target, event):
        """Light up keys typed while the app has focus. Nothing is stored or sent anywhere."""
        kind = event.type()
        if kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease) and not event.isAutoRepeat():
            name = SCANCODES.get(event.nativeScanCode() - 8)
            if name in self.board.shapes:
                if kind == QEvent.Type.KeyPress and name not in self.held:
                    self.held.add(name)
                    self.hits.append((name, time.monotonic()))
                    self.tick()
                elif kind == QEvent.Type.KeyRelease and name in self.held:
                    self.held.discard(name)
                    self.released[name] = time.monotonic()
                    self.tick()
        elif kind == QEvent.Type.WindowDeactivate and target is self:
            self.held.clear()                      # the releases go to another window
        return False

    def tick(self):
        now = time.monotonic()
        self.hits = [(n, t) for n, t in self.hits if now - t < 8]               # a slow wave takes a while
        self.released = {n: t for n, t in self.released.items() if now - t < 0.4}
        self.typed.clear()
        self.typed.update({n: 1 - (now - t) / 0.4 for n, t in self.released.items()})
        self.typed.update({n: 1 for n in self.held})
        page = self.pages.currentIndex()
        if page == 0:
            if self.typed or self.was_lit:
                self.board.update()
            self.was_lit = bool(self.typed)
        elif page == 1:
            self.show_effect(self.effect_board, now)
        elif self.preview_source == "effect":
            self.show_effect(self.big_board, now)
        else:
            self.big_board.colors = {n: self.dimmed(c, self.overall.value()) for n, c in self.colors.items()}
            self.big_board.update()

    def dimmed(self, color, brightness):
        return with_level(color, max(2, round(level_of(color) * (0.15 + 0.2125 * brightness))))

    def show_effect(self, board, now):
        mode = self.effect_group.checkedId()
        if mode == keyboard.STEADY:
            color = self.steady_color
        elif mode in keyboard.COLOR_EFFECTS and self.effect_color < 7:
            color = keyboard.PRESET_RGB[self.effect_color]
        else:
            color = None
        speed = 0.35 + 0.4 * self.speed.value()
        hits = [(n, (now - t) * speed) for n, t in self.hits]
        colors = preview.frame(mode, now * speed, centers(), color, hits)
        board.colors = {n: self.dimmed(c, self.effect_brightness.value()) for n, c in colors.items()}
        # the preview of a press-reacting effect should not be covered by the white key press light
        board.typed = {} if mode in preview.REACTIVE else self.typed
        board.update()
        if board is self.big_board:
            self.preview_note.setText(f"{keyboard.EFFECTS[mode]}: approximation of the built-in animation"
                                      if mode in preview.PREVIEWABLE else
                                      f"{keyboard.EFFECTS[mode]} has no preview")

    def preview_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        group = QButtonGroup(self)
        buttons = []
        for source, text in [("design", "My design"), ("effect", "Selected effect")]:
            button = self.button(text, lambda s=source: self.set_preview(s), checkable=True)
            group.addButton(button)
            buttons.append(button)
        buttons[0].setChecked(True)
        self.preview_note = self.label("", "mono")
        layout.addLayout(self.row(*buttons, None, self.preview_note))
        self.big_board = Board(self.typed)
        layout.addWidget(self.big_board, 1)
        layout.addWidget(self.label(
            dot(GREEN, "type on your keyboard and the keys light up here (only while this window is focused)"), "mono"))
        self.set_preview("design")
        return page

    def set_preview(self, source):
        self.preview_source = source
        self.preview_note.setText("how your design will look" if source == "design"
                                  else "approximation of the built-in animation")
        if source == "design" and hasattr(self, "big_board"):
            self.big_board.typed = self.typed

    # ---- design page
    def design_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.file_label = self.label("", "mono")
        layout.addLayout(self.row(
            self.button("Open", self.open, "Ctrl+O"), self.button("Save", self.save, "Ctrl+S"),
            self.button("Save as", self.save_as, "Ctrl+Shift+S"),
            self.button("Import picture", self.import_dialog, "Stretch a picture over the keys"),
            None, self.file_label))
        layout.addWidget(self.board, 1)
        cards = QHBoxLayout()
        cards.setSpacing(12)
        for card, stretch in [(self.tool_card(), 2), (self.color_card(), 3),
                              (self.brightness_card(), 3), (self.arrange_card(), 2)]:
            cards.addWidget(card, stretch)
        layout.addLayout(cards)
        self.status = self.label("", "mono")
        layout.addLayout(self.row(
            self.status, None, self.button("Send to keyboard", self.send, "Ctrl+Return", "primary")))
        return page

    def tool_card(self):
        card, box = self.card("TOOLS")
        grid = QGridLayout()
        self.tools = {}
        group = QButtonGroup(self)
        for index, (tool, text, tip) in enumerate([
                ("paint", "Paint", "Left paints, right erases, middle picks a color"),
                ("erase", "Erase", "Turn keys off"),
                ("pick", "Pick", "Take the color of a key"),
                ("select", "Select", "Click or drag over keys, then set their brightness or color")]):
            button = self.button(text, lambda t=tool: self.set_tool(t), tip, checkable=True)
            group.addButton(button)
            self.tools[tool] = button
            grid.addWidget(button, index // 2, index % 2)
        self.tools["paint"].setChecked(True)
        box.addLayout(grid)
        box.addLayout(self.row(self.button("Undo", self.undo, "Ctrl+Z"), self.button("Redo", self.redo, "Ctrl+Y")))
        box.addStretch()
        return card

    def color_card(self):
        card, box = self.card("COLOR")
        self.current = self.swatch(self.brush, self.custom, 56)
        self.current.setToolTip("Current color: click for any color")
        grid = QGridLayout()
        grid.setSpacing(5)
        for index, color in enumerate(PALETTE):
            grid.addWidget(self.swatch(color, lambda c=color: self.pick(c)), index // 6, index % 6)
        box.addLayout(self.row(self.current, grid, None, spacing=10))
        self.saved_bar = self.row(None, spacing=5)
        for color in saved_colors():
            self.add_saved(color)
        box.addLayout(self.row(
            self.button("Custom…", self.custom), self.button("Save color", self.save_color,
                                                             "Keep the current color below"), None))
        box.addLayout(self.saved_bar)
        box.addStretch()
        return card

    def brightness_card(self):
        card, box = self.card("BRIGHTNESS")
        self.target = self.label("")
        self.percent = self.label("", "muted")
        box.addLayout(self.row(self.target, None, self.percent))
        self.level = self.slider(5, 100, 100, 5)
        self.level.valueChanged.connect(self.set_level)
        self.level.sliderReleased.connect(self.end_adjust)
        box.addWidget(self.level)
        hint = self.label("Scroll over a key to dim just that one.", "muted")
        hint.setWordWrap(True)
        box.addWidget(hint)
        self.overall_label = self.label("")
        self.overall = self.slider(0, 4, 4)
        self.overall.valueChanged.connect(lambda v: self.overall_label.setText(f"Whole keyboard: {v} of 4"))
        self.overall_label.setText("Whole keyboard: 4 of 4")
        box.addWidget(self.overall_label)
        box.addWidget(self.overall)
        box.addStretch()
        return card

    def arrange_card(self):
        card, box = self.card("ARRANGE")
        box.addLayout(self.row(self.button("Fill all", self.fill), self.button("Clear", self.clear)))
        box.addWidget(self.button("Select all", self.select_all, "Ctrl+A"))
        grid = QGridLayout()
        grid.setSpacing(4)
        for text, dx, dy, row, column in [("▲", 0, -1, 0, 1), ("◀", -1, 0, 1, 0),
                                          ("▼", 0, 1, 1, 1), ("▶", 1, 0, 1, 2)]:
            grid.addWidget(self.button(text, lambda dx=dx, dy=dy: self.shift(dx, dy), "Move the picture"),
                           row, column)
        box.addLayout(grid)
        box.addStretch()
        return card

    # ---- effects page
    def effects_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        self.effect_board = Board(self.typed)
        outer.addWidget(self.effect_board, 1)
        self.effect_hint = self.label("", "mono")
        outer.addWidget(self.effect_hint)
        layout = QHBoxLayout()
        layout.setSpacing(12)
        outer.addLayout(layout)

        chooser, box = self.card("EFFECTS")
        grid = QGridLayout()
        grid.setSpacing(6)
        self.effect_group = QButtonGroup(self)
        icon = dot_icon()
        for index, name in enumerate(keyboard.EFFECTS):
            button = self.button(name, lambda i=index: self.choose_effect(i), name="effect", checkable=True)
            button.setIcon(icon)
            button.setIconSize(QSize(16, 16))
            self.effect_group.addButton(button, index)
            grid.addWidget(button, index // 4, index % 4)
        box.addLayout(grid)
        box.addStretch()
        layout.addWidget(chooser, 3)

        settings, box = self.card("SETTINGS")
        settings.setMinimumWidth(360)
        self.effect_title = self.label("", "big")
        box.addWidget(self.effect_title)
        self.effect_brightness_label, self.speed_label = self.label(""), self.label("")
        self.effect_brightness, self.speed = self.slider(0, 4, 4), self.slider(0, 4, 2)
        for label, slider in [(self.effect_brightness_label, self.effect_brightness),
                              (self.speed_label, self.speed)]:
            slider.valueChanged.connect(lambda _: self.update_effect_labels())
            box.addWidget(label)
            box.addWidget(slider)
        self.color_label = self.label("")
        box.addWidget(self.color_label)

        self.effect_color = 7
        self.color_group = QButtonGroup(self)
        self.preset_colors = QWidget()
        colors = QHBoxLayout(self.preset_colors)
        colors.setContentsMargins(0, 0, 0, 0)
        colors.setSpacing(8)
        for index, rgb in enumerate(keyboard.PRESET_RGB + [RAINBOW]):
            swatch = self.swatch(rgb, lambda i=index: self.choose_effect_color(i), 30)
            swatch.setCheckable(True)
            swatch.setToolTip(keyboard.EFFECT_COLORS[index])
            self.color_group.addButton(swatch, index)
            colors.addWidget(swatch)
        self.rainbow = self.color_group.button(7)
        colors.addStretch()
        box.addWidget(self.preset_colors)

        self.steady_color = "#ff0000"
        self.steady_button = self.button("", self.choose_steady_color, "Any color you like")
        self.steady_swatch = self.swatch(self.steady_color, self.choose_steady_color, 30)
        box.addLayout(self.row(self.steady_swatch, self.steady_button, None))
        self.show_steady_color()
        box.addStretch()
        self.effect_status = self.label("", "mono")
        apply = self.button("Apply effect", self.apply_effect, "Ctrl+Return", "primary")
        box.addLayout(self.row(self.effect_status, None, apply))
        layout.addWidget(settings, 2)
        return page

    def choose_effect(self, mode):
        self.effect_group.button(mode).setChecked(True)
        self.effect_title.setText(keyboard.EFFECTS[mode])
        steady, colorable = mode == keyboard.STEADY, mode in keyboard.COLOR_EFFECTS
        self.preset_colors.setVisible(not steady)
        self.steady_button.setVisible(steady)
        self.steady_swatch.setVisible(steady)
        if mode in preview.REACTIVE:
            hint = dot(YELLOW, "press some keys: this effect reacts to typing")
        elif mode in preview.PREVIEWABLE:
            hint = dot(MUTED, "preview is an approximation, the keyboard draws the real animation")
        else:
            hint = dot(MUTED, "no preview for this effect, apply it to see it on the keyboard")
        self.effect_hint.setText(hint)
        for button in self.color_group.buttons():
            button.setEnabled(colorable)
        self.color_group.setExclusive(False)
        for number, button in enumerate(self.color_group.buttons()):
            button.setChecked(colorable and self.color_group.id(button) == self.effect_color)
        self.color_group.setExclusive(True)
        self.color_label.setText("Color" if colorable else
                                 f"<span style='color:{MUTED}'>Color: rainbow (this effect cannot change it)</span>")
        self.speed.setEnabled(not steady)
        self.update_effect_labels()

    def update_effect_labels(self):
        self.effect_brightness_label.setText(f"Brightness: {self.effect_brightness.value()} of 4")
        self.speed_label.setText(f"Speed: {self.speed.value()} of 4" if self.speed.isEnabled()
                                 else "Speed: not used")

    def choose_effect_color(self, number):
        self.effect_color = number

    def show_steady_color(self):
        self.paint_swatch(self.steady_swatch, self.steady_color)
        self.steady_button.setText(f"{self.steady_color.upper()}  change…")

    def choose_steady_color(self):
        color = QColorDialog.getColor(QColor(self.steady_color), self)
        if color.isValid():
            self.steady_color = color.name()
            self.show_steady_color()

    def apply_effect(self):
        mode = self.effect_group.checkedId()
        color = self.steady_color if mode == keyboard.STEADY else self.effect_color
        self.transfer(self.effect_status, lambda: keyboard.send_effect(
            mode, self.effect_brightness.value(), self.speed.value(), color))

    # ---- shortcuts
    def shortcuts(self):
        def on(keys_, action, page=None):
            QShortcut(QKeySequence(keys_), self,
                      lambda: action() if page is None or self.pages.currentIndex() == page else None)
        for key, action in [("Ctrl+O", self.open), ("Ctrl+S", self.save), ("Ctrl+Shift+S", self.save_as),
                            ("Ctrl+Z", self.undo), ("Ctrl+Y", self.redo), ("Ctrl+A", self.select_all),
                            ("Escape", lambda: self.select(set()))]:
            on(key, action, 0)
        on("Ctrl+Return", lambda: self.apply_effect() if self.pages.currentIndex() == 1 else self.send())

    # ---- tools and mouse
    def set_tool(self, tool):
        self.tool = tool
        self.tools[tool].setChecked(True)
        if tool != "select":
            self.select(set())
        cross = tool in ("pick", "select")
        self.board.setCursor(Qt.CursorShape.CrossCursor if cross else Qt.CursorShape.PointingHandCursor)
        self.show_level()

    def press_key(self, name, button, modifiers):
        left = button == Qt.MouseButton.LeftButton
        if button == Qt.MouseButton.MiddleButton or (self.tool == "pick" and left):
            if name in self.colors:
                self.pick(self.colors[name])
                if self.tool == "pick":
                    self.set_tool("paint")
        elif self.tool == "select":
            if left:
                adding = modifiers & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
                if not adding:
                    self.select({name} if name else set())
                elif name:
                    self.select(self.board.selected ^ {name})
        else:
            self.end_adjust()
            self.stroke = self.colors          # becomes an undo step if something changes
            if name and button in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
                self.paint_key(name, None if self.tool == "erase" or not left else self.brush)

    def drag_key(self, name, buttons):
        left = buttons & Qt.MouseButton.LeftButton
        if self.tool == "select":
            if left and name not in self.board.selected:
                self.select(self.board.selected | {name})
        elif self.tool in ("paint", "erase") and (left or buttons & Qt.MouseButton.RightButton):
            self.paint_key(name, None if self.tool == "erase" or not left else self.brush)

    def wheel_key(self, name, direction):
        names = self.board.selected if name in self.board.selected else {name}
        lit = [n for n in names if n in self.colors]
        if lit:
            current = level_of(self.colors[name if name in self.colors else lit[0]])
            self.adjust(names, max(5, min(100, current + 10 * direction)))
            self.show_level()

    # ---- selection and brightness
    def select(self, names):
        self.end_adjust()
        self.board.selected = set(names)
        self.board.update()
        self.show_level()

    def select_all(self):
        self.set_tool("select")
        self.select(set(self.board.shapes))

    def show_level(self):
        """Point the slider at the selection, or at the brush when nothing is selected."""
        selected = self.board.selected
        lit = sorted(n for n in selected if n in self.colors)
        if selected:
            text = next(iter(selected)) if len(selected) == 1 else f"{len(selected)} keys selected"
            value = level_of(self.colors[lit[0]]) if lit else 100
            enabled = bool(lit)
            if not lit:
                text += " (off)"
        else:
            enabled = self.brush != "#000000"
            text = "Brush"
            value = level_of(self.brush) if enabled else 100
        self.target.setText(text)
        self.level.setEnabled(enabled)
        self.level.blockSignals(True)
        self.level.setValue(value)
        self.level.blockSignals(False)
        self.percent.setText(f"{value} %" if enabled else "")

    def set_level(self, value):
        self.percent.setText(f"{value} %")
        if self.board.selected:
            self.adjust(self.board.selected, value)
        else:
            self.brush = with_level(self.brush_base, value)
            self.paint_swatch(self.current, self.brush)

    def adjust(self, names, value):
        """Set the brightness of keys. Consecutive changes to the same keys are one undo step."""
        names = frozenset(names)
        if self.adjusting is None or self.adjusting[0] != names:
            self.adjusting = (names, self.colors)
        before = self.adjusting[1]         # always scale the original, so the hue does not drift
        colors = dict(self.colors)
        for name in names:
            if name in before:
                colors[name] = with_level(before[name], value)
        if colors != self.colors:
            if not self.undos or self.undos[-1] is not before:
                self.remember(before)
            self.colors = colors
            self.refresh()

    def end_adjust(self):
        self.adjusting = None

    # ---- colors
    def pick(self, color):
        """Choose the brush color; with keys selected, color those keys too."""
        self.end_adjust()
        self.brush = self.brush_base = color
        off = color == "#000000"
        self.paint_swatch(self.current, "#24262e" if off else color)
        if self.board.selected:
            colors = {n: c for n, c in self.colors.items() if n not in self.board.selected}
            if not off:
                colors.update({n: recolor(self.colors.get(n), color) for n in self.board.selected})
            self.change(colors)
        self.show_level()

    def custom(self):
        color = QColorDialog.getColor(QColor(self.brush), self)
        if color.isValid():
            self.pick(color.name())

    def add_saved(self, color):
        swatch = self.swatch(color, lambda: self.pick(color), 24)
        swatch.setToolTip(f"{color} (right click to remove)")
        swatch.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        swatch.customContextMenuRequested.connect(lambda _: self.remove_saved(color, swatch))
        self.saved_bar.insertWidget(self.saved_bar.count() - 1, swatch)
        self.saved.append(color)

    def save_color(self):
        if self.brush != "#000000" and self.brush not in self.saved:
            self.add_saved(self.brush)
            self.write_saved()

    def remove_saved(self, color, swatch):
        self.saved.remove(color)
        swatch.hide()
        swatch.deleteLater()
        self.write_saved()

    def write_saved(self):
        try:
            SAVED.parent.mkdir(parents=True, exist_ok=True)
            SAVED.write_text(json.dumps(self.saved) + "\n")
        except OSError as error:
            QMessageBox.warning(self, "Could not save colors", str(error))

    # ---- editing; every change goes through remember() so undo sees it
    def remember(self, colors):
        self.undos = self.undos[-199:] + [colors]
        self.redos.clear()
        self.dirty = True

    def change(self, colors):
        self.end_adjust()
        if colors != self.colors:
            self.remember(self.colors)
            self.colors = colors
            self.refresh()

    def paint_key(self, name, color):
        if color == "#000000":
            color = None
        elif color:
            color = recolor(self.colors.get(name), color)
        if self.colors.get(name) == color:
            return
        if self.stroke is not None:
            self.remember(self.stroke)
            self.stroke = None
        colors = {n: c for n, c in self.colors.items() if n != name}
        if color:
            colors[name] = color
        self.colors = colors
        self.refresh()

    def travel(self, source, target):
        if source:
            self.end_adjust()
            target.append(self.colors)
            self.colors = source.pop()
            self.stroke, self.dirty = None, True
            self.refresh()
            self.show_level()

    def undo(self):
        self.travel(self.undos, self.redos)

    def redo(self):
        self.travel(self.redos, self.undos)

    def fill(self):
        color = self.brush
        self.change({} if color == "#000000" else
                    {n: recolor(self.colors.get(n), color) for n in self.board.shapes})
        self.show_level()

    def clear(self):
        self.change({})
        self.show_level()

    def shift(self, dx, dy):
        self.change(shifted(self.colors, dx, dy))
        self.show_level()

    def refresh(self):
        self.board.colors = self.colors
        self.board.update()
        name = self.path.name if self.path else "untitled"
        state = dot(YELLOW, "unsaved") if self.dirty else dot(GREEN, "saved")
        self.file_label.setText(f"{name} · {len(self.colors)} keys lit · {state if self.path or self.dirty else 'new'}")
        self.setWindowTitle(f"Thor 303 TKL Studio — {name}{' *' if self.dirty else ''}")

    # ---- files
    def may_discard(self):
        if not self.dirty:
            return True
        answer = QMessageBox.question(
            self, "Unsaved changes", "Throw away the unsaved changes?",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        return answer == QMessageBox.StandardButton.Discard

    def closeEvent(self, event):
        event.accept() if self.may_discard() else event.ignore()

    def open(self):
        if self.may_discard():
            path, _ = QFileDialog.getOpenFileName(self, "Open", str(DESKTOP), "Designs (*.json)")
            if path:
                self.load(path)

    def load(self, path):
        try:
            colors = parse(json.loads(pathlib.Path(path).read_text()), self.board.shapes)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Open failed", str(error))
            return
        self.colors, self.path, self.dirty = colors, pathlib.Path(path), False
        self.undos, self.redos = [], []
        self.select(set())
        self.refresh()

    def preset(self):
        return {n: self.colors.get(n, "#000000") for n in self.board.shapes}

    def save(self):
        if self.path is None:
            return self.save_as()
        self.save_to(self.path)

    def save_as(self):
        default = self.path.name if self.path else "my-design.json"
        path, _ = QFileDialog.getSaveFileName(self, "Save design", str(DESKTOP / default), "JSON (*.json)")
        if path:
            self.save_to(pathlib.Path(path if path.endswith(".json") else path + ".json"))

    def save_to(self, path):
        try:
            temporary = path.with_name(path.name + ".tmp")
            temporary.write_text(json.dumps(self.preset(), indent=2) + "\n")
            temporary.replace(path)                       # never leaves a half-written file
        except OSError as error:
            QMessageBox.warning(self, "Save failed", str(error))
            return
        self.path, self.dirty = path, False
        self.refresh()

    def import_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import picture", str(pathlib.Path.home()),
                                              "Pictures (*.png *.jpg *.jpeg *.bmp *.webp);;All (*)")
        if path:
            self.import_file(path)

    def import_file(self, path):
        try:
            colors = import_picture(path)
        except ValueError as error:
            QMessageBox.warning(self, "Import failed", str(error))
            return
        self.change(colors)
        self.show_level()

    # ---- hardware
    def send(self):
        self.transfer(self.status, lambda: keyboard.send(self.preset(), self.overall.value()))

    def transfer(self, status, action):
        status.setText(dot(YELLOW, "sending, about 6 s…"))
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        error = None
        try:
            action()
        except (OSError, ValueError) as caught:
            error = str(caught)
        finally:
            QApplication.restoreOverrideCursor()
        status.setText(dot(RED, "not sent") if error else dot(GREEN, "sent to the keyboard"))
        if error:
            QMessageBox.warning(self, "Could not send", error)


def dark_palette():
    """Colors for the parts the style sheet does not cover, such as dialogs."""
    palette = QPalette()
    role = QPalette.ColorRole
    for name, color in [(role.Window, "#161b22"), (role.WindowText, "#e6edf3"), (role.Base, "#0d1117"),
                        (role.AlternateBase, "#161b22"), (role.Text, "#e6edf3"), (role.Button, "#21262d"),
                        (role.ButtonText, "#e6edf3"), (role.Highlight, "#1f6feb"),
                        (role.HighlightedText, "#ffffff"), (role.ToolTipBase, "#21262d"),
                        (role.ToolTipText, "#e6edf3")]:
        palette.setColor(name, QColor(color))
    return palette


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(dark_palette())
    window = Window()
    window.resize(1360, 920)
    window.show()
    if len(sys.argv) > 1:
        window.load(sys.argv[1])
    sys.exit(app.exec())
