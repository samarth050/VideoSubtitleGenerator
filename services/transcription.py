import subprocess

import numpy as np
from faster_whisper import WhisperModel
from services.language_detection import dominant_language


class Transcriber:

    def __init__(
            self,
            model_name="small"):

        self.model = WhisperModel(
            model_name,
            device="cpu",
            compute_type="int8"
        )

    def detect_language(
            self,
            video_file,
            duration=None,
            language_callback=None):

        sample_length = min(30.0, duration or 30.0)
        media_duration = duration or sample_length
        starts = [
            0.0,
            max(0.0, (media_duration - sample_length) / 2),
            max(0.0, media_duration - sample_length),
        ]
        sample_codes = []

        for start in dict.fromkeys(starts):
            audio = self._extract_audio_sample(
                video_file,
                start,
                sample_length,
            )
            if audio.size == 0:
                continue

            language, _, _ = self.model.detect_language(
                audio=audio,
                vad_filter=True,
            )
            sample_codes.append(language)

            # Report the running vote to the UI. This result is independent
            # from the transcription pass below.
            dominant_language(sample_codes, language_callback)

        return dominant_language(sample_codes)

    @staticmethod
    def _extract_audio_sample(video_file, start, duration):
        """Decode one short mono 16 kHz sample without loading the full media."""

        command = [
            "ffmpeg",
            "-v", "error",
            "-ss", str(start),
            "-i", video_file,
            "-t", str(duration),
            "-vn",
            "-ac", "1",
            "-ar", "16000",
            "-f", "f32le",
            "pipe:1",
        ]
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
        )
        return np.frombuffer(result.stdout, dtype=np.float32)

    def transcribe(self, video_file):

        segments, info = self.model.transcribe(
            video_file,
            task="translate",
            beam_size=5
        )

        return segments, info
