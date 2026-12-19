from .base import INSTALL_HINT, VoiceError
from .text import speakable


def load_voice_class():
    try:
        from piper_tts import PiperVoice
    except ImportError:
        try:
            from piper import PiperVoice
        except ImportError as error:
            raise VoiceError(INSTALL_HINT) from error
    return PiperVoice


def load_config_class():
    try:
        from piper_tts import SynthesisConfig
    except ImportError:
        try:
            from piper import SynthesisConfig
        except ImportError as error:
            raise VoiceError(INSTALL_HINT) from error
    return SynthesisConfig


class Speaker:
    def __init__(self, voice_name, folder, limit=700, length_scale=1.0, speaker_id=None):
        self.voice_name = voice_name
        self.folder = folder
        self.limit = limit
        self.length_scale = length_scale
        self.speaker_id = speaker_id
        self.voice = None
        self.synthesis = None

    def load(self):
        if self.voice is not None:
            return
        model = self.folder / f"{self.voice_name}.onnx"
        if not model.is_file():
            raise VoiceError(
                f"Falta la voz {self.voice_name}. Descárgala con: "
                f"python -m piper_tts.download_voices {self.voice_name} --download-dir {self.folder}"
            )
        self.voice = load_voice_class().load(model)
        self.synthesis = load_config_class()(length_scale=self.length_scale, speaker_id=self.speaker_id)

    def wav(self, text):
        self.load()
        clean = speakable(text, self.limit)
        if not clean:
            return None
        try:
            import io
            import wave

            import numpy
        except ImportError as error:
            raise VoiceError(INSTALL_HINT) from error
        parts, rate = [], None
        for chunk in self.voice.synthesize(clean, self.synthesis):
            parts.append(chunk.audio_float_array)
            rate = chunk.sample_rate
        if not parts:
            return None
        samples = (numpy.clip(numpy.concatenate(parts), -1.0, 1.0) * 32767).astype(numpy.int16)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(rate)
            file.writeframes(samples.tobytes())
        return buffer.getvalue()

    def say(self, text):
        self.load()
        try:
            import sounddevice
        except ImportError as error:
            raise VoiceError(INSTALL_HINT) from error
        clean = speakable(text, self.limit)
        if not clean:
            return
        try:
            for chunk in self.voice.synthesize(clean, self.synthesis):
                sounddevice.wait()
                sounddevice.play(chunk.audio_float_array, chunk.sample_rate)
            sounddevice.wait()
        except KeyboardInterrupt:
            sounddevice.stop()
        except sounddevice.PortAudioError as error:
            raise VoiceError(f"No pude reproducir el audio: {error}") from error
