from .base import INSTALL_HINT, VoiceError

SAMPLE_RATE = 16000
MIN_SECONDS = 0.4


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


class Listener:
    def __init__(self, model="small", language="es"):
        self.model_name = model
        self.language = language
        self.model = None

    def load(self):
        if self.model is not None:
            return
        try:
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise VoiceError(INSTALL_HINT) from error
        self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8")

    def transcribe(self, audio):
        self.load()
        segments, _ = self.model.transcribe(audio, language=self.language, beam_size=1, vad_filter=True)
        return " ".join(segment.text.strip() for segment in segments).strip()

    def listen(self, wait):
        audio = record(wait)
        return self.transcribe(audio) if audio is not None else ""
