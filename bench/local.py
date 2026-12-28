"""Minimal loopback-only llama-server transport. Does not follow redirects."""

import http.client
import json
import os
from pathlib import Path

from glyphwire._json import dump


class Local:
    def __init__(self):
        self.client = http.client.HTTPConnection(
            "127.0.0.1", int(os.getenv("PORT", "18736")), timeout=90
        )
        self.headers = {"Content-Type": "application/json"}
        key = Path(os.getenv("GLYPHWIRE_KEY_FILE", ".local/bench.key"))
        if key.is_file():
            self.headers["Authorization"] = "Bearer " + key.read_text().strip()

    def request(self, path, payload=None):
        self.client.request(
            "GET" if payload is None else "POST",
            path,
            dump(payload).encode() if payload is not None else None,
            self.headers,
        )
        response = self.client.getresponse()
        data = response.read()
        if response.status != 200:
            raise RuntimeError(f"{path}: local server status {response.status}")
        return json.loads(data)

    def chat(self, messages, *, cache=False, grammar=None):
        body = {
            "model": "glyphwire-local",
            "messages": messages,
            "temperature": 0,
            "max_tokens": 96,
            "seed": 72,
            "cache_prompt": cache,
            "stream": False,
        }
        if grammar:
            body["grammar"] = grammar
        return self.request("/v1/chat/completions", body)

    def tokens(self, text):
        return self.request("/tokenize", {"content": text, "add_special": False})["tokens"]


if __name__ == "__main__":
    client = Local()
    props = client.request("/props")
    print(
        list(props),
        props.get("build_info"),
        props.get("total_slots"),
        props.get("default_generation_settings", {}).get("n_ctx"),
    )
    print("RA 20 40", client.tokens("RA 20 40"))
    from glyphwire.guide import guide

    for _ in range(2):
        response = client.chat(
            [
                {"role": "system", "content": guide("read", "test")},
                {"role": "user", "content": "Read file C."},
            ]
        )
        print(
            {k: response.get(k) for k in ("model", "usage", "timings")},
            response["choices"][0]["message"]["content"],
        )
