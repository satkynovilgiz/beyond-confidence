"""Model access. One HTTP client covers any OpenAI-compatible server: vLLM,
Ollama, llama.cpp, Cohere's compatibility endpoint and most hosted services."""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Request:
    prompt: str
    max_tokens: int
    temperature: float = 0.0
    seed: int = 0
    meta: dict = field(default_factory=dict, compare=False)  # never sent to a real model


@dataclass
class Result:
    text: str
    prompt_tokens: int
    completion_tokens: int
    finish_reason: str
    latency_s: float
    mean_logprob: float | None = None
    model: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


class Provider(Protocol):
    is_mock: bool
    identity: dict
    def generate(self, req: Request) -> Result: ...


class ProviderError(RuntimeError):
    pass


class OpenAICompatible:
    is_mock = False

    def __init__(self, base_url: str, model: str, api_key_env: str | None = None, extra_body: dict | None = None,
                 timeout_s: float = 600, max_retries: int = 5, min_interval_s: float = 0.0,
                 send_seed: bool = True, logprobs: bool = False, sleep=time.sleep):
        self.url = base_url.rstrip("/") + "/chat/completions"
        # Copies of the same server, one per GPU, on other ports of this machine. They do not change what is asked.
        extra = [p for p in os.environ.get("RECOVERLAB_EXTRA_PORTS", "").split(",") if p] if "localhost" in base_url else []
        self.busy = {self.url: 0, **{re.sub(r":\d+/", f":{p}/", self.url, count=1): 0 for p in extra}}
        self.lock = threading.Lock()
        self.model, self.extra = model, dict(extra_body or {})
        self.key = os.environ.get(api_key_env, "") if api_key_env else ""
        if api_key_env and not self.key:
            raise ProviderError(f"Environment variable {api_key_env} is not set")
        self.timeout, self.retries, self.gap = timeout_s, max_retries, min_interval_s
        self.send_seed, self.logprobs, self.sleep = send_seed, logprobs, sleep
        self._last = 0.0
        self.identity = {"type": "openai_compatible", "base_url": base_url, "model": model,
                         "extra_body": self.extra, "send_seed": send_seed, "logprobs": logprobs}

    def payload(self, req: Request) -> dict:
        body = {"model": self.model, "messages": [{"role": "user", "content": req.prompt}],
                "max_tokens": req.max_tokens, "temperature": req.temperature}
        if self.send_seed:
            body["seed"] = req.seed
        if self.logprobs:
            body["logprobs"] = True
        return {**body, **self.extra}

    def generate(self, req: Request) -> Result:
        with self.lock:
            url = min(self.busy, key=self.busy.get)
            self.busy[url] += 1
        try:
            return self._generate(req, url)
        finally:
            with self.lock:
                self.busy[url] -= 1

    def _generate(self, req: Request, url: str) -> Result:
        data = json.dumps(self.payload(req)).encode()
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        for attempt in range(self.retries + 1):
            wait = self._last + self.gap - time.monotonic()
            if wait > 0:
                self.sleep(wait)
            t0 = self._last = time.monotonic()
            try:
                r = urllib.request.Request(url, data=data, headers=headers)
                with urllib.request.urlopen(r, timeout=self.timeout) as resp:
                    return self._result(json.load(resp), time.monotonic() - t0)
            except urllib.error.HTTPError as e:
                detail = e.read()[:300].decode("utf-8", "replace")
                if e.code not in (408, 409, 429, 500, 502, 503, 504) or attempt == self.retries:
                    raise ProviderError(f"HTTP {e.code} from {url}: {detail}") from None
                after = e.headers.get("Retry-After", "")
                delay = float(after) if after.isdigit() else 2 ** attempt
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if attempt == self.retries:
                    raise ProviderError(f"Cannot reach {url}: {e}") from None
                delay = 2 ** attempt
            self.sleep(delay)
        raise ProviderError("unreachable")

    def _result(self, d: dict, latency: float) -> Result:
        c, u = d["choices"][0], d.get("usage") or {}
        if "prompt_tokens" not in u or "completion_tokens" not in u:
            raise ProviderError("The server returned no token usage; costs cannot be measured")
        lp = None
        content = (c.get("logprobs") or {}).get("content") or []
        if content:
            lp = sum(t["logprob"] for t in content) / len(content)
        return Result(c["message"].get("content") or "", u["prompt_tokens"], u["completion_tokens"],
                      c.get("finish_reason") or "", latency, lp, d.get("model", self.model))


def make_provider(cfg: dict) -> Provider:
    cfg = dict(cfg)
    kind = cfg.pop("type")
    if kind == "mock":
        from .mock import Mock
        return Mock(**cfg)
    if kind == "openai_compatible":
        return OpenAICompatible(**cfg)
    raise ValueError(f"Unknown provider type: {kind}")
