"""The demo must not send or load anything from outside its own folder."""
import re
from pathlib import Path

DEMO = Path("demo")


def test_demo_has_no_outside_requests():
    for f in [*DEMO.glob("*.html"), *DEMO.glob("*.js")]:
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"https?://|//cdn|fetch\(|XMLHttpRequest|sendBeacon|WebSocket", text), f.name


def test_files_used_by_the_demo_exist():
    page = (DEMO / "index.html").read_text(encoding="utf-8")
    for name in re.findall(r'src="([^"]+)"', page) + re.findall(r"url\(([^)]+)\)", page):
        assert (DEMO / name).exists(), name
