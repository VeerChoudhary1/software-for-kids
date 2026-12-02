
import sys
from pathlib import Path

import webview

from backend.assistant_api import AssistantAPI


# Support both normal Python execution and PyInstaller EXE.
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent


HTML_FILE = BASE_DIR / "frontend" / "index.html"


def main():

    if not HTML_FILE.exists():
        raise FileNotFoundError(
            f"Frontend file not found: {HTML_FILE}"
        )

    api = AssistantAPI()

    webview.create_window(
        title="EchoMind - Kids AI Assistant",
        url=HTML_FILE.as_uri(),
        js_api=api,
        width=1200,
        height=800,
        min_size=(900, 600),
        background_color="#10172A",
        text_select=True
    )

    # Disable developer tools in packaged application.
    webview.start(
        debug=not getattr(sys, "frozen", False)
    )


if __name__ == "__main__":
    main()
