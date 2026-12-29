"""A small local stand-in for Nextcloud's login pages and WebDAV API, used by the tests.

Can also be started by hand: python -m tests.fake_nextcloud
"""
import base64
import json
import threading
from email.utils import format_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote
from xml.sax.saxutils import escape


class FakeNextcloud:
    """Serves `files`, a mapping of 'Folder/name.jpg' to (bytes, modified datetime).

    Opening the login page counts as clicking Grant access. `user_id` differs from `username`
    for someone who signs in by email.
    """

    def __init__(
        self, files, username="sam", password="secret", subpath="", port=0, user_id=None
    ):
        self.files = files
        self.username = username
        self.password = password
        self.user_id = user_id or username
        self.subpath = subpath
        self.granted = False
        self.login_url = None  # replaces the login page address sent to the program
        self.poll_url = None  # the same for the polling address
        self.requests = []
        self.truncate_downloads = False
        self.stall_downloads = False
        self.redirect_to = None
        self.delay_seconds = 0
        self.has_trash = True
        self.trash = []  # paths of deleted files
        self.refuse_deletes = None  # an HTTP status such as 403
        self._released = threading.Event()
        self.dav_root = f"{subpath}/remote.php/dav/files/{quote(self.user_id)}/"
        token = base64.b64encode(f"{username}:{password}".encode()).decode()
        self.expected_auth = f"Basic {token}"
        self._server = ThreadingHTTPServer(("127.0.0.1", port), self._handler())
        self.url = f"http://127.0.0.1:{self._server.server_port}{subpath}"

    def __enter__(self):
        threading.Thread(target=self._server.serve_forever, args=(0.02,), daemon=True).start()
        return self

    def __exit__(self, *_):
        self._released.set()
        self._server.shutdown()
        self._server.server_close()

    def _handler(fake):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def reply(self, status, body=b"", length=None, **headers):
                self.send_response(status)
                for key, value in headers.items():
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(body) if length is None else length))
                self.end_headers()
                self.wfile.write(body)

            def accept(self):
                """Read the request; return its decoded path, or None if already answered."""
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                fake.requests.append((self.command, self.path, dict(self.headers)))
                if fake.delay_seconds:
                    fake._released.wait(fake.delay_seconds)
                if fake.redirect_to:
                    self.reply(302, Location=fake.redirect_to)
                elif self.headers.get("Authorization") != fake.expected_auth:
                    self.reply(401)
                elif self.path.startswith(f"{fake.subpath}/ocs/v2.php/cloud/user?"):
                    self.reply_json({"ocs": {"data": {"id": fake.user_id}}})
                elif self.path.startswith(f"{fake.subpath}/ocs/v2.php/cloud/capabilities?"):
                    files = {"undelete": True} if fake.has_trash else {}
                    self.reply_json({"ocs": {"data": {"capabilities": {"files": files}}}})
                elif not self.path.startswith(fake.dav_root):
                    self.reply(404)
                else:
                    return unquote(self.path[len(fake.dav_root):])
                return None

            def reply_json(self, data):
                self.reply(200, json.dumps(data).encode())

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
                fake.requests.append((self.command, self.path, dict(self.headers)))
                login = f"{fake.subpath}/index.php/login/v2"
                if fake.redirect_to:
                    self.reply(302, Location=fake.redirect_to)
                elif self.path == login:
                    poll = {"token": "poll-token", "endpoint": fake.poll_url or f"{fake.url}/index.php/login/v2/poll"}
                    page = fake.login_url or f"{fake.url}/index.php/login/v2/flow/page"
                    self.reply_json({"poll": poll, "login": page})
                elif (
                    self.path == f"{login}/poll"
                    and fake.granted
                    and parse_qs(body) == {"token": ["poll-token"]}
                ):
                    fake.granted = False  # Nextcloud hands the password over once
                    self.reply_json(
                        {"server": fake.url, "loginName": fake.username, "appPassword": fake.password}
                    )
                else:
                    self.reply(404)

            def do_PROPFIND(self):
                path = self.accept()
                if path is None:
                    return
                folder = path.strip("/")
                prefix = f"{folder}/" if folder else ""
                inside = [n for n in fake.files if n.startswith(prefix)]
                if folder and not inside:
                    self.reply(404)
                    return
                entries = [fake._entry(prefix, None)]
                subfolders = set()
                for name in inside:
                    rest = name[len(prefix):]
                    if "/" in rest:
                        subfolders.add(prefix + rest.split("/")[0] + "/")
                    elif rest:
                        entries.append(fake._entry(name, fake.files[name][1]))
                entries += [fake._entry(n, None) for n in sorted(subfolders)]
                body = f'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">{"".join(entries)}</d:multistatus>'
                self.reply(207, body.encode())

            def do_DELETE(self):
                path = self.accept()
                if path is None:
                    return
                if fake.refuse_deletes:
                    self.reply(fake.refuse_deletes)
                    return
                # Like Nextcloud, this also deletes a whole folder.
                gone = [n for n in fake.files if n == path or n.startswith(path.rstrip("/") + "/")]
                for name in gone:
                    del fake.files[name]
                fake.trash += gone
                self.reply(204 if gone else 404)

            def do_GET(self):
                if self.path == f"{fake.subpath}/index.php/login/v2/flow/page":
                    fake.granted = True
                    self.reply(200, b"Access granted. You can close this page.")
                    return
                path = self.accept()
                if path is None:
                    return
                if path not in fake.files:
                    self.reply(404)
                    return
                data = fake.files[path][0]
                incomplete = fake.truncate_downloads or fake.stall_downloads
                self.reply(200, data[: len(data) // 2] if incomplete else data, length=len(data))
                if fake.stall_downloads:
                    fake._released.wait(5)

        return Handler

    def _entry(self, path, modified):
        if modified is None:
            props = "<d:resourcetype><d:collection/></d:resourcetype>"
        else:
            date = format_datetime(modified, usegmt=True)
            props = f"<d:resourcetype/><d:getlastmodified>{date}</d:getlastmodified>"
        return (
            f"<d:response><d:href>{escape(self.dav_root + quote(path))}</d:href><d:propstat>"
            f"<d:prop>{props}</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        )


def _demo():
    import io
    import time
    from datetime import datetime, timezone

    from PIL import Image

    buffer = io.BytesIO()
    Image.linear_gradient("L").resize((640, 400)).save(buffer, "PNG")
    files = {"Photos/demo.png": (buffer.getvalue(), datetime(2026, 1, 1, tzinfo=timezone.utc))}
    with FakeNextcloud(files, port=8099) as server:
        print(f"Fake Nextcloud at {server.url} (user sam, password secret, folder /Photos)", flush=True)
        while True:
            time.sleep(1)


if __name__ == "__main__":
    _demo()
