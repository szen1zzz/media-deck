#!/usr/bin/env python3
"""Resizable, always visible local media controller with a terminal inspired skin."""
import sys
import fcntl
import json
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal, QObject
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QComboBox, QVBoxLayout,
    QHBoxLayout, QProgressBar, QInputDialog, QSizeGrip, QSizePolicy,
)
from Xlib import X, display, protocol
try:
    from .model import Mpris, artwork
except ImportError:
    from model import Mpris, artwork

CONFIG = Path.home() / '.config/media-deck/settings.json'
COLORS = {'Blood red': '#d40024', 'Ice blue': '#609edb', 'Mint': '#48a879',
          'Amber': '#c89137', 'Violet': '#9870d7', 'Silver': '#8d97a5'}


def valid_color(value):
    import re
    return isinstance(value, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', value) is not None


def load_settings():
    try:
        obj = json.loads(CONFIG.read_text())
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def clock(microseconds):
    seconds = max(0, microseconds // 1_000_000)
    return f'{seconds // 60}:{seconds % 60:02}'


class Results(QObject):
    snapshot = Signal(object)
    cover = Signal(object)


class MediaDeck(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.setWindowTitle('Media Deck Beta')
        self.setWindowRole('blackarch-media-deck')
        self.setMinimumSize(320, 335)
        self.settings = load_settings()
        self.accent = self.settings.get('accent', '#d40024')
        if not valid_color(self.accent):
            self.accent = '#d40024'
        self.data = {}
        self.received = time.monotonic()
        self.busy = False
        self.pending = []
        self.cover_url = ''
        self.cover_pixmap = None
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='media-control')
        self.art_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='cover-art')
        self.results = Results(self)
        self.results.snapshot.connect(self.completed, Qt.QueuedConnection)
        self.results.cover.connect(self.cover_ready, Qt.QueuedConnection)
        self.x = display.Display()
        self.layout_root = QVBoxLayout(self)
        self.layout_root.setContentsMargins(12, 10, 12, 8)
        self.layout_root.setSpacing(8)
        row = QHBoxLayout()
        self.heading = self.label('MEDIA DECK / BETA')
        self.heading.setObjectName('heading')
        row.addWidget(self.heading)
        row.addStretch()
        row.addWidget(self.label('[PINNED]'))
        self.layout_root.addLayout(row)
        self.information = QHBoxLayout()
        self.art = self.label('[ NO COVER ]')
        self.art.setAlignment(Qt.AlignCenter)
        self.art.setObjectName('cover')
        self.information.addWidget(self.art)
        details = QVBoxLayout()
        self.title = self.label('Waiting for Spotify')
        self.title.setObjectName('title')
        self.artist = self.label('')
        self.album = self.label('')
        self.source = self.label('LOCAL MPRIS')
        self.title.setMaximumHeight(66)
        self.artist.setMaximumHeight(40)
        self.album.setMaximumHeight(40)
        for item in (self.title, self.artist, self.album):
            item.setWordWrap(True)
            item.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        details.addWidget(self.title)
        details.addWidget(self.artist)
        details.addWidget(self.album)
        details.addStretch()
        details.addWidget(self.source)
        self.information.addLayout(details, 1)
        self.layout_root.addLayout(self.information, 1)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 1000)
        self.progress.setFixedHeight(7)
        self.layout_root.addWidget(self.progress)
        self.time_label = self.label('0:00 / 0:00')
        self.layout_root.addWidget(self.time_label)
        row = QHBoxLayout()
        self.previous = self.button('[ << ]', 'Previous')
        self.play = self.button('[ PLAY ]', 'PlayPause')
        self.next = self.button('[ >> ]', 'Next')
        for item in (self.previous, self.play, self.next):
            row.addWidget(item, 1)
        self.layout_root.addLayout(row)
        row = QHBoxLayout()
        self.loop = self.button('LOOP: OFF', 'Loop')
        self.shuffle = self.button('SHUFFLE: OFF', 'Shuffle')
        row.addWidget(self.loop, 1)
        row.addWidget(self.shuffle, 1)
        self.layout_root.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(self.label('COLOR'))
        self.colors = QComboBox()
        for name, value in COLORS.items():
            self.colors.addItem(name, value)
        self.colors.addItem('Custom RGB', None)
        self.colors.setCurrentIndex(max(0, self.colors.findData(self.accent)))
        self.colors.activated.connect(self.select_color)
        row.addWidget(self.colors, 1)
        self.sizes = QComboBox()
        self.sizes.addItems(['Size', 'Compact', 'Standard', 'Large'])
        self.sizes.activated.connect(self.select_size)
        row.addWidget(self.sizes)
        row.addWidget(QSizeGrip(self), 0, Qt.AlignBottom)
        self.layout_root.addLayout(row)
        self.status = self.label('Connecting to local media controls...')
        self.layout_root.addWidget(self.status)
        self.resize(max(320, min(900, self.settings.get('width', 430))),
                    max(335, min(900, self.settings.get('height', 350))))
        self.apply_theme()
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.poll)
        self.poll_timer.start(900)
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_progress)
        self.clock_timer.start(250)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self.save)
        self.poll()

    def label(self, text):
        item = QLabel(text)
        item.setTextFormat(Qt.PlainText)
        return item

    def button(self, text, action):
        item = QPushButton(text)
        item.clicked.connect(lambda: self.control(action))
        return item

    def pin(self):
        window = self.x.create_resource_object('window', int(self.winId()))
        root = self.x.screen().root
        mask = X.SubstructureRedirectMask | X.SubstructureNotifyMask
        root.send_event(protocol.event.ClientMessage(
            window=window, client_type=self.x.intern_atom('_NET_WM_DESKTOP'),
            data=(32, [0xffffffff, 2, 0, 0, 0])), event_mask=mask)
        root.send_event(protocol.event.ClientMessage(
            window=window, client_type=self.x.intern_atom('_NET_WM_STATE'),
            data=(32, [1, self.x.intern_atom('_NET_WM_STATE_ABOVE'), 0, 2, 0])), event_mask=mask)
        self.x.flush()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(100, self.pin)

    def poll(self, action=None):
        if self.busy:
            if action is not None:
                self.pending.append(action)
            return
        self.busy = True
        def work():
            client = None
            try:
                client = Mpris()
                if action:
                    client.control(*action)
                data = client.snapshot()
            except Exception as error:
                data = {'error': str(error).replace('\n', ' ')[:140]}
            finally:
                if client:
                    client.close()
            self.results.snapshot.emit(data)
        self.pool.submit(work)

    def control(self, action):
        if self.data.get('available'):
            self.poll((self.data['service'], action, dict(self.data)))

    def completed(self, data):
        self.busy = False
        if self.pending:
            action = self.pending.pop(0)
            QTimer.singleShot(0, lambda: self.poll(action))
        if 'error' in data:
            self.status.setText(data['error'])
            return
        self.data = data
        self.received = time.monotonic()
        available = data.get('available', False)
        for button, cap in ((self.previous, 'CanGoPrevious'), (self.next, 'CanGoNext'),
                            (self.play, 'CanControl')):
            button.setEnabled(available and data.get(cap, False))
        self.play.setEnabled(available and data.get('CanControl', False) and data.get(
            'CanPause' if data.get('playback') == 'Playing' else 'CanPlay', False))
        self.loop.setEnabled(available and data.get('CanControl') and data.get('loop_supported'))
        self.shuffle.setEnabled(available and data.get('CanControl') and data.get('shuffle_supported'))
        self.title.setText(data.get('title', 'Waiting for Spotify'))
        self.artist.setText(data.get('artist', ''))
        self.album.setText(data.get('album', ''))
        self.source.setText('PLAYER: ' + data.get('player', 'none'))
        for label in (self.title, self.artist, self.album):
            label.setToolTip(label.text())
        self.play.setText('[ PAUSE ]' if data.get('playback') == 'Playing' else '[ PLAY ]')
        self.loop.setText('LOOP: ' + {'None': 'OFF', 'Playlist': 'ALL', 'Track': 'ONE'}.get(data.get('loop'), 'OFF'))
        self.loop.setProperty('enabledMode', data.get('loop') in ('Playlist', 'Track'))
        self.shuffle.setText('SHUFFLE: ' + ('ON' if data.get('shuffle') else 'OFF'))
        self.shuffle.setProperty('enabledMode', bool(data.get('shuffle')))
        for button in (self.loop, self.shuffle):
            button.style().unpolish(button)
            button.style().polish(button)
        self.status.setText(data.get('status') or '[pinned] above windows / all desktops')
        self.update_progress()
        url = data.get('art', '')
        if url != self.cover_url:
            self.cover_url = url
            self.cover_pixmap = None
            self.art.clear()
            self.art.setText('[ NO COVER ]')
            if url:
                def fetch():
                    try:
                        result = (url, artwork(url), '')
                    except Exception as error:
                        result = (url, b'', str(error))
                    self.results.cover.emit(result)
                self.art_pool.submit(fetch)

    def cover_ready(self, result):
        url, data, error = result
        if url != self.cover_url:
            return
        if error:
            self.art.setText('[ NO COVER ]')
            self.art.setToolTip(error)
            return
        image = QImage.fromData(data)
        if image.isNull() or image.width() > 6000 or image.height() > 6000:
            self.art.setText('[ NO COVER ]')
            return
        self.cover_pixmap = QPixmap.fromImage(image)
        self.update_cover()

    def update_cover(self):
        side = max(72, min(240, int(self.width() * .28), max(72, self.height() - 230)))
        self.art.setFixedSize(side, side)
        if self.cover_pixmap:
            self.art.setPixmap(self.cover_pixmap.scaled(side - 2, side - 2, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def update_progress(self):
        total = self.data.get('length', 0)
        position = self.data.get('position', 0)
        if self.data.get('playback') == 'Playing':
            position += int((time.monotonic() - self.received) * 1_000_000)
        position = max(0, min(total, position))
        self.progress.setValue(round(position / total * 1000) if total else 0)
        self.time_label.setText(clock(position) + ' / ' + clock(total))

    def select_color(self, index):
        color = self.colors.itemData(index)
        if color is None:
            color, accepted = QInputDialog.getText(self, 'Media Deck color', 'RGB color (#RRGGBB):', text=self.accent)
            if not accepted:
                return
            if not valid_color(color):
                self.status.setText('Use a six digit RGB color such as #d40024.')
                return
        self.accent = color.lower()
        self.apply_theme()
        self.save()

    def apply_theme(self):
        base = QColor(self.accent)
        light = base.lighter(155).name()
        dark = base.darker(210).name()
        self.setStyleSheet(f'''
            QWidget {{ background:#0b0709; color:{light}; font-family:"Terminus (TTF)"; font-size:16px; }}
            QLabel {{ background:transparent; }}
            QLabel#heading {{ font-weight:bold; }}
            QLabel#title {{ color:{light}; font-size:19px; font-weight:bold; }}
            QLabel#cover {{ border:1px solid {self.accent}; border-radius:4px; background:#100b0e; }}
            QPushButton {{ color:#fff0f2; border:1px solid {light}; border-radius:6px; min-height:22px; padding:3px 6px;
                background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {light},stop:0.43 {self.accent},stop:0.48 {dark},stop:1 {self.accent}); }}
            QPushButton:hover {{ border:1px solid #ffffff; }}
            QPushButton:pressed {{ background:{dark}; }}
            QPushButton:disabled {{ color:#63585e; border-color:#463a41; background:#211b1e; }}
            QPushButton[enabledMode="true"] {{ border:2px solid {light}; }}
            QComboBox {{ background:{dark}; color:#ffeef2; border:1px solid {self.accent}; border-radius:4px; padding:3px; }}
            QComboBox QAbstractItemView {{ background:#170d13; color:{light}; selection-background-color:{dark}; }}
            QProgressBar {{ border:1px solid {dark}; border-radius:3px; background:#1b0b13; }}
            QProgressBar::chunk {{ background:{self.accent}; border-radius:2px; }}
            QLineEdit {{ background:#160b11; color:{light}; border:1px solid {self.accent}; padding:4px; }}
        ''')

    def select_size(self, index):
        sizes = {1: (350, 335), 2: (430, 350), 3: (620, 450)}
        if index in sizes:
            self.resize(*sizes[index])
            self.sizes.setCurrentIndex(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'art'):
            self.update_cover()
        if hasattr(self, 'save_timer'):
            self.save_timer.start(400)

    def save(self):
        try:
            CONFIG.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', dir=CONFIG.parent, delete=False) as handle:
                path = Path(handle.name)
                json.dump({'accent': self.accent, 'width': self.width(), 'height': self.height()}, handle)
            path.replace(CONFIG)
        except OSError:
            self.status.setText('Settings could not be saved.')

    def closeEvent(self, event):
        self.poll_timer.stop()
        self.clock_timer.stop()
        self.save()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.art_pool.shutdown(wait=False, cancel_futures=True)
        super().closeEvent(event)


def main():
    if "--version" in sys.argv:
        print("media-deck 0.1.0")
        return
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    directory = Path(runtime) if runtime else Path.home() / '.cache/media-deck/runtime'
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = directory.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise SystemExit('Media Deck requires a private runtime directory.')
    descriptor = os.open(directory / 'media-deck.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    lock = os.fdopen(descriptor, 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    app = QApplication(['media-deck'])
    widget = MediaDeck()
    area = app.primaryScreen().availableGeometry()
    widget.move(max(area.left(), area.right()-widget.width()-24), max(area.top(), area.bottom()-widget.height()-45))
    widget.show()
    app.exec()


if __name__ == '__main__':
    main()
