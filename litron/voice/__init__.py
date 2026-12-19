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
    "beam_size": 5,
    "tts_length_scale": 1.0,
    "tts_speaker_id": None,
    "replacements": {"Litrón": "Litron"},
    "vocabulary": ["Litron", "array", "framework", "TypeScript", "Vue", "Nuxt", "API", "GitHub", "commit"],
}


class Voice:
    def __init__(self, settings, base_dir, terms=None):
        settings = {**DEFAULTS, **(settings or {})}
        self.terms = terms or (lambda: [])
        self.listener = Listener(
            settings["stt_model"], settings["language"], settings["beam_size"], settings["vocabulary"], settings["replacements"]
        )
        self.speaker = Speaker(
            settings["tts_voice"],
            Path(base_dir) / settings["voices_path"],
            settings["max_spoken_chars"],
            settings["tts_length_scale"],
            settings["tts_speaker_id"],
        )

    def load(self):
        self.speaker.load()
        self.listener.load()

    def listen(self, wait):
        return self.listener.listen(wait, self.terms())

    def speak(self, text):
        self.speaker.say(text)


__all__ = ["Voice", "VoiceError"]
