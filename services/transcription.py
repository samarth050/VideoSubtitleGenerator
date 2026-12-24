import subprocess

import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.vad import get_speech_timestamps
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

        media_duration = duration or 0.0
        sample_length = min(20.0, media_duration or 20.0)

        if media_duration > 30 * 60:
            # For long videos, use the requested dialogue-focused locations:
            # 1:30 from the start, the middle, and 5:00 before the end.
            starts = [
                90.0,
                (media_duration - sample_length) / 2,
                media_duration - 300.0,
            ]
        else:
            # For shorter videos, scan distributed overlapping windows so at
            # least one window is likely to contain human speech.
            max_start = max(0.0, media_duration - sample_length)
            starts = [
                max_start * fraction
                for fraction in (0.0, 0.25, 0.5, 0.75, 1.0)
            ]

        sample_codes = []

        for start in dict.fromkeys(starts):
            start = max(0.0, min(start, max(0.0, media_duration - sample_length)))
            audio = self._extract_audio_sample(
                video_file,
                start,
                sample_length,
            )
            if audio.size == 0:
                continue

            speech_chunks = get_speech_timestamps(
                audio,
                sampling_rate=16000,
            )
            if not speech_chunks:
                continue

            speech_audio = np.concatenate([
                audio[chunk["start"]:chunk["end"]]
                for chunk in speech_chunks
            ])
            if speech_audio.size == 0:
                continue

            language, _, _ = self.model.detect_language(
                audio=speech_audio,
                vad_filter=False,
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
