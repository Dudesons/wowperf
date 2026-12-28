# ABOUTME: A server on this machine standing for the bucket: it answers what a test sets.
# ABOUTME: The real client speaks to it over HTTP, and every request it gets is kept for the test.

from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
from typing import NamedTuple

from obstore.store import S3Store

from wowperf.lab.bucket import Bucket

NAME = "hidden-lab-bucket"
"""The bucket's name, which no message may repeat."""


class Request(NamedTuple):
    method: str
    path: str
    headers: dict[str, str]


class Answering(ThreadingHTTPServer):
    """Every request is answered with `status` and `body`, and added to `seen`. `cut` closes the
    connection before the body is whole. An answer is held back until `after` seconds have gone, or
    until the server closes where `after` is None, and is then never sent."""

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.status = 200
        self.body = b""
        self.cut = False
        self.after: float | None = 0.0
        self.closing = Event()
        self.seen: list[Request] = []

    @property
    def endpoint(self) -> str:
        return f"http://127.0.0.1:{self.server_port}"

    def bucket(self) -> Bucket:
        """A bucket of this server, which asks once and never again."""
        return Bucket(
            S3Store(
                NAME,
                endpoint=self.endpoint,
                region="auto",
                access_key_id="key",
                secret_access_key="secret",
                client_options={"allow_http": True},
                retry_config={"max_retries": 0},
            )
        )


class _Handler(BaseHTTPRequestHandler):
    server: Answering

    def _answer(self) -> None:
        self.rfile.read(int(self.headers.get("content-length") or 0))
        headers = {name.lower(): value for name, value in self.headers.items()}
        self.server.seen.append(Request(self.command, self.path, headers))
        if self.server.closing.wait(self.server.after):
            self.close_connection = True
            return
        self.send_response(self.server.status)
        missing = 50 if self.server.cut else 0
        self.send_header("content-length", str(len(self.server.body) + missing))
        self.send_header("etag", '"tag"')
        self.send_header("last-modified", "Mon, 28 Dec 2026 10:00:00 GMT")
        self.end_headers()
        self.wfile.write(self.server.body)

    do_GET = do_PUT = do_POST = do_DELETE = _answer

    def log_message(self, format: str, *args: object) -> None:
        """Nothing: a test's output stays its own."""


@contextmanager
def answering() -> Iterator[Answering]:
    server = Answering()
    thread = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.closing.set()
        server.shutdown()
        server.server_close()
        thread.join()
