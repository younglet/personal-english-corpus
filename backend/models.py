"""Pydantic models for the API."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ── Topics ──

class TopicCreate(BaseModel):
    name: str
    description: str = ""


class TopicUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[List[str]] = None


class TopicOut(BaseModel):
    id: str
    name: str
    description: str
    keywords: List[str] = []
    sentence_count: int = 0
    created_at: str
    updated_at: str


class AnalyzeRequest(BaseModel):
    text: str


class AnalyzeResult(BaseModel):
    keywords: List[str]
    suggested_topic_name: str
    matched_topic_id: Optional[str] = None
    match_confidence: float = 0.0  # 0.0-1.0


# ── Sentences ──

class SentenceCreate(BaseModel):
    topic_id: str
    text_en: str
    text_original: str = ""
    text_annotated: str = ""
    source_type: str = "manual"
    parent_id: Optional[str] = None


class SentenceUpdate(BaseModel):
    text_en: Optional[str] = None
    text_original: Optional[str] = None
    text_annotated: Optional[str] = None
    in_corpus: Optional[bool] = None
    mastery: Optional[int] = None


class SentenceOut(BaseModel):
    id: str
    topic_id: str
    text_original: str
    text_en: str
    text_annotated: str
    source_type: str
    parent_id: Optional[str] = None
    audio_path: Optional[str] = None
    in_corpus: bool
    practice_count: int
    last_practiced: Optional[str] = None
    mastery: int
    created_at: str


class SentenceBatchAdd(BaseModel):
    sentences: List[SentenceCreate]


# ── Generate ──

class GenerateParaphraseRequest(BaseModel):
    text: str
    topic_id: Optional[str] = None
    source_text: str = ""


class GenerateTemplateRequest(BaseModel):
    text: str
    topic_id: Optional[str] = None
    pattern: str  # question, conditional, etc.
    source_text: str = ""


class GeneratedSentence(BaseModel):
    text_en: str
    text_annotated: str
    source_type: str


class GenerateResult(BaseModel):
    sentences: List[GeneratedSentence]
    topic_suggestion: Optional[dict] = None


# ── TTS ──

class TtsRequest(BaseModel):
    sentence_id: str
    voice: str = "Chloe"
    style: str = ""


class TtsBatchRequest(BaseModel):
    topic_id: str
    voice: str = "Chloe"
    style: str = ""


# ── Practice ──

class PracticeStartRequest(BaseModel):
    mode: str  # read, shadow, dictation, flashcard
    topic_id: Optional[str] = None
    count: int = 10


class PracticeLogRequest(BaseModel):
    sentence_id: str
    mode: str
    score: Optional[float] = None


# ── Search ──

class SearchResult(BaseModel):
    sentences: List[SentenceOut]
    total: int
