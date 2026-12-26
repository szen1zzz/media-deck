"""Local MPRIS playback control and album artwork, never audio downloads."""
from pathlib import Path
from urllib.parse import urlparse, unquote
from urllib.request import Request, build_opener, HTTPRedirectHandler
import dbus

PLAYER = 'org.mpris.MediaPlayer2.Player'
PROPS = 'org.freedesktop.DBus.Properties'
PATH = '/org/mpris/MediaPlayer2'
PREFIX = 'org.mpris.MediaPlayer2.'
LOOPS = ('None', 'Playlist', 'Track')


def next_loop(value):
    return LOOPS[(LOOPS.index(value) + 1) % len(LOOPS)] if value in LOOPS else 'None'


class Mpris:
    def __init__(self):
        # Every operation runs on a private connection in a single worker thread.
        self.bus = dbus.SessionBus(private=True)

    def close(self):
        self.bus.close()

    def choose(self):
        names = sorted(str(n) for n in self.bus.list_names() if str(n).startswith(PREFIX))
        if PREFIX + 'spotify' in names:
            return PREFIX + 'spotify'
        return names[0] if names else None

    def snapshot(self):
        name = self.choose()
        if not name:
            return {'available': False, 'status': 'Open Spotify or another MPRIS player.'}
        obj = self.bus.get_object(name, PATH)
        properties = dbus.Interface(obj, PROPS).GetAll(PLAYER, timeout=1.5)
        meta = properties.get('Metadata', {})
        return {
            'available': True, 'service': name, 'player': name[len(PREFIX):],
            'title': str(meta.get('xesam:title', 'No track selected')),
            'artist': ', '.join(str(v) for v in meta.get('xesam:artist', [])),
            'album': str(meta.get('xesam:album', '')),
            'art': str(meta.get('mpris:artUrl', '')),
            'length': int(meta.get('mpris:length', 0)),
            'position': int(properties.get('Position', 0)),
            'playback': str(properties.get('PlaybackStatus', 'Stopped')),
            'loop': str(properties.get('LoopStatus', 'None')),
            'shuffle': bool(properties.get('Shuffle', False)),
            'loop_supported': 'LoopStatus' in properties,
            'shuffle_supported': 'Shuffle' in properties,
            **{k: bool(properties.get(k, False)) for k in (
                'CanControl', 'CanPlay', 'CanPause', 'CanGoNext', 'CanGoPrevious')},
        }

    def control(self, service, action, state):
        if action not in ('Previous', 'PlayPause', 'Next', 'Loop', 'Shuffle'):
            raise ValueError('Unknown playback action.')
        if not service.startswith(PREFIX):
            raise ValueError('Invalid media player.')
        obj = self.bus.get_object(service, PATH)
        if action == 'Loop':
            dbus.Interface(obj, PROPS).Set(PLAYER, 'LoopStatus', dbus.String(next_loop(state.get('loop'))), timeout=1.5)
        elif action == 'Shuffle':
            dbus.Interface(obj, PROPS).Set(PLAYER, 'Shuffle', dbus.Boolean(not state.get('shuffle', False)), timeout=1.5)
        else:
            getattr(dbus.Interface(obj, PLAYER), action)(timeout=1.5)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def artwork(url):
    """Fetch cover images only; reject other protocols and oversized responses."""
    parsed = urlparse(url)
    limit = 5 * 1024 * 1024
    if parsed.scheme == 'file' and parsed.netloc in ('', 'localhost'):
        path = Path(unquote(parsed.path))
        if not path.is_file() or path.stat().st_size > limit:
            raise ValueError('Local artwork unavailable.')
        return path.read_bytes()
    host = (parsed.hostname or '').lower()
    if parsed.scheme != 'https' or not any(host == d or host.endswith('.' + d) for d in ('scdn.co', 'spotifycdn.com')):
        raise ValueError('Artwork is available for Spotify and local cover files.')
    request = Request(url, headers={'User-Agent': 'MediaDeckBeta/0.1'})
    with build_opener(NoRedirect()).open(request, timeout=5) as response:
        content = response.headers.get('Content-Type', '').split(';')[0]
        if content not in ('image/jpeg', 'image/png', 'image/webp'):
            raise ValueError('The cover response was not a supported image.')
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Cover image exceeds the size limit.')
    return data
