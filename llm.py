"""Small client for a local Ollama server (Gemma or Llama)."""
import json
import os
import urllib.request

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "gemma4:e2b")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "embeddinggemma")


def _post(path, payload):
    request = urllib.request.Request(
        URL + path, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    return urllib.request.urlopen(request, timeout=300)


def embed(texts):
    with _post("/api/embed", {"model": EMBED_MODEL, "input": texts}) as reply:
        return json.load(reply)["embeddings"]


def chat(messages):
    """Yield the answer piece by piece."""
    payload = {"model": CHAT_MODEL, "messages": messages, "stream": True, "think": False,
               "options": {"temperature": 0.1, "num_ctx": 8192}}
    with _post("/api/chat", payload) as reply:
        for line in reply:
            data = json.loads(line)
            if "error" in data:
                raise RuntimeError(data["error"])
            yield data.get("message", {}).get("content", "")
