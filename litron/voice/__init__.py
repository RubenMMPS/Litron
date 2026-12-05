from pathlib import Path

from .base import VoiceError
from .stt import Listener
from .tts import Speaker

DEFAULTS = {
    "stt_model": "small",
    "language": "es",
    "tts_voice": "es_ES-davefx-medium",
    "voices_path": "voices",
    "max_spoken_chars": 700,
}


class Voice:
    def __init__(self, settings, base_dir):
        settings = {**DEFAULTS, **(settings or {})}
        self.listener = Listener(settings["stt_model"], settings["language"])
        self.speaker = Speaker(
            settings["tts_voice"], Path(base_dir) / settings["voices_path"], settings["max_spoken_chars"]
        )

    def load(self):
        self.speaker.load()
        self.listener.load()

    def listen(self, wait):
        return self.listener.listen(wait)

    def speak(self, text):
        self.speaker.say(text)


__all__ = ["Voice", "VoiceError"]
