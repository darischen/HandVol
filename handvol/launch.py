"""Launch apps un-elevated from an elevated HandVol.

HandVol runs from a scheduled task with RunLevel Highest, so any child it
spawns directly (os.startfile, subprocess.Popen) inherits the admin token.
Since its Nov 2026 update, Spotify's CEF refuses to start elevated and exits
with ``ContentMainInitialize failed with exit code 38``. Discord and VS Code
share the same Chromium base, so they launch this way too.

A freshly spawned explorer.exe hands the request to the already-running,
medium-integrity desktop shell and exits, so the target starts un-elevated.

explorer.exe cannot forward extra arguments to the target, so ``target`` must
be a URI (e.g. ``spotify:``) or a bare exe path.
"""
import subprocess


def launch_unelevated(target):
    """Open ``target`` through the desktop shell. Returns True if explorer.exe
    started, False on OSError."""
    try:
        subprocess.Popen(["explorer.exe", target], close_fds=True)
        return True
    except OSError:
        return False
