from __future__ import annotations

import contextlib
import json
import random
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .util import ensure_dir, sha256_text, write_json

CACHE_VERSION = "1"


@dataclass
class Response:
    status: int | None
    data: Any | None
    error: str | None
    from_cache: bool = False


class HttpClient:
    """Small JSON client with a content-addressed cache and polite retries."""

    def __init__(
        self,
        cache_dir: Path,
        user_agent: str,
        timeout: int = 30,
        retries: int = 3,
        min_interval: float = 0.0,
        refresh: bool = False,
        offline: bool = False,
    ) -> None:
        self.cache_dir = ensure_dir(cache_dir)
        self.user_agent = user_agent
        self.timeout = timeout
        self.retries = retries
        self.min_interval = min_interval
        self.refresh = refresh
        self.offline = offline
        self._lock = threading.Lock()
        self._last_request = 0.0
        self.stats = {"requests": 0, "cache_hits": 0, "errors": 0, "retries": 0}

    def _cache_path(self, method: str, url: str, body: bytes) -> Path:
        key = sha256_text(f"{method}\0{url}\0{body.decode('utf-8')}\0{CACHE_VERSION}")
        return self.cache_dir / f"{key}.json"

    def _read_cache(self, path: Path) -> Response | None:
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if isinstance(data, dict) and "_http_status" in data:
            return Response(int(data["_http_status"]), None, f"HTTP {data['_http_status']}", True)
        return Response(200, data, None, True)

    def _write_cache(self, path: Path, data: Any) -> None:
        with contextlib.suppress(OSError):
            write_json(path, data)

    def _wait(self) -> None:
        if self.min_interval <= 0:
            return
        with self._lock:
            elapsed = time.monotonic() - self._last_request
            if elapsed < self.min_interval:
                time.sleep(self.min_interval - elapsed)
            self._last_request = time.monotonic()

    def _request(self, method: str, url: str, payload: Any | None = None) -> Response:
        body = b"" if payload is None else json.dumps(payload, sort_keys=True).encode("utf-8")
        cache_path = self._cache_path(method, url, body)

        if not self.refresh:
            cached = self._read_cache(cache_path)
            if cached is not None:
                with self._lock:
                    self.stats["cache_hits"] += 1
                return cached

        if self.offline:
            return Response(None, None, "offline mode: cache miss")

        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }
        if payload is not None:
            headers["Content-Type"] = "application/json"

        last_error: str | None = None
        for attempt in range(self.retries):
            self._wait()
            with self._lock:
                self.stats["requests"] += 1
            request = Request(url, data=None if payload is None else body, headers=headers, method=method)
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    status = response.status
                    data = json.load(response)
                self._write_cache(cache_path, data)
                return Response(status, data, None, False)
            except HTTPError as exc:
                if exc.code == 404:
                    self._write_cache(cache_path, {"_http_status": 404})
                    return Response(404, None, "HTTP 404", False)
                last_error = f"HTTP {exc.code}"
                if exc.code != 429 and exc.code < 500:
                    break
                if attempt < self.retries - 1:
                    with self._lock:
                        self.stats["retries"] += 1
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else (1.5**attempt)
                    time.sleep(delay + random.uniform(0, 0.25))
            except (URLError, TimeoutError, OSError, ValueError) as exc:
                last_error = str(exc)
                if attempt < self.retries - 1:
                    with self._lock:
                        self.stats["retries"] += 1
                    time.sleep((1.5**attempt) + random.uniform(0, 0.25))

        with self._lock:
            self.stats["errors"] += 1
        return Response(None, None, last_error or "request failed", False)

    def get_json(self, url: str) -> Response:
        return self._request("GET", url)

    def post_json(self, url: str, payload: Any) -> Response:
        return self._request("POST", url, payload)
