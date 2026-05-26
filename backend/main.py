"""FastAPI main app — Personal English Corpus backend."""

import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend.models import (
    TopicCreate, TopicUpdate, TopicOut, AnalyzeRequest, AnalyzeResult,
    SentenceCreate, SentenceUpdate, SentenceOut, SentenceBatchAdd,
    GenerateParaphraseRequest, GenerateTemplateRequest, GenerateResult, GeneratedSentence,
    TtsRequest, TtsBatchRequest,
    PracticeStartRequest, PracticeLogRequest,
    SearchResult,
)
from backend.core.storage import Storage
from backend.core.topic_engine import suggest_topic
from backend.core.sentence_gen import SentenceGenerator
from backend.core.tts_engine import TtsEngine

# ── Config ──
PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "corpus" / "data" / "corpus.db"
AUDIO_DIR = PROJECT_DIR / "corpus" / "audio"
WEB_DIR = PROJECT_DIR / "web"

# API keys (from env)
MIMO_API_KEY = os.environ.get("MIMO_API_KEY", "")
LLM_API_KEY = os.environ.get("OPENAI_API_KEY", "")
LLM_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")

# ── Init ──
app = FastAPI(title="Personal English Corpus", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

storage = Storage(str(DB_PATH))
tts = TtsEngine(MIMO_API_KEY, str(AUDIO_DIR)) if MIMO_API_KEY else None
gen = SentenceGenerator(LLM_API_KEY, LLM_BASE_URL) if LLM_API_KEY else None


# ══════════════════════════════════════════════
#  Topics
# ══════════════════════════════════════════════

@app.get("/api/topics", response_model=list[TopicOut])
def list_topics():
    return storage.topic_list()


@app.post("/api/topics", response_model=TopicOut)
def create_topic(body: TopicCreate):
    return storage.topic_create(body.name, body.description)


@app.get("/api/topics/{topic_id}", response_model=TopicOut)
def get_topic(topic_id: str):
    t = storage.topic_get(topic_id)
    if not t:
        raise HTTPException(404, "Topic not found")
    return t


@app.put("/api/topics/{topic_id}", response_model=TopicOut)
def update_topic(topic_id: str, body: TopicUpdate):
    kwargs = {k: v for k, v in body.model_dump(exclude_none=True).items() if v is not None}
    t = storage.topic_update(topic_id, **kwargs)
    if not t:
        raise HTTPException(404, "Topic not found")
    return t


@app.delete("/api/topics/{topic_id}")
def delete_topic(topic_id: str):
    storage.topic_delete(topic_id)
    return {"ok": True}


@app.post("/api/topics/analyze", response_model=AnalyzeResult)
def analyze_text(body: AnalyzeRequest):
    existing = storage.topic_list()
    result = suggest_topic(body.text, existing)
    return result


# ══════════════════════════════════════════════
#  Sentences
# ══════════════════════════════════════════════

@app.get("/api/topics/{topic_id}/sentences", response_model=list[SentenceOut])
def list_sentences(topic_id: str):
    return storage.sentence_list_by_topic(topic_id)


@app.post("/api/sentences", response_model=SentenceOut)
def create_sentence(body: SentenceCreate):
    return storage.sentence_create(
        topic_id=body.topic_id,
        text_en=body.text_en,
        source_type=body.source_type,
        text_original=body.text_original,
        text_annotated=body.text_annotated,
        parent_id=body.parent_id,
    )


@app.post("/api/sentences/batch", response_model=list[SentenceOut])
def batch_create_sentences(body: SentenceBatchAdd):
    results = []
    for s in body.sentences:
        r = storage.sentence_create(
            topic_id=s.topic_id,
            text_en=s.text_en,
            source_type=s.source_type,
            text_original=s.text_original,
            text_annotated=s.text_annotated,
            parent_id=s.parent_id,
        )
        results.append(r)
    return results


@app.get("/api/sentences/{sentence_id}", response_model=SentenceOut)
def get_sentence(sentence_id: str):
    s = storage.sentence_get(sentence_id)
    if not s:
        raise HTTPException(404, "Sentence not found")
    return s


@app.put("/api/sentences/{sentence_id}", response_model=SentenceOut)
def update_sentence(sentence_id: str, body: SentenceUpdate):
    kwargs = {k: v for k, v in body.model_dump(exclude_none=True).items() if v is not None}
    s = storage.sentence_update(sentence_id, **kwargs)
    if not s:
        raise HTTPException(404, "Sentence not found")
    return s


@app.delete("/api/sentences/{sentence_id}")
def delete_sentence(sentence_id: str):
    storage.sentence_delete(sentence_id)
    return {"ok": True}


@app.put("/api/sentences/{sentence_id}/toggle", response_model=SentenceOut)
def toggle_sentence(sentence_id: str):
    return storage.sentence_toggle_corpus(sentence_id)


# ══════════════════════════════════════════════
#  Generate
# ══════════════════════════════════════════════

@app.post("/api/generate/paraphrase", response_model=GenerateResult)
def generate_paraphrase(body: GenerateParaphraseRequest):
    if not gen:
        raise HTTPException(400, "LLM not configured. Set OPENAI_API_KEY.")
    topic_name = ""
    if body.topic_id:
        topic = storage.topic_get(body.topic_id)
        topic_name = topic["name"] if topic else ""
    variants = gen.generate_paraphrase(body.text, topic_name)
    # Auto-analyze all generated text for topic suggestions
    all_text = " ".join(v["text_en"] for v in variants) + " " + body.text
    all_text = all_text[:500]
    existing = storage.topic_list()
    suggestion = suggest_topic(all_text, existing)
    return GenerateResult(
        sentences=[GeneratedSentence(**v) for v in variants],
        topic_suggestion=suggestion,
    )


@app.post("/api/generate/template", response_model=GenerateResult)
def generate_template(body: GenerateTemplateRequest):
    if not gen:
        raise HTTPException(400, "LLM not configured. Set OPENAI_API_KEY.")
    topic_name = ""
    if body.topic_id:
        topic = storage.topic_get(body.topic_id)
        topic_name = topic["name"] if topic else ""
    result = gen.generate_template(body.text, body.pattern, topic_name)
    all_text = result["text_en"] + " " + body.text
    all_text = all_text[:500]
    existing = storage.topic_list()
    suggestion = suggest_topic(all_text, existing)
    return GenerateResult(
        sentences=[GeneratedSentence(**result)],
        topic_suggestion=suggestion,
    )


@app.get("/api/generate/patterns")
def get_patterns():
    if not gen:
        return {"patterns": {}}
    return {"patterns": gen.get_patterns()}


# ══════════════════════════════════════════════
#  TTS
# ══════════════════════════════════════════════

@app.post("/api/tts/generate")
def tts_generate(body: TtsRequest):
    if not tts:
        raise HTTPException(400, "TTS not configured. Set MIMO_API_KEY.")
    sentence = storage.sentence_get(body.sentence_id)
    if not sentence:
        raise HTTPException(404, "Sentence not found")

    path = tts.generate(
        body.sentence_id, sentence["topic_id"],
        sentence["text_en"], voice=body.voice, style=body.style,
    )
    storage.sentence_update(body.sentence_id, audio_path=path)
    return {"audio_path": path}


@app.post("/api/tts/batch")
def tts_batch(body: TtsBatchRequest):
    if not tts:
        raise HTTPException(400, "TTS not configured. Set MIMO_API_KEY.")
    sentences = storage.sentence_list_by_topic(body.topic_id)
    for s in sentences:
        try:
            path = tts.generate(s["id"], s["topic_id"], s["text_en"],
                                voice=body.voice, style=body.style)
            storage.sentence_update(s["id"], audio_path=path)
        except Exception as e:
            print(f"TTS failed for {s['id']}: {e}")
    return {"ok": True, "processed": len(sentences)}


@app.get("/api/tts/audio/{sentence_id}")
def tts_get_audio(sentence_id: str):
    sentence = storage.sentence_get(sentence_id)
    if not sentence or not sentence.get("audio_path"):
        raise HTTPException(404, "Audio not found")

    from fastapi.responses import FileResponse
    audio_file = AUDIO_DIR / sentence["topic_id"] / f"{sentence_id}.wav"
    if not audio_file.exists():
        raise HTTPException(404, "Audio file not found")
    return FileResponse(audio_file, media_type="audio/wav")


# ══════════════════════════════════════════════
#  Practice
# ══════════════════════════════════════════════

@app.post("/api/practice/start", response_model=list[SentenceOut])
def practice_start(body: PracticeStartRequest):
    return storage.practice_get_batch(
        topic_id=body.topic_id, mode=body.mode, count=body.count,
    )


@app.post("/api/practice/log")
def practice_log(body: PracticeLogRequest):
    storage.practice_log(body.sentence_id, body.mode, body.score)
    return {"ok": True}


# ══════════════════════════════════════════════
#  Search
# ══════════════════════════════════════════════

@app.get("/api/search", response_model=SearchResult)
def search(q: str = "", topic_id: str = None, source_type: str = None):
    if not q:
        return SearchResult(sentences=[], total=0)
    results = storage.search(q, topic_id=topic_id, source_type=source_type)
    return SearchResult(sentences=results, total=len(results))


# ══════════════════════════════════════════════
#  Stats
# ══════════════════════════════════════════════

@app.get("/api/stats")
def get_stats():
    return storage.get_stats()


# ══════════════════════════════════════════════
#  Static Files (Web UI)
# ══════════════════════════════════════════════

if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")


# ══════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8900))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=True)
