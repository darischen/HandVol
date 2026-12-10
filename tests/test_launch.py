"""Tests for un-elevated app launching. Never launches real apps."""
from unittest import mock

import handvol.discord as discord
import handvol.launch as launch
import handvol.spotify as spotify
import handvol.vscode as vscode

HANDLER_CMD = r'"C:\Users\x\AppData\Local\Discord\app-1.0.9271\Discord.exe" --url -- "%1"'
HANDLER_EXE = r"C:\Users\x\AppData\Local\Discord\app-1.0.9271\Discord.exe"


# launch_unelevated

def test_launch_unelevated_uses_explorer():
    with mock.patch("handvol.launch.subprocess.Popen") as popen:
        assert launch.launch_unelevated("spotify:") is True
    popen.assert_called_once_with(["explorer.exe", "spotify:"], close_fds=True)


def test_launch_unelevated_returns_false_on_oserror():
    with mock.patch("handvol.launch.subprocess.Popen", side_effect=OSError):
        assert launch.launch_unelevated("spotify:") is False


# spotify

def test_spotify_launches_unelevated_when_not_running():
    with mock.patch("handvol.spotify._find_spotify_hwnd", return_value=None), \
         mock.patch("handvol.spotify.launch_unelevated", return_value=True) as lu:
        assert spotify.focus_or_launch() == "launched"
    lu.assert_called_once_with("spotify:")


def test_spotify_launch_failure_returns_failed():
    with mock.patch("handvol.spotify._find_spotify_hwnd", return_value=None), \
         mock.patch("handvol.spotify.launch_unelevated", return_value=False):
        assert spotify.focus_or_launch() == "failed"


# vscode

def test_vscode_launches_exe_unelevated_when_not_running():
    exe = r"C:\Programs\Microsoft VS Code\Code.exe"
    with mock.patch("handvol.vscode._find_vscode_hwnd", return_value=None), \
         mock.patch("handvol.vscode._vscode_exe_path", return_value=exe), \
         mock.patch("handvol.vscode.launch_unelevated", return_value=True) as lu:
        assert vscode.focus_or_launch() == "launched"
    lu.assert_called_once_with(exe)


def test_vscode_no_exe_returns_failed():
    with mock.patch("handvol.vscode._find_vscode_hwnd", return_value=None), \
         mock.patch("handvol.vscode._vscode_exe_path", return_value=None), \
         mock.patch("handvol.vscode.launch_unelevated") as lu:
        assert vscode.focus_or_launch() == "failed"
    lu.assert_not_called()


# discord

def test_discord_uses_uri_when_handler_exists():
    with mock.patch("handvol.discord._find_discord_hwnd", return_value=None), \
         mock.patch("handvol.discord._discord_uri_handler_exe", return_value=HANDLER_EXE), \
         mock.patch("handvol.discord.launch_unelevated", return_value=True) as lu, \
         mock.patch("handvol.discord.subprocess.Popen") as popen:
        assert discord.focus_or_launch() == "launched"
    lu.assert_called_once_with("discord:")
    popen.assert_not_called()


def test_discord_falls_back_to_updater_without_handler():
    with mock.patch("handvol.discord._find_discord_hwnd", return_value=None), \
         mock.patch("handvol.discord._discord_uri_handler_exe", return_value=None), \
         mock.patch("handvol.discord._discord_updater_path",
                    return_value=(r"C:\x\Update.exe", "Discord.exe")), \
         mock.patch("handvol.discord.launch_unelevated") as lu, \
         mock.patch("handvol.discord.subprocess.Popen") as popen:
        assert discord.focus_or_launch() == "launched"
    lu.assert_not_called()
    popen.assert_called_once_with(
        [r"C:\x\Update.exe", "--processStart", "Discord.exe"], close_fds=True
    )


def _mock_winreg(value=None, error=None):
    open_key = mock.MagicMock()
    if error is not None:
        open_key.side_effect = error
    query = mock.MagicMock(return_value=(value, 1))
    return (
        mock.patch("handvol.discord.winreg.OpenKey", open_key),
        mock.patch("handvol.discord.winreg.QueryValueEx", query),
    )


def test_handler_exe_parsed_when_exists():
    p_open, p_query = _mock_winreg(HANDLER_CMD)
    with p_open, p_query, \
         mock.patch("handvol.discord.os.path.exists", return_value=True) as exists:
        assert discord._discord_uri_handler_exe() == HANDLER_EXE
    exists.assert_called_once_with(HANDLER_EXE)


def test_handler_exe_none_when_missing_on_disk():
    p_open, p_query = _mock_winreg(HANDLER_CMD)
    with p_open, p_query, \
         mock.patch("handvol.discord.os.path.exists", return_value=False):
        assert discord._discord_uri_handler_exe() is None


def test_handler_exe_none_on_registry_error():
    p_open, p_query = _mock_winreg(error=OSError)
    with p_open, p_query:
        assert discord._discord_uri_handler_exe() is None
