import os
import sys
import tempfile
import tkinter as tk
from tkinter import messagebox

from gui.main_window import MainWindow



def acquire_instance_lock():
    """Keep a process-wide Windows lock so only one GUI instance can run."""

    lock_path = os.path.join(
        tempfile.gettempdir(),
        "video_subtitle_generator.lock",
    )
    lock_file = open(lock_path, "a+b")
    lock_file.seek(0)
    if not lock_file.read(1):
        lock_file.seek(0)
        lock_file.write(b"\0")
        lock_file.flush()
    lock_file.seek(0)
    if os.name == "nt":
        import msvcrt

        try:
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            lock_file.close()
            return None
    else:
        import fcntl

        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lock_file.close()
            return None

    return lock_file


instance_lock = acquire_instance_lock()
if instance_lock is None:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Already running",
        "Video Subtitle Generator is already running.",
    )
    root.destroy()
    sys.exit(0)

root = tk.Tk()

app = MainWindow(root)

root.mainloop()
