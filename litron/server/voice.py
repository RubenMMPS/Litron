import importlib.util
import io
import threading
from pathlib import Path

from ..voice import Voice, VoiceError

MAX_AUDIO_BYTES = 15 * 1024 * 1024


def packages_available():
    has_stt = importlib.util.find_spec("faster_whisper") is not None
    has_tts = importlib.util.find_spec("piper_tts") is not None or importlib.util.find_spec("piper") is not None
    return has_stt and has_tts


class VoiceService:
    def __init__(self, settings, base_dir, vault):
        self.settings = settings
        self.base_dir = Path(base_dir)
        self.vault = vault
        self.voice = None
        self.stt_lock = threading.Lock()
        self.tts_lock = threading.Lock()
        self.load_lock = threading.Lock()

    def available(self):
        return packages_available()

    def terms(self):
        return [note.split("/")[-1] for note in self.vault.list_notes() if note.startswith("proyectos/")]

    def engine(self):
        with self.load_lock:
            if self.voice is None:
                self.voice = Voice(self.settings, self.base_dir, terms=self.terms)
            return self.voice

    def transcribe(self, data):
        if not self.available():
            raise VoiceError("Faltan las librerías de voz. Instálalas con: pip install -r requirements-voice.txt")
        engine = self.engine()
        with self.stt_lock:
            return engine.listener.transcribe(io.BytesIO(data), engine.terms())

    def synthesize(self, text):
        if not self.available():
            raise VoiceError("Faltan las librerías de voz. Instálalas con: pip install -r requirements-voice.txt")
        engine = self.engine()
        with self.tts_lock:
            return engine.speaker.wav(text)
