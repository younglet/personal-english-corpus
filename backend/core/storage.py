"""SQLite storage layer with FTS5 full-text search."""

import json
import os
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional


class Storage:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS topics (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                description TEXT DEFAULT '',
                keywords    TEXT DEFAULT '[]',
                created_at  TEXT NOT NULL,
                updated_at  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sentences (
                id              TEXT PRIMARY KEY,
                topic_id        TEXT NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
                text_original   TEXT DEFAULT '',
                text_en         TEXT NOT NULL,
                text_annotated  TEXT DEFAULT '',
                source_type     TEXT NOT NULL,
                parent_id       TEXT,
                audio_path      TEXT,
                in_corpus       INTEGER DEFAULT 1,
                practice_count  INTEGER DEFAULT 0,
                last_practiced  TEXT,
                mastery         INTEGER DEFAULT 0,
                created_at      TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS practice_logs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                sentence_id TEXT NOT NULL REFERENCES sentences(id) ON DELETE CASCADE,
                mode        TEXT NOT NULL,
                score       REAL,
                created_at  TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_sentences_topic ON sentences(topic_id);
            CREATE INDEX IF NOT EXISTS idx_sentences_corpus ON sentences(in_corpus);
            CREATE INDEX IF NOT EXISTS idx_sentences_source ON sentences(source_type);
            CREATE INDEX IF NOT EXISTS idx_practice_sentence ON practice_logs(sentence_id);

            -- FTS5
            CREATE VIRTUAL TABLE IF NOT EXISTS sentences_fts USING fts5(
                text_en, text_original, content='sentences', content_rowid='rowid'
            );

            -- Triggers
            CREATE TRIGGER IF NOT EXISTS sentences_ai AFTER INSERT ON sentences BEGIN
                INSERT INTO sentences_fts(rowid, text_en, text_original)
                VALUES (new.rowid, new.text_en, new.text_original);
            END;

            CREATE TRIGGER IF NOT EXISTS sentences_ad AFTER DELETE ON sentences BEGIN
                INSERT INTO sentences_fts(sentences_fts, rowid, text_en, text_original)
                VALUES ('delete', old.rowid, old.text_en, old.text_original);
            END;

            CREATE TRIGGER IF NOT EXISTS sentences_au AFTER UPDATE ON sentences BEGIN
                INSERT INTO sentences_fts(sentences_fts, rowid, text_en, text_original)
                VALUES ('delete', old.rowid, old.text_en, old.text_original);
                INSERT INTO sentences_fts(rowid, text_en, text_original)
                VALUES (new.rowid, new.text_en, new.text_original);
            END;
        """)
        self.conn.commit()

    def _uid(self) -> str:
        return "s_" + uuid.uuid4().hex[:10]

    def _now(self) -> str:
        return datetime.now().isoformat()

    # ── Topics ──

    def topic_create(self, name: str, description: str = "", keywords: list = None) -> dict:
        slug = name.lower().replace(" ", "-").replace("/", "-")[:64]
        now = self._now()
        kw = json.dumps(keywords or [], ensure_ascii=False)
        self.conn.execute(
            "INSERT INTO topics (id, name, description, keywords, created_at, updated_at) VALUES (?,?,?,?,?,?)",
            (slug, name, description, kw, now, now),
        )
        self.conn.commit()
        return self.topic_get(slug)

    def topic_get(self, topic_id: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM topics WHERE id = ?", (topic_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["keywords"] = json.loads(d["keywords"])
        d["sentence_count"] = self.conn.execute(
            "SELECT COUNT(*) FROM sentences WHERE topic_id = ? AND in_corpus = 1", (topic_id,)
        ).fetchone()[0]
        return d

    def topic_list(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM topics ORDER BY updated_at DESC").fetchall()
        return [self.topic_get(r["id"]) for r in rows]

    def topic_update(self, topic_id: str, **kwargs) -> Optional[dict]:
        sets = []
        vals = []
        if "name" in kwargs:
            sets.append("name = ?"); vals.append(kwargs["name"])
        if "description" in kwargs:
            sets.append("description = ?"); vals.append(kwargs["description"])
        if "keywords" in kwargs:
            sets.append("keywords = ?"); vals.append(json.dumps(kwargs["keywords"], ensure_ascii=False))
        if not sets:
            return self.topic_get(topic_id)
        sets.append("updated_at = ?"); vals.append(self._now())
        vals.append(topic_id)
        self.conn.execute(f"UPDATE topics SET {', '.join(sets)} WHERE id = ?", vals)
        self.conn.commit()
        return self.topic_get(topic_id)

    def topic_delete(self, topic_id: str):
        self.conn.execute("DELETE FROM topics WHERE id = ?", (topic_id,))
        self.conn.commit()

    # ── Sentences ──

    def sentence_create(self, topic_id: str, text_en: str, source_type: str = "manual",
                        text_original: str = "", text_annotated: str = "",
                        parent_id: str = None) -> dict:
        sid = self._uid()
        now = self._now()
        self.conn.execute(
            """INSERT INTO sentences (id, topic_id, text_original, text_en, text_annotated,
               source_type, parent_id, created_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (sid, topic_id, text_original, text_en, text_annotated, source_type, parent_id, now),
        )
        self.conn.commit()
        return self.sentence_get(sid)

    def sentence_get(self, sentence_id: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM sentences WHERE id = ?", (sentence_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["in_corpus"] = bool(d["in_corpus"])
        return d

    def sentence_list_by_topic(self, topic_id: str, in_corpus_only: bool = True) -> list[dict]:
        if in_corpus_only:
            rows = self.conn.execute(
                "SELECT * FROM sentences WHERE topic_id = ? AND in_corpus = 1 ORDER BY created_at",
                (topic_id,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM sentences WHERE topic_id = ? ORDER BY created_at",
                (topic_id,),
            ).fetchall()
        return [self._row_to_sentence(r) for r in rows]

    def sentence_update(self, sentence_id: str, **kwargs) -> Optional[dict]:
        sets = []
        vals = []
        for field in ["text_en", "text_original", "text_annotated", "audio_path",
                       "practice_count", "last_practiced", "mastery", "source_type",
                       "in_corpus", "parent_id"]:
            if field in kwargs:
                val = kwargs[field]
                if field == "in_corpus":
                    val = 1 if val else 0
                sets.append(f"{field} = ?"); vals.append(val)
        if not sets:
            return self.sentence_get(sentence_id)
        vals.append(sentence_id)
        self.conn.execute(f"UPDATE sentences SET {', '.join(sets)} WHERE id = ?", vals)
        self.conn.commit()
        return self.sentence_get(sentence_id)

    def sentence_delete(self, sentence_id: str):
        self.conn.execute("DELETE FROM sentences WHERE id = ?", (sentence_id,))
        self.conn.commit()

    def sentence_toggle_corpus(self, sentence_id: str) -> dict:
        row = self.sentence_get(sentence_id)
        if row:
            new_val = 0 if row["in_corpus"] else 1
            self.sentence_update(sentence_id, in_corpus=new_val)
        return self.sentence_get(sentence_id)

    def _row_to_sentence(self, row) -> dict:
        d = dict(row)
        d["in_corpus"] = bool(d["in_corpus"])
        return d

    # ── Search ──

    def search(self, query: str, topic_id: str = None, source_type: str = None,
               limit: int = 50) -> list[dict]:
        # Sanitize FTS query
        safe_query = " ".join(f'"{w}"' for w in query.split() if w)
        if not safe_query:
            return []

        sql = """
            SELECT s.* FROM sentences s
            JOIN sentences_fts fts ON s.rowid = fts.rowid
            WHERE sentences_fts MATCH ?
        """
        params = [safe_query]

        if topic_id:
            sql += " AND s.topic_id = ?"
            params.append(topic_id)
        if source_type:
            sql += " AND s.source_type = ?"
            params.append(source_type)

        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)

        rows = self.conn.execute(sql, params).fetchall()
        return [self._row_to_sentence(r) for r in rows]

    # ── Practice ──

    def practice_get_batch(self, topic_id: str = None, mode: str = "read",
                           count: int = 10) -> list[dict]:
        if topic_id:
            rows = self.conn.execute(
                """SELECT * FROM sentences
                   WHERE in_corpus = 1 AND topic_id = ?
                   ORDER BY mastery ASC, practice_count ASC
                   LIMIT ?""",
                (topic_id, count),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """SELECT * FROM sentences
                   WHERE in_corpus = 1
                   ORDER BY mastery ASC, practice_count ASC, RANDOM()
                   LIMIT ?""",
                (count,),
            ).fetchall()
        return [self._row_to_sentence(r) for r in rows]

    def practice_log(self, sentence_id: str, mode: str, score: float = None):
        self.conn.execute(
            "INSERT INTO practice_logs (sentence_id, mode, score, created_at) VALUES (?,?,?,?)",
            (sentence_id, mode, score, self._now()),
        )
        # Increment practice count
        self.conn.execute(
            "UPDATE sentences SET practice_count = practice_count + 1, last_practiced = ? WHERE id = ?",
            (self._now(), sentence_id),
        )
        self.conn.commit()

    # ── Stats ──

    def get_stats(self) -> dict:
        total_sentences = self.conn.execute(
            "SELECT COUNT(*) FROM sentences WHERE in_corpus = 1"
        ).fetchone()[0]
        total_practiced = self.conn.execute(
            "SELECT COUNT(DISTINCT sentence_id) FROM practice_logs"
        ).fetchone()[0]
        avg_mastery = self.conn.execute(
            "SELECT AVG(mastery) FROM sentences WHERE in_corpus = 1"
        ).fetchone()[0] or 0

        topic_stats = self.conn.execute("""
            SELECT t.id, t.name, COUNT(s.id) AS cnt
            FROM topics t LEFT JOIN sentences s ON t.id = s.topic_id AND s.in_corpus = 1
            GROUP BY t.id ORDER BY cnt DESC
        """).fetchall()

        return {
            "total_sentences": total_sentences,
            "total_practiced": total_practiced,
            "avg_mastery": round(avg_mastery, 2),
            "topics": [dict(r) for r in topic_stats],
        }
