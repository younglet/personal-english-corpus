# Personal English Corpus 📚

> *Your English-world double — every sentence matters.*

A personal spoken English corpus system that turns **your** real-life content into annotated, speakable, and practice-ready English sentences. Built with Vue 3, FastAPI, SQLite FTS5, and Xiaomi MiMo TTS.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🏷️ **Auto Topic Extraction** | Paste any text → jieba analyzes keywords → suggests existing or new topics |
| ✨ **Sentence Generation** | LLM-powered: Strategy A (4 paraphrase variants) + Strategy B (10 sentence patterns) |
| 🗣️ **Pronunciation Annotations** | Bold + uppercase stress marks, linking symbols, unreleased stops, thought groups |
| 🔊 **TTS with Caching** | Xiaomi MiMo TTS — Chloe / Mia / Milo / Dean voices, auto-cached as WAV |
| 📖 **4 Practice Modes** | Read Along / Shadow / Dictation / Flashcard with spaced repetition |
| 🔍 **Full-Text Search** | SQLite FTS5 engine, search across all sentences instantly |
| 💾 **Selective Import** | Generated sentences are opt-in — you choose what enters your corpus |

## 🏗️ Architecture

```
Browser (Vue 3 SPA)     CLI (Python)
       │                     │
       ▼                     ▼
┌─────────────────────────────────────┐
│     FastAPI Backend (:8900)          │
│  /api/topics     /api/generate       │
│  /api/sentences  /api/tts            │
│  /api/search     /api/practice       │
└──────────────┬──────────────────────┘
               │
     ┌─────────┴──────────┐
     │ SQLite + FTS5       │
     │ Audio WAV cache     │
     └────────────────────┘
```

**Stack**: Python FastAPI · Vue 3 CDN · SQLite FTS5 · Xiaomi MiMo TTS · DeepSeek/OpenAI LLM · jieba

## 🚀 Quick Start

```bash
git clone <repo-url>
cd personal-english-corpus
pip install -r requirements.txt

# Set environment variables
export PYTHONPATH=.
export MIMO_API_KEY="your-mimo-api-key"
export OPENAI_API_KEY="your-llm-api-key"
export OPENAI_BASE_URL="https://api.deepseek.com/v1"

# Start
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8900
```

Open **http://localhost:8900** — starts on the Generate tab.

### CLI

```bash
python cli/main.py topic create "Jetson Nano"
python cli/main.py generate "your text" --mode paraphrase --save
python cli/main.py practice --mode shadow --topic jetson-nano
```

## 📂 Project Structure

```
backend/
├── main.py              # FastAPI app + routes
├── models.py            # Pydantic models
└── core/
    ├── storage.py       # SQLite + FTS5
    ├── topic_engine.py  # jieba keyword extraction
    ├── sentence_gen.py  # LLM generation (paraphrase + templates)
    └── tts_engine.py    # MiMo TTS wrapper

web/
├── index.html           # Vue 3 SPA
├── css/style.css
└── js/app.js

cli/main.py              # CLI client
corpus/                  # Runtime data (gitignored)
docs/schema.md           # Database schema
requirements.txt
```

## 🎤 Sentence Generation

### Strategy A: Paraphrase (4 variants)

Same meaning, different expressions:

- **Long 1** — formal, explanatory
- **Long 2** — conversational, different angle
- **Short 1** — 2-3 punchy sentences
- **Short 2** — 2-3 sentences from another angle

### Strategy B: Template Patterns (10 types)

| Pattern | Example |
|---------|---------|
| Question | What makes this approach effective? |
| Conditional | If you use this method, ... |
| Passive | This device is designed to... |
| Subjunctive | If I were to explain it... |
| Inversion | Not only does it..., but also... |
| *+ 5 more* | negative, exclamation, comparative, perfect, emphasis |

## 🔊 Voices

| Voice | Language | Gender |
|-------|----------|--------|
| Chloe | English | Female |
| Mia | English | Female |
| Milo | English | Male |
| Dean | English | Male |

## 📖 Practice Modes

| Mode | Description |
|------|-------------|
| 📖 Read Along | Display sentence → play audio → read aloud |
| 🎙️ Shadow | Play audio → repeat simultaneously |
| ✍️ Dictation | Play audio → type what you hear → see accuracy |
| 🃏 Flashcard | Show hint → recall sentence → self-rate mastery |

## 🗄️ Database

SQLite with FTS5 full-text search:

```
topics (id, name, description, keywords, created_at)
sentences (id, topic_id, text_en, text_annotated, audio_path, mastery, ...)
practice_logs (id, sentence_id, mode, score, created_at)
sentences_fts (FTS5 on text_en + text_original)
```

See [docs/schema.md](docs/schema.md) for full DDL.

## 🔧 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MIMO_API_KEY` | Xiaomi MiMo API key | — |
| `OPENAI_API_KEY` | LLM API key (DeepSeek/OpenAI) | — |
| `OPENAI_BASE_URL` | LLM API base URL | `https://api.openai.com/v1` |
| `LLM_MODEL` | LLM model name | `deepseek-chat` |
| `PORT` | Server port | `8900` |

## 📝 License

MIT
