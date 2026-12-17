"""Records the per-feature tutorial videos (scripts/tour_videos/README.md).

Not a check: it runs only when TOUR_VIDEO_DIR names a folder holding the
voiceovers (<video>_<lang>.mp3). For each one it opens the page as a staff
member on a phone (390x844, the test reference database: synthetic people and
data only), lets the intro play over the page, starts the page's tour and moves
to each next step when its narration line starts (scripts/tour_videos/timings.json).
It writes <video>_<lang>.webm and <video>_<lang>.offset (seconds of loading
before the page showed) beside the voiceovers; scripts/tour_videos/build.py
then adds the voice and captions.
"""
import json
import os
import shutil
import time
from pathlib import Path

import pytest

from tests.test_document_guidance_browser import browser  # noqa: F401

OUT = os.environ.get("TOUR_VIDEO_DIR")
HERE = Path(__file__).resolve().parents[1] / "scripts" / "tour_videos"
pytestmark = pytest.mark.skipif(not OUT, reason="Records tutorial videos only when TOUR_VIDEO_DIR is set")


def _jobs():
    if not OUT:
        return []
    narration = json.loads((HERE / "narration.json").read_text())["videos"]
    return [(video, lang) for video in narration for lang in ("en", "fil")
            if (Path(OUT) / f"{video}_{lang}.mp3").exists()]


@pytest.mark.parametrize("video,lang", _jobs())
def test_record(browser, viewer, video, lang, tmp_path):  # noqa: F811
    narration = json.loads((HERE / "narration.json").read_text())["videos"][video]
    starts = json.loads((HERE / "timings.json").read_text())[video][lang]
    lines = narration[lang]
    assert len(starts) == len(lines)
    import subprocess
    # The tour card speaks the video's language (Help Center: "Mga tour sa Filipino").
    viewer.get("/help/language", params={"to": lang, "next": "/"})
    audio = Path(OUT) / f"{video}_{lang}.mp3"
    total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", str(audio)]).decode())

    # The same local server the tour tests use, with video recording on.
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    from urllib.parse import urlsplit

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def handle_request(self):
            if self.command == "POST":
                raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                response = viewer.post(self.path, content=raw, follow_redirects=False,
                                       headers={"Content-Type": self.headers.get("Content-Type", "")})
            else:
                response = viewer.get(self.path, follow_redirects=False)
            self.send_response(response.status_code)
            for key, value in response.headers.items():
                if key.lower() not in ("content-length", "content-encoding", "set-cookie", "connection", "transfer-encoding"):
                    self.send_header(key, value)
            self.send_header("Content-Length", str(len(response.content)))
            self.end_headers()
            try:
                self.wfile.write(response.content)
            except (BrokenPipeError, ConnectionResetError):
                pass

        do_GET = do_POST = handle_request

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context(base_url=f"http://127.0.0.1:{server.server_port}",
                                  viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  record_video_dir=str(tmp_path), record_video_size={"width": 390, "height": 844},
                                  reduced_motion="reduce", service_workers="block")
    page = context.new_page()
    created = time.monotonic()                    # the recording starts with the page
    page.route("**/*", lambda route: route.continue_()
               if urlsplit(route.request.url).hostname == "127.0.0.1"
               and not urlsplit(route.request.url).path.endswith("/stream") else route.abort())
    page.goto(narration["url"])
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(300)
    zero = time.monotonic()

    def at(t):                                    # wait until t seconds into the voiceover
        delay = zero + t - time.monotonic()
        if delay > 0:
            page.wait_for_timeout(delay * 1000)

    card = page.locator(".tour-card")
    at(starts[1] - 0.2)
    page.evaluate("document.querySelector('[data-tour-replay]').click()")    # "?" → Take a tour of this page
    card.wait_for()
    steps = len(lines) - 2
    for i in range(1, steps):
        at(starts[i + 1] - 0.2)
        card.locator(".tour-next").click()
    at(starts[-1] - 0.2)
    card.locator(".tour-skip").click()            # the outro plays over the page again
    at(total + 0.8)
    recorded = page.video.path()
    context.close()
    server.shutdown()
    shutil.copy(recorded, Path(OUT) / f"{video}_{lang}.webm")
    (Path(OUT) / f"{video}_{lang}.offset").write_text(f"{zero - created:.3f}")
