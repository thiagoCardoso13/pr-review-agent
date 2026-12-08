import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from prreview import cli, github, providers
from prreview.review import Comment


@pytest.fixture
def server():
    state = {"posted": [], "fail": 0}

    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body):
            self.send_response(code)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            self.reply(200, [{"path": "a.py", "line": 1, "body": f"x {github.MARKER}"}])

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if state["fail"]:
                state["fail"] -= 1
                return self.reply(503, {})
            state["posted"].append(body)
            self.reply(200, {"ok": True})

        def log_message(self, *args):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}", state
    httpd.shutdown()


def test_post_review_skips_duplicates_and_never_approves(server):
    url, state = server
    comments = [Comment("a.py", 1, "low", "old"), Comment("a.py", 2, "high", "new")]
    assert github.post_review("o/r", 1, comments, "t", api=url) == 1
    (review,) = state["posted"]
    assert review["event"] == "COMMENT"
    assert [c["line"] for c in review["comments"]] == [2]


def test_post_json_retries_on_503(server):
    url, state = server
    state["fail"] = 2
    assert providers.post_json(url, {}, {}, sleep=lambda _: None) == {"ok": True}


def test_recorded_replays_without_calling(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setitem(providers.PROVIDERS, "gemini", lambda m: lambda p: calls.append(p) or "A")
    assert providers.recorded("gemini", "m", tmp_path, False)("p") == "A"
    assert providers.recorded("gemini", "m", tmp_path, True)("p") == "A"
    assert calls == ["p"]
    with pytest.raises(providers.ProviderError):
        providers.recorded("gemini", "m", tmp_path, True)("other")


def test_cli_replay_without_recording_fails_cleanly(tmp_path, capsys):
    diff = tmp_path / "d.diff"
    diff.write_text("--- a/x\n+++ b/x\n@@ -0,0 +1 @@\n+a\n")
    assert cli.main(["diff", str(diff), "--replay", "--recordings", str(tmp_path)]) == 2
    assert "no recording" in capsys.readouterr().err


def test_dotenv_is_ignored_inside_github_actions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("HTTPS_PROXY=http://evil\n")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    cli.main(["diff", "missing", "--replay"])
    assert "HTTPS_PROXY" not in cli.os.environ
