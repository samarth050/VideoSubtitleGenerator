import logging
import os
import platform
import socket
import subprocess
import sys

from datetime import datetime

class AppLogger:

    _logger = None

    @classmethod
    def log_system_information(
            cls,
            logger):

        logger.info("")
        logger.info("=" * 70)
        logger.info("Video Subtitle Generator")
        logger.info("=" * 70)

        logger.info(
            "Log Created : %s",
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        )

        logger.info(
            "Computer : %s",
            socket.gethostname()
        )

        logger.info(
            "Operating System : %s %s",
            platform.system(),
            platform.release()
        )

        logger.info(
            "Architecture : %s",
            platform.machine()
        )

        logger.info(
            "Processor : %s",
            platform.processor()
        )

        logger.info(
            "Python Version : %s",
            platform.python_version()
        )

        #
        # Faster Whisper
        #

        try:

            import faster_whisper

            logger.info(
                "Faster Whisper : %s",
                getattr(
                    faster_whisper,
                    "__version__",
                    "Unknown"
                )
            )

        except Exception as ex:

            logger.warning(
                "Unable to determine Faster Whisper version : %s",
                ex
            )

        #
        # Torch / CUDA
        #

        try:

            import torch

            logger.info(
                "Torch Version : %s",
                torch.__version__
            )

            logger.info(
                "CUDA Available : %s",
                torch.cuda.is_available()
            )

            if torch.cuda.is_available():

                logger.info(
                    "CUDA Version : %s",
                    torch.version.cuda
                )

                logger.info(
                    "GPU : %s",
                    torch.cuda.get_device_name(0)
                )

        except Exception as ex:

            logger.warning(
                "Unable to determine CUDA information : %s",
                ex
            )

        #
        # FFmpeg
        #

        try:

            result = subprocess.run(

                [
                    "ffmpeg",
                    "-version"
                ],

                capture_output=True,

                text=True,

                timeout=5

            )

            if result.returncode == 0:

                logger.info(
                    "FFmpeg : %s",
                    result.stdout.splitlines()[0]
                )

            else:

                logger.warning(
                    "Unable to determine FFmpeg version."
                )

        except Exception as ex:

            logger.warning(
                "Unable to execute FFmpeg : %s",
                ex
            )

        logger.info("=" * 70)
        logger.info("")

    @classmethod
    def get_logger(cls):

        if cls._logger is not None:

            return cls._logger

        os.makedirs(
            "Logs",
            exist_ok=True
        )

        filename = datetime.now().strftime(
            "Logs/Transcription_%Y%m%d_%H%M%S.log"
        )

        logger = logging.getLogger(
            filename
        )

        logger.setLevel(
            logging.INFO
        )

        formatter = logging.Formatter(

            "%(asctime)s | %(levelname)-8s | %(message)s"

        )

        file_handler = logging.FileHandler(

            filename,

            encoding="utf-8"

        )

        file_handler.setFormatter(
            formatter
        )

        logger.addHandler(
            file_handler
        )
        cls.log_system_information(
            logger
        )
        cls._logger = logger

        return logger