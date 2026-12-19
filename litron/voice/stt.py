import os

from .base import INSTALL_HINT, VoiceError
from .text import apply_replacements

SAMPLE_RATE = 16000
MIN_SECONDS = 0.4
MAX_TERMS = 40
PROMPT = "Conversación en español con Litron, un asistente personal, sobre programación y proyectos. Términos: "


def record(wait):
    try:
        import numpy
        import sounddevice
    except ImportError as error:
        raise VoiceError(INSTALL_HINT) from error
    frames = []

    def collect(indata, count, timing, status):
        frames.append(indata.copy())

    try:
        with sounddevice.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=collect):
            wait()
    except sounddevice.PortAudioError as error:
        raise VoiceError(f"No pude abrir el micrófono: {error}") from error
    if not frames:
        return None
    audio = numpy.concatenate(frames)[:, 0]
    return audio if len(audio) >= MIN_SECONDS * SAMPLE_RATE else None


def unique_terms(*groups):
    seen, terms = set(), []
    for group in groups:
        for term in group or ():
            term = str(term).strip() if term is not None else ""
            if term and term.lower() not in seen:
                seen.add(term.lower())
                terms.append(term)
    return terms[:MAX_TERMS]


class Listener:
    def __init__(self, model="small", language="es", beam_size=5, vocabulary=None, replacements=None):
        self.model_name = model
        self.language = language
        self.beam_size = beam_size
        self.vocabulary = list(vocabulary or [])
        self.replacements = dict(replacements or {})
        self.model = None

    def load(self):
        if self.model is not None:
            return
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        try:
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise VoiceError(INSTALL_HINT) from error
        try:
            self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8", local_files_only=True)
        except Exception:
            self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8")

    def transcribe(self, audio, extra_terms=()):
        self.load()
        terms = unique_terms(extra_terms, self.vocabulary)
        segments, _ = self.model.transcribe(
            audio,
            language=self.language,
            beam_size=self.beam_size,
            vad_filter=True,
            initial_prompt=PROMPT + ", ".join(terms) + "." if terms else None,
            hotwords=" ".join(terms) or None,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        return apply_replacements(text, self.replacements)

    def listen(self, wait, extra_terms=()):
        audio = record(wait)
        return self.transcribe(audio, extra_terms) if audio is not None else ""
