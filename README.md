# Ham Radio Chatbot

A local-first intelligent chatbot for amateur radio operators with a GUI.

## Features
- Q-code explanations
- Frequency band info
- Time-aware band recommendation engine (DX/local)
- CQ calling assistance
- Callsign and signal-report templates
- Radio etiquette guidance
- Regional operating reminders from a local rules pack
- Offline NLP-based intelligence
- Session-aware follow-up handling for related questions
- Optional Gemini-powered answers for open-ended questions
- Morse code encoder and decoder (local)
- Text-to-speech WAV generation (local)
- WAV audio-to-text transcription with Vosk (local)
- Audio quality warning hints and transcript export
- Built-in QSO logbook with local JSON persistence
- Net control mode with check-in tracking and session export
- Repeater directory with quick memory-card style summaries
- Propagation and grayline planning helper
- Contest assistant with serial tracking and dupe warning
- QSL records with DXCC/WAS-style progress indicators
- Dark-themed GUI

## Local Morse and Audio Tools

Click Morse & Audio Tools in the app header.

What is included:
1. Text -> Morse and Morse -> Text converter
2. Text -> WAV speech file (offline, pyttsx3)
3. WAV -> Text transcription (offline, Vosk)
4. Optional drag-and-drop WAV support when tkinterdnd2 is installed
5. Transcript export to .txt

To enable drag-and-drop WAV support, install:

```bash
pip install tkinterdnd2
```

For audio-to-text, use a mono 16-bit PCM WAV file.

### Vosk model setup (required for audio-to-text)

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Download a Vosk English model, for example `vosk-model-small-en-us-0.15`.
3. Extract the folder into the project root, or set a custom path:

```powershell
$env:VOSK_MODEL_PATH="C:\path\to\vosk-model-small-en-us-0.15"
```

## Gemini API Key Setup (Optional)

The app can use Gemini when local rules do not match.

### Option 1: In-app Settings (recommended)

1. Run the app.
2. Click Settings.
3. Enter GEMINI_API_KEY and optional GEMINI_MODEL.
4. Click Save. The values are written to .env and loaded automatically on next startup.

The project ignores .env via .gitignore so your key is not committed.

### Option 2: PowerShell environment variables

1. Create a Gemini API key in Google AI Studio.
2. Set your key in PowerShell for the current terminal session:

```powershell
$env:GEMINI_API_KEY="your_api_key_here"
```

3. Optional: choose a model (default is gemini-2.5-flash):

```powershell
$env:GEMINI_MODEL="gemini-2.5-flash"
```

4. To persist the key across new terminals on Windows:

```powershell
setx GEMINI_API_KEY "your_api_key_here"
setx GEMINI_MODEL "gemini-2.5-flash"
```

## Local LLM + RAG (Ollama)

This app can run fully local answers using Ollama plus a small RAG index.

### 1) Install Ollama (Windows)
- Download and install Ollama from https://ollama.com
- Start Ollama (it runs a local server at http://localhost:11434)

### 2) Pull the models (small GPU-friendly)

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

### 3) Add local documents

Put your files into the rag_docs folder (created in this repo). Supported formats:
- .txt, .md, .json, .yaml, .yml, .csv
- .pdf (requires pypdf)

### 4) Optional environment settings

```powershell
$env:LOCAL_LLM_MODEL="llama3.2:3b"
$env:OLLAMA_EMBED_MODEL="nomic-embed-text"
$env:OLLAMA_HOST="http://localhost:11434"
$env:RAG_DOCS_DIR="rag_docs"
$env:RAG_INDEX_FILE="rag_index.json"
```

The chatbot is offline-first and only uses Gemini when local confidence is low.

## Run

```bash
python main.py
```

## QSO Logbook

Click QSO Logbook in the app header to store contacts locally in qso_logbook.json.
You can also use Save Last Exchange near the input bar to quickly save the latest chat interaction.
The logbook window also supports:
1. Filters by callsign, band, and date prefix (YYYY-MM-DD)
2. Export backup to JSON
3. Import from JSON with merge or replace modes

## Operations Toolkit

Click Ops Toolkit in the app header to open:
1. Net Control Mode
2. Repeater Directory
3. Propagation and Grayline Helper
4. Contest Assistant
5. QSL and Awards Tracker

## Regional Rules Pack

Rules are loaded from regional_rules.json.
You can customize this file to match your country or local club policy references.