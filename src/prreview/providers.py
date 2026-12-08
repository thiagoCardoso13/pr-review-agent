"""A model is just a function str -> str. Answers can be recorded and replayed."""

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

RETRY = {429, 500, 502, 503, 529}


class ProviderError(Exception):
    pass


def post_json(url: str, payload: dict, headers: dict, attempts: int = 4, sleep=time.sleep) -> dict:
    data = json.dumps(payload).encode()
    for attempt in range(attempts):
        request = urllib.request.Request(
            url, data, {"Content-Type": "application/json", **headers}
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in RETRY or attempt == attempts - 1:
                raise ProviderError(f"HTTP {error.code} from model API") from error
        except urllib.error.URLError as error:
            if attempt == attempts - 1:
                raise ProviderError(f"cannot reach model API: {error.reason}") from error
        sleep(5 * 2**attempt)
    raise ProviderError("no attempts made")


def gemini(model: str):
    key = os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise ProviderError("GOOGLE_API_KEY is not set")

    def call(prompt: str) -> str:
        body = post_json(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0}},
            {"x-goog-api-key": key},
        )
        try:
            return "".join(p.get("text", "") for p in body["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError) as error:
            raise ProviderError("empty answer from Gemini") from error

    return call


def claude(model: str):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ProviderError("ANTHROPIC_API_KEY is not set")

    def call(prompt: str) -> str:
        body = post_json(
            "https://api.anthropic.com/v1/messages",
            {"model": model, "max_tokens": 2048, "messages": [{"role": "user", "content": prompt}]},
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
        )
        return "".join(b.get("text", "") for b in body.get("content", []))

    return call


PROVIDERS = {"gemini": gemini, "claude": claude}


def recorded(name: str, model: str, directory: Path, replay: bool, min_interval: float = 0):
    """Cache answers by hash of (provider, model, prompt). In replay mode never call out."""
    live = None
    last = 0.0

    def call(prompt: str) -> str:
        nonlocal live, last
        digest = hashlib.sha256(f"{name}\0{model}\0{prompt}".encode()).hexdigest()[:24]
        path = directory / f"{digest}.json"
        if path.exists():
            return json.loads(path.read_text())["answer"]
        if replay:
            raise ProviderError(f"no recording for {name}/{model} ({digest})")
        live = live or PROVIDERS[name](model)
        time.sleep(max(0.0, last + min_interval - time.monotonic()))
        last = time.monotonic()
        answer = live(prompt)
        directory.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": model, "answer": answer}, indent=1) + "\n")
        return answer

    return call
