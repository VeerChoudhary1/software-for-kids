
import os
import ctypes
import webbrowser

from urllib.parse import quote_plus


class MediaController:

    # Windows media key constants
    VK_MEDIA_NEXT_TRACK = 0xB0
    VK_MEDIA_PREV_TRACK = 0xB1
    VK_MEDIA_STOP = 0xB2
    VK_MEDIA_PLAY_PAUSE = 0xB3

    VK_VOLUME_MUTE = 0xAD
    VK_VOLUME_DOWN = 0xAE
    VK_VOLUME_UP = 0xAF

    KEYEVENTF_KEYUP = 0x0002

    def __init__(self):

        self.is_windows = os.name == "nt"

        if not self.is_windows:
            raise OSError(
                "MediaController currently supports Windows only."
            )

        self.user32 = ctypes.WinDLL("user32", use_last_error=True)

    def _press_media_key(self, key):

        try:

            self.user32.keybd_event(
                key, 0, 0, 0
            )

            self.user32.keybd_event(
                key, 0, self.KEYEVENTF_KEYUP, 0
            )

            return {
                "success": True,
                "message": "Media command sent successfully."
            }

        except Exception as error:

            print("Media key error:", repr(error))

            return {
                "success": False,
                "message": "Could not control media playback."
            }

    def play_pause(self):

        return self._press_media_key(
            self.VK_MEDIA_PLAY_PAUSE
        )

    def next_track(self):

        return self._press_media_key(
            self.VK_MEDIA_NEXT_TRACK
        )

    def previous_track(self):

        return self._press_media_key(
            self.VK_MEDIA_PREV_TRACK
        )

    def stop(self):

        return self._press_media_key(
            self.VK_MEDIA_STOP
        )

    def volume_up(self):

        return self._press_media_key(
            self.VK_VOLUME_UP
        )

    def volume_down(self):

        return self._press_media_key(
            self.VK_VOLUME_DOWN
        )

    def mute(self):

        return self._press_media_key(
            self.VK_VOLUME_MUTE
        )

    def search_song(self, song_query):

        song_query = str(song_query).strip()

        if not song_query:

            return {
                "success": False,
                "message": "Please tell me the song name."
            }

        try:

            search_url = (
                "https://music.youtube.com/search?q="
                + quote_plus(song_query)
            )

            opened = webbrowser.open_new_tab(search_url)

            if opened:

                return {
                    "success": True,
                    "message": (
                        f"I opened YouTube Music search results "
                        f"for {song_query}. Choose a song to play."
                    )
                }

            return {
                "success": False,
                "message": "I could not open YouTube Music."
            }

        except Exception as error:

            print("Song search error:", repr(error))

            return {
                "success": False,
                "message": "Something went wrong while searching for music."
            }

    def handle_action(self, action, song_query=""):

        action = str(action).lower().strip().replace("-", "_").replace(" ", "_")

        actions = {

            "play": self.play_pause,
            "pause": self.play_pause,
            "resume": self.play_pause,
            "play_pause": self.play_pause,

            "next": self.next_track,
            "next_track": self.next_track,

            "previous": self.previous_track,
            "previous_track": self.previous_track,
            "prev": self.previous_track,

            "stop": self.stop,

            "volume_up": self.volume_up,
            "increase_volume": self.volume_up,

            "volume_down": self.volume_down,
            "decrease_volume": self.volume_down,

            "mute": self.mute,
            "unmute": self.mute,
            "toggle_mute": self.mute
        }

        if action in {"search", "play_song", "search_song"}:

            return self.search_song(song_query)

        if action in actions:

            return actions[action]()

        return {
            "success": False,
            "message": "I don't recognize that media command."
        }
