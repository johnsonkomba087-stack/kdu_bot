"""AI model access: Groq (online, needs a key) or Ollama (Gemma/Llama on your own computer)."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "gemma4:e2b")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "embeddinggemma")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")
KEY_FILE = Path(__file__).parent / "api_key.txt"  # listed in .gitignore, never upload it


def groq_key():
    key = os.environ.get("GROQ_API_KEY", "")
    if not key and KEY_FILE.exists():
        key = KEY_FILE.read_text(encoding="utf-8-sig")
    return key.strip()


def _open(url, payload=None, headers=None):
    data = json.dumps(payload).encode() if payload else None
    headers = {"Content-Type": "application/json", "User-Agent": "kdu-bot", **(headers or {})}
    return urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=300)


def installed_models():
    with _open(URL + "/api/tags") as reply:
        return [m["name"] for m in json.load(reply)["models"]]


def pick_model():
    """Use CHAT_MODEL if installed, otherwise any installed Gemma or Llama."""
    names = installed_models()
    if CHAT_MODEL in names:
        return CHAT_MODEL
    for name in names:
        if name.startswith(("gemma", "llama")) and "embed" not in name and "guard" not in name:
            return name
    raise RuntimeError("Ollama has no chat model. Run: ollama pull gemma4:e2b")


def embed(texts):
    with _open(URL + "/api/embed", {"model": EMBED_MODEL, "input": texts}) as reply:
        return json.load(reply)["embeddings"]


def chat(messages):
    """Yield the answer piece by piece."""
    if groq_key():
        payload = {"model": GROQ_MODEL, "messages": messages, "stream": True, "temperature": 0.2}
        if "gpt-oss" in GROQ_MODEL:
            payload["reasoning_effort"] = "low"
        with _open(GROQ_URL, payload, {"Authorization": f"Bearer {groq_key()}"}) as reply:
            for raw in reply:
                line = raw.decode().strip()
                if line.startswith("data: ") and line != "data: [DONE]":
                    choices = json.loads(line[6:]).get("choices") or [{}]
                    yield choices[0].get("delta", {}).get("content") or ""
        return
    payload = {"model": pick_model(), "messages": messages, "stream": True, "think": False,
               "options": {"temperature": 0.2, "num_ctx": 8192}}
    with _open(URL + "/api/chat", payload) as reply:
        for line in reply:
            data = json.loads(line)
            if "error" in data:
                raise RuntimeError(data["error"])
            yield data.get("message", {}).get("content", "")


def explain(error):
    """Say in plain words why no model answered."""
    if isinstance(error, urllib.error.HTTPError):
        hints = {401: "The Groq API key was rejected.", 429: "The Groq free limit was reached. Wait a minute.",
                 404: "The model name was not found."}
        return hints.get(error.code, f"The AI service returned error {error.code}.")
    if isinstance(error, urllib.error.URLError):
        return ("Could not reach Groq. Check your internet." if groq_key()
                else "Ollama is not running and no Groq key is set.")
    return str(error)


def status():
    if groq_key():
        return f"Groq ({GROQ_MODEL})"
    try:
        return f"Ollama ({pick_model()})"
    except Exception as error:
        return f"NO AI MODEL: {explain(error)} See README.md."
