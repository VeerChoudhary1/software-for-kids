

import os
import re
import json
import subprocess
from pathlib import Path

import psutil

try:
    import win32gui
    import win32con
    import win32process
except ImportError:
    win32gui = None
    win32con = None
    win32process = None


class WindowsAppAutomation:

    # Known alternative names for common applications.
    
    APP_ALIASES = {
        "calculator": [
            "calc",
            "windows calculator",
            "plus minus",
            "plus-minus app",
            "maths app",
            "math app",
            "calculation app",
            "solve sums",
            "do maths"
        ],

        "notepad": [
            "windows notepad",
            "text editor",
            "writing app",
            "typing app",
            "write something"
        ],

        "google chrome": [
            "chrome",
            "google browser",
            "internet browser",
            "web browser",
            "open internet",
            "browse internet"
        ],

        "microsoft edge": [
            "edge",
            "microsoft browser"
        ],

        "visual studio code": [
            "vs code",
            "vscode",
            "code editor"
        ],

        "paint": [
            "mspaint",
            "microsoft paint",
            "drawing app",
            "painting app",
            "draw something",
            "make a drawing"
        ],

        "file explorer": [
            "explorer",
            "windows explorer",
            "my files",
            "file manager",
            "folders"
        ],

        "windows media player": [
            "media player",
            "music player",
            "music app",
            "play music",
            "play songs",
            "listen to music",
            "listen to songs",
            "song player",
            "audio player",
            "gaane chalao",
            "gaane sunao"
        ],

        "photos": [
            "photo app",
            "pictures",
            "my pictures",
            "photo viewer",
            "image viewer",
            "show my photos"
        ]
    }


    def __init__(self):

        self.app_catalog = {}

        self.blocked_executables = {
            "cmd.exe",
            "powershell.exe",
            "pwsh.exe",
            "regedit.exe",
            "regedt32.exe",
            "taskmgr.exe",
        }

        self.refresh_app_catalog()

    @staticmethod
    def normalize(text):

        text = str(text).lower()
        text = re.sub(r"[^a-z0-9 ]", " ", text)

        return " ".join(text.split())

    def add_application(self, name, app_id=None, shortcut=None,
                        executable=None):

        normalized = self.normalize(name)

        if not normalized:
            return

        # Prefer registered Windows app entries over shortcuts.
        existing = self.app_catalog.get(normalized)

        if existing is None or app_id:

            self.app_catalog[normalized] = {
                "name": name,
                "app_id": app_id,
                "shortcut": shortcut,
                "executable": executable,
            }

    def discover_windows_apps(self):

        # Fixed PowerShell command. User/LLM input is never inserted here.
        command = (
            "Get-StartApps | "
            "Select-Object Name, AppID | "
            "ConvertTo-Json -Compress"
        )

        try:

            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    command,
                ],
                capture_output=True,
                text=True,
                timeout=20,
                check=True,
                creationflags=getattr(
                    subprocess,
                    "CREATE_NO_WINDOW",
                    0
                ),
            )

            output = result.stdout.strip()

            if not output:
                return

            applications = json.loads(output)

            # PowerShell returns an object instead of a list
            # when there is only one result.
            if isinstance(applications, dict):
                applications = [applications]

            for item in applications:

                name = item.get("Name")
                app_id = item.get("AppID")

                if name and app_id:
                    self.add_application(
                        name=name,
                        app_id=app_id
                    )

        except Exception as error:

            print(
                "Windows application discovery warning:",
                repr(error)
            )

    def discover_shortcuts(self):

        locations = []

        appdata = os.getenv("APPDATA")
        programdata = os.getenv("PROGRAMDATA")

        if appdata:
            locations.append(
                Path(appdata)
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
            )

        if programdata:
            locations.append(
                Path(programdata)
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
            )

        for location in locations:

            if not location.exists():
                continue

            for shortcut in location.rglob("*.lnk"):

                try:

                    name = shortcut.stem.strip()

                    if not name:
                        continue

                    if self.normalize(name) in {
                        "uninstall",
                        "readme",
                        "help",
                    }:
                        continue

                    self.add_application(
                        name=name,
                        shortcut=shortcut
                    )

                except Exception as error:

                    print(
                        "Shortcut discovery warning:",
                        repr(error)
                    )

    def refresh_app_catalog(self):

        self.app_catalog.clear()

        self.discover_windows_apps()
        self.discover_shortcuts()

        print(
            "Discovered applications:",
            len(self.app_catalog)
        )

        return len(self.app_catalog)

    def find_application(self, requested_name):

        requested = self.normalize(requested_name)

        if not requested:
            return None

        # 1. Exact application-name match.
        if requested in self.app_catalog:
            return self.app_catalog[requested]

        # 2. Explicit aliases only.
        for official_name, aliases in self.APP_ALIASES.items():

            all_names = [official_name] + aliases

            if requested in [
                self.normalize(name)
                for name in all_names
            ]:

                if official_name in self.app_catalog:
                    return self.app_catalog[official_name]

                for name in all_names:

                    normalized = self.normalize(name)

                    if normalized in self.app_catalog:
                        return self.app_catalog[normalized]

        # 3. Safe partial matching.
        matches = []

        for name, app in self.app_catalog.items():

            if len(requested) >= 4 and (
                requested in name or name in requested
            ):
                matches.append(app)

        # Never automatically choose between multiple matches.
        if len(matches) == 1:
            return matches[0]

        # No weak fuzzy match. Unknown/ambiguous names are rejected.
        return None

    def open_application(self, requested_name):

        app = self.find_application(requested_name)

        if app is None:

            return {
                "success": False,
                "message": (
                    f"I could not confidently identify "
                    f"{requested_name}. Please tell me the "
                    "exact application name."
                ),
            }

        executable = app.get("executable")

        if executable in self.blocked_executables:

            return {
                "success": False,
                "message": "I cannot launch this system administration application.",
            }

        try:

            # Registered Windows / Microsoft Store application.
            if app.get("app_id"):

                subprocess.Popen(
                    [
                        "explorer.exe",
                        "shell:AppsFolder\\" + app["app_id"],
                    ]
                )

            # Traditional Start Menu shortcut.
            elif app.get("shortcut"):

                os.startfile(str(app["shortcut"]))

            else:

                return {
                    "success": False,
                    "message": "This application has no supported launch entry.",
                }

            return {
                "success": True,
                "message": f"Opening {app['name']} for you.",
            }

        except Exception as error:

            print("Application launch error:", repr(error))

            return {
                "success": False,
                "message": f"Windows could not open {app['name']}.",
            }

    def close_application(self, requested_name):

        if win32gui is None:

            return {
                "success": False,
                "message": "Windows window-control support is not installed.",
            }

        app = self.find_application(requested_name)

        if app is None:

            return {
                "success": False,
                "message": f"I could not identify {requested_name}.",
            }

        matching_windows = []

        expected_name = self.normalize(app["name"])

        executable = app.get("executable")

        def inspect_window(hwnd, _):

            try:

                if not win32gui.IsWindowVisible(hwnd):
                    return

                title = win32gui.GetWindowText(hwnd)

                if not title.strip():
                    return

                _, process_id = (
                    win32process.GetWindowThreadProcessId(hwnd)
                )

                process_name = ""

                try:
                    process_name = (
                        psutil.Process(process_id).name().lower()
                    )
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    return

                title_match = (
                    expected_name in self.normalize(title)
                )

                process_match = (
                    executable is not None
                    and process_name == executable.lower()
                )

                if title_match or process_match:
                    matching_windows.append(hwnd)

            except Exception:
                pass

        try:

            win32gui.EnumWindows(inspect_window, None)

            if not matching_windows:

                return {
                    "success": False,
                    "message": f"I could not find an open window for {app['name']}.",
                }

            for hwnd in matching_windows:

                win32gui.PostMessage(
                    hwnd,
                    win32con.WM_CLOSE,
                    0,
                    0
                )

            return {
                "success": True,
                "message": (
                    f"I sent a normal close request to {app['name']}. "
                    "Save any unsaved work if Windows asks you to."
                ),
            }

        except Exception as error:

            print("Application close error:", repr(error))

            return {
                "success": False,
                "message": f"I could not close {app['name']}.",
            }

    def list_applications(self):

        self.refresh_app_catalog()

        return sorted(
            app["name"]
            for app in self.app_catalog.values()
        )
