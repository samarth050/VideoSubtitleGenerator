import os
import sys


if getattr(sys, "frozen", False):
    os.environ["PATH"] = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")
    if hasattr(sys, "_MEIPASS"):
        os.environ["PATH"] = sys._MEIPASS + os.pathsep + os.environ["PATH"]
