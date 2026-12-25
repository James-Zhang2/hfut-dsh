"""Run the real headless CLI against synthetic HFUT responses, never real credentials."""

import io, json, os, pathlib, sys, tempfile, http.client, runpy
from unittest.mock import patch

source = pathlib.Path(__file__).with_name("dsh-hfut")


class Upstream:
    def __init__(self, *a, **kw):
        pass

    def request(self, method, path, body, headers):
        assert (
            headers["Cookie"] == "test=mock"
            and headers["Authorization"] == "Bearer fixture"
        )
        if method == "GET":
            data = json.dumps({"data": [{"id": "DeepSeek-Flash"}]})
            ct = "application/json"
        else:
            assert json.loads(body)["model"] == "DeepSeek-Flash"
            ct = "text/event-stream"
            msg = dict(
                id="msg_test",
                type="message",
                role="assistant",
                model="deepseek-flash",
                content=[],
                stop_reason=None,
                stop_sequence=None,
                usage=dict(input_tokens=1, output_tokens=0),
            )
            events = [
                dict(type="message_start", message=msg),
                dict(
                    type="content_block_start",
                    index=0,
                    content_block=dict(type="text", text=""),
                ),
                dict(
                    type="content_block_delta",
                    index=0,
                    delta=dict(type="text_delta", text="HFUT_OK"),
                ),
                dict(type="content_block_stop", index=0),
                dict(
                    type="message_delta",
                    delta=dict(stop_reason="end_turn", stop_sequence=None),
                    usage=dict(output_tokens=1),
                ),
                dict(type="message_stop"),
            ]
            data = "".join(
                "event: " + e["type"] + "\ndata: " + json.dumps(e) + "\n\n"
                for e in events
            )
        self.r = io.BytesIO(data.encode())
        self.r.status = 200
        self.r.getheader = lambda *a: ct

    def getresponse(self):
        return self.r

    def close(self):
        pass


with tempfile.TemporaryDirectory() as tmp:
    home = pathlib.Path(tmp)
    if os.name == "nt":
        from playwright.sync_api import sync_playwright
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading

        class Portal(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.headers.get("Cookie") == "test=mock":
                    self.send_response(405)
                    self.end_headers()
                    self.wfile.write(b'{"type":"MethodNotAllowed"}')
                else:
                    self.send_response(200)
                    self.send_header("Set-Cookie", "test=mock; Path=/; HttpOnly")
                    self.end_headers()
                    self.wfile.write(b"Login complete")

        with (
            ThreadingHTTPServer(("127.0.0.1", 0), Portal) as portal,
            sync_playwright() as pw,
        ):
            threading.Thread(target=portal.serve_forever, daemon=True).start()
            origin = f"http://127.0.0.1:{portal.server_port}"
            browser = pw.chromium.launch(channel="msedge", headless=True)
            # Exercise the same helper against a local test origin, without a campus account.
            from edge_login import edge_login

            assert edge_login(browser, "/fixture", origin) == "test=mock"
            browser.close()
            portal.shutdown()
            print("Edge login fixture OK")
    if "--edge-only" in sys.argv: sys.exit(0)
    config = home / ".config" / "hfut-dsh"
    config.mkdir(parents=True)
    (config / "webvpn-cookie").write_text("test=mock")
    sys.argv = [str(source), "只回复 HFUT_OK"]
    with (
        patch.object(pathlib.Path, "home", return_value=home),
        patch.object(http.client, "HTTPSConnection", Upstream),
        patch.dict(os.environ, HFUT_API_KEY="fixture", DSH_HOME=str(home / "dsh")),
    ):
        runpy.run_path(str(source), run_name="__main__")
