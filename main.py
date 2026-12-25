import os
import sys
import tempfile
import tkinter as tk


def acquire_instance_lock():
    """Acquire a process-wide lock and return its handle.

    Windows uses a named mutex so a second launch can be rejected before
    Tkinter initializes another application window.  The file-lock fallback
    keeps the same behavior on platforms that do not provide that mutex API.
    """

    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        mutex = kernel32.CreateMutexW(None, False, "Local\\VideoSubtitleGenerator")

        if not mutex:
            raise ctypes.WinError(ctypes.get_last_error())

        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(mutex)
            return None

        return mutex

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
    import fcntl

    try:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock_file.close()
        return None

    return lock_file


instance_lock = acquire_instance_lock()
if instance_lock is None:
    # Exit quietly.  Creating a second Tk root just to show an error dialog
    # can itself fail during a launch from a shortcut or packaged executable.
    sys.exit(0)

from gui.main_window import MainWindow


root = tk.Tk()

app = MainWindow(root)

root.mainloop()
