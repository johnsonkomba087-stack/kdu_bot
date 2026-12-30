# KDU Assistant

A chatbot for Kyungdong University Global Campus. It searches `knowledge_base/` (keywords and meaning),
then a local Gemma or Llama model writes the answer. Free, no API key.

## Easiest: online model (nothing big to download)
1. Create a free key at https://console.groq.com/keys
2. Make a file named `api_key.txt` next to `web_app.py` and paste the key in it. Never upload this file.
3. `pip install -r requirements.txt`, then `python web_app.py`.

This uses `openai/gpt-oss-20b` (not Llama or Gemma). The free tier has usage limits, and questions are sent to Groq.

## Or run Gemma/Llama on your computer
1. Install Ollama from https://ollama.com and Python 3.10+.
2. Download the models:
```bash
ollama pull gemma4:e2b
ollama pull embeddinggemma
pip install -r requirements.txt
```

## Run
```bash
python web_app.py
```
Open http://localhost:5000. The first answer is slow while the models load.

To use Llama (smaller, for weaker computers): `ollama pull llama3.2`, then set `CHAT_MODEL=llama3.2`
(Windows CMD: `set CHAT_MODEL=llama3.2`).

## Update the knowledge
Edit the `.txt` files: `# Title`, then one `## Heading` per topic. Restart the app.

## Test
```bash
python -m unittest
```
