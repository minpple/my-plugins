"""Open a URL in the person's default browser. macOS: the plain `open` command. Elsewhere: webbrowser."""
import subprocess
import sys
import webbrowser


def open_url(url, run=subprocess.run, platform=None, web_open=None) -> bool:
    """True when a browser was asked to open `url`. Never raises: opening must not stop my-agent."""
    try:
        if (platform or sys.platform) != 'darwin':
            return bool((web_open or webbrowser.open)(url))
        r = run(['open', url], check=False, timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return r.returncode == 0
    except Exception:
        return False
