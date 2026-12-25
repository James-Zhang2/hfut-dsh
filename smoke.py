"""Run the real headless CLI against synthetic HFUT responses, never real credentials."""

import io, json, os, pathlib, sys, tempfile, http.client, runpy
from unittest.mock import patch

source = pathlib.Path(__file__).with_name("dsh-hfut")
if "--installed" in sys.argv:
    source = (
        pathlib.Path(os.environ["LOCALAPPDATA"]) / "hfut-dsh" / "run.py"
        if os.name == "nt"
        else pathlib.Path.home() / ".local/share/hfut-dsh/dsh-hfut"
    )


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
            assert json.loads(body)["stream"] is False
            ct = "application/json"
            data = json.dumps(
                dict(
                    id="msg_test",
                    type="message",
                    role="assistant",
                    model="deepseek-flash",
                    content=[dict(type="text", text="HFUT_OK")],
                    stop_reason="end_turn",
                    stop_sequence=None,
                    usage=dict(input_tokens=1, output_tokens=2),
                )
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
    if "--edge-only" in sys.argv:
        sys.exit(0)
    config = home / ".config" / "hfut-dsh"
    config.mkdir(parents=True)
    (config / "webvpn-cookie").write_text("test=mock")
    import subprocess, socket, time

    web = "--web" in sys.argv
    real_popen = subprocess.Popen

    checked = []

    def launch(command, **kwargs):
        if not web:
            return real_popen(command, **kwargs)
        kwargs["stdout"] = subprocess.DEVNULL
        proc = real_popen(command, **kwargs)
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError("Web exited early")
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                try:
                    conn.request("GET", "/")
                    response = conn.getresponse()
                    if response.status in (200, 401, 403):
                        checked.append(response.status)
                        print("Web OK", response.status, flush=True)
                        break
                except OSError:
                    pass
                finally:
                    conn.close()
                time.sleep(0.25)
            else:
                raise RuntimeError("Web did not start")
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
        return proc

    if web:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        sys.argv = [str(source), "web", "--no-open", "--port", str(port)]
    else:
        sys.argv = [str(source), "只回复 HFUT_OK"]
    with (
        patch.object(subprocess, "Popen", launch),
        patch.object(pathlib.Path, "home", return_value=home),
        patch.object(http.client, "HTTPSConnection", Upstream),
        patch.dict(os.environ, HFUT_API_KEY="fixture", DSH_HOME=str(home / "dsh")),
    ):
        try:
            runpy.run_path(str(source), run_name="__main__")
        except SystemExit as exc:
            if not web or not checked:
                raise
