import subprocess
import json
import os
import shutil
import logging


class VideoValidator:

    logger = logging.getLogger(__name__)

    @staticmethod
    def get_media_info(video_file, logger=None):

        logger = logger or VideoValidator.logger

        cmd = [
            "ffprobe",
            "-v", "error",
            "-print_format", "json",
            "-show_streams",
            "-show_format",
            video_file
        ]

        logger.info("Running media probe: executable=%r file=%r", shutil.which("ffprobe"), video_file)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        stdout = result.stdout or ""
        stderr = result.stderr or ""
        logger.info(
            "Media probe exit code=%d stdout_length=%d stderr=%r",
            result.returncode,
            len(stdout),
            stderr.strip(),
        )

        if result.returncode != 0:
            details = stderr.strip() or "ffprobe returned no diagnostic output."
            raise RuntimeError(f"ffprobe failed with exit code {result.returncode}: {details}")

        if not stdout.strip():
            raise RuntimeError("ffprobe returned no media information.")

        return json.loads(stdout)

    @staticmethod
    def validate(video_file, logger=None):

        logger = logger or VideoValidator.logger
        logger.info("Starting video validation: file=%r exists=%s", video_file, os.path.isfile(video_file))

        try:

            media_info = (
                VideoValidator.get_media_info(video_file, logger)
            )

            streams = media_info.get(
                "streams",
                []
            )

            video_streams = [
                s for s in streams
                if s.get("codec_type") == "video"
            ]

            audio_streams = [
                s for s in streams
                if s.get("codec_type") == "audio"
            ]

            if len(audio_streams) == 0:
                return (
                    False,
                    "No audio stream found."
                )

            ok, error = (
                VideoValidator.test_audio_decode(
                    video_file, logger
                )
            )

            if not ok:

                return (
                    False,
                    "Audio stream appears damaged "
                    "or cannot be decoded."
                )

            return (
                True,
                f"Video OK. "
                f"Found {len(audio_streams)} audio stream(s)."
            )

        except Exception as ex:

            logger.exception("Video validation raised an exception for %r", video_file)

            return (
                False,
                f"Validation failed:\n{str(ex)}"
            )

    @staticmethod
    def test_audio_decode(video_file, logger=None):

        logger = logger or VideoValidator.logger

        cmd = [
            "ffmpeg",
            "-v", "error",
            "-i", video_file,
            "-t", "5",
            "-vn",
            "-f", "null",
            "-"
        ]

        logger.info("Running audio decode check: executable=%r file=%r", shutil.which("ffmpeg"), video_file)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        logger.info("Audio decode exit code=%d stderr=%r", result.returncode, result.stderr.strip())

        return (
            result.returncode == 0,
            result.stderr
        )
    
    @staticmethod
    def get_duration(video_file, logger=None):

        media_info = (
            VideoValidator.get_media_info(video_file, logger)
        )

        duration = float(
            media_info["format"]["duration"]
        )

        return duration   

    @staticmethod
    def format_duration(seconds):

        hours = int(seconds // 3600)

        minutes = int(
            (seconds % 3600) // 60
        )

        seconds = int(seconds % 60)

        return (
            f"{hours:02}:"
            f"{minutes:02}:"
            f"{seconds:02}"
        )

    @staticmethod
    def estimate_processing_time(
            duration_seconds,
            model_name="base"):

        duration_minutes = (
            duration_seconds / 60
        )

        factors = {
            "tiny": 0.10,
            "base": 0.25,
            "small": 0.40,
            "medium": 0.70,
            "large-v3": 1.20
        }

        factor = factors.get(
            model_name,
            0.25
        )

        estimate = (
            duration_minutes * factor
        )

        low = int(estimate * 0.8)
        high = int(estimate * 1.2)

        return (
            low,
            high
        )
