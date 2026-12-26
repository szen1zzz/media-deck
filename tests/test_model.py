import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "media_deck"))
import unittest
from unittest.mock import Mock, patch
from model import Mpris, next_loop, artwork, PLAYER


class MediaTests(unittest.TestCase):
    def test_loop_cycles_all_track_off(self):
        self.assertEqual(next_loop('None'), 'Playlist')
        self.assertEqual(next_loop('Playlist'), 'Track')
        self.assertEqual(next_loop('Track'), 'None')

    def test_loop_and_shuffle_write_mpris_properties(self):
        client = Mpris.__new__(Mpris)
        client.bus = Mock()
        interface = Mock()
        with patch('model.dbus.Interface', return_value=interface):
            client.control('org.mpris.MediaPlayer2.spotify', 'Loop', {'loop': 'Playlist'})
            self.assertEqual(interface.Set.call_args.args[:2], (PLAYER, 'LoopStatus'))
            self.assertEqual(str(interface.Set.call_args.args[2]), 'Track')
            client.control('org.mpris.MediaPlayer2.spotify', 'Shuffle', {'shuffle': True})
            self.assertEqual(interface.Set.call_args.args[:2], (PLAYER, 'Shuffle'))
            self.assertFalse(interface.Set.call_args.args[2])

    def test_transport_routes_to_the_selected_player(self):
        client = Mpris.__new__(Mpris)
        client.bus = Mock()
        interface = Mock()
        with patch('model.dbus.Interface', return_value=interface):
            for action in ('Previous', 'PlayPause', 'Next'):
                client.control('org.mpris.MediaPlayer2.spotify', action, {})
                getattr(interface, action).assert_called_once_with(timeout=1.5)
        with self.assertRaises(ValueError):
            client.control('other.service', 'Next', {})

    def test_cover_fetch_rejects_audio_and_unknown_endpoints(self):
        for url in ('http://i.scdn.co/image/test', 'https://example.com/song.mp3', 'file://remote/etc/passwd'):
            with self.assertRaises(ValueError):
                artwork(url)


if __name__ == '__main__':
    unittest.main()
