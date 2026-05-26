# Personal English Corpus — SQLite Schema

## ER Diagram

```
┌──────────┐       ┌───────────────┐       ┌───────────────┐
│  topics  │──1:N──│  sentences    │──1:N──│ practice_logs │
└──────────┘       └───────────────┘       └───────────────┘
     │                     │
     │ PK: id              │ PK: id
     │     name            │ FK: topic_id → topics.id
     │     description     │     text_original
     │     keywords (JSON) │     text_en
     │     created_at      │     text_annotated
     │     updated_at      │     source_type
                           │     parent_id
                           │     audio_path
                           │     in_corpus
                           │     practice_count
                           │     last_practiced
                           │     mastery (0-4)
                           │     created_at
                                         │
                                         │ FK: sentence_id → sentences.id
                                         │     mode
                                         │     score
                                         │     created_at
```

## DDL

```sql
-- ====== 建表 ======

CREATE TABLE topics (
    id          TEXT PRIMARY KEY,      -- slug: "whale-robot"
    name        TEXT NOT NULL,         -- 显示名
    description TEXT DEFAULT '',
    keywords    TEXT DEFAULT '[]',     -- JSON: ["robot","education"]
    created_at  TEXT NOT NULL,         -- ISO 8601
    updated_at  TEXT NOT NULL
);

CREATE TABLE sentences (
    id              TEXT PRIMARY KEY,      -- "s_<uuid_short>"
    topic_id        TEXT NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    text_original   TEXT DEFAULT '',       -- 用户原始输入
    text_en         TEXT NOT NULL,         -- 英文句子
    text_annotated  TEXT DEFAULT '',       -- 发音标注版
    source_type     TEXT NOT NULL,         -- 见枚举
    parent_id       TEXT,                  -- 可选：来源句子 ID
    audio_path      TEXT,                  -- "audio/<topic>/<id>.wav"
    in_corpus       INTEGER DEFAULT 1,     -- 1=在库 0=已移除
    practice_count  INTEGER DEFAULT 0,
    last_practiced  TEXT,
    mastery         INTEGER DEFAULT 0,     -- 0=未练 1=生疏 2=一般 3=熟练 4=精通
    created_at      TEXT NOT NULL
);

CREATE TABLE practice_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sentence_id TEXT NOT NULL REFERENCES sentences(id) ON DELETE CASCADE,
    mode        TEXT NOT NULL,             -- read|shadow|dictation|flashcard
    score       REAL,                      -- 听写正确率 (0.0-1.0)
    created_at  TEXT NOT NULL
);

-- ====== 索引 ======

CREATE INDEX idx_sentences_topic       ON sentences(topic_id);
CREATE INDEX idx_sentences_in_corpus   ON sentences(in_corpus);
CREATE INDEX idx_sentences_source      ON sentences(source_type);
CREATE INDEX idx_sentences_mastery     ON sentences(mastery);
CREATE INDEX idx_practice_sentence     ON practice_logs(sentence_id);
CREATE INDEX idx_practice_mode         ON practice_logs(mode);

-- ====== 全文搜索 (FTS5) ======

CREATE VIRTUAL TABLE sentences_fts USING fts5(
    text_en,
    text_original,
    content='sentences',
    content_rowid='rowid'
);

-- 触发器：自动同步 FTS
CREATE TRIGGER sentences_ai AFTER INSERT ON sentences BEGIN
    INSERT INTO sentences_fts(rowid, text_en, text_original)
    VALUES (new.rowid, new.text_en, new.text_original);
END;

CREATE TRIGGER sentences_ad AFTER DELETE ON sentences BEGIN
    INSERT INTO sentences_fts(sentences_fts, rowid, text_en, text_original)
    VALUES ('delete', old.rowid, old.text_en, old.text_original);
END;

CREATE TRIGGER sentences_au AFTER UPDATE ON sentences BEGIN
    INSERT INTO sentences_fts(sentences_fts, rowid, text_en, text_original)
    VALUES ('delete', old.rowid, old.text_en, old.text_original);
    INSERT INTO sentences_fts(rowid, text_en, text_original)
    VALUES (new.rowid, new.text_en, new.text_original);
END;
```

## source_type 枚举

| 值 | 含义 |
|----|------|
| `manual` | 用户手动输入 |
| `paraphrase_long1` | 同义长句1 |
| `paraphrase_long2` | 同义长句2 |
| `paraphrase_short1` | 同义短句组合1 |
| `paraphrase_short2` | 同义短句组合2 |
| `template_question` | 疑问句式 |
| `template_negative` | 否定句式 |
| `template_exclamation` | 感叹句式 |
| `template_conditional` | 条件句式 |
| `template_comparative` | 比较句式 |
| `template_passive` | 被动句式 |
| `template_perfect` | 完成时态 |
| `template_subjunctive` | 虚拟语气 |
| `template_emphasis` | 强调句式 |
| `template_inversion` | 倒装句式 |

## 常用查询

```sql
-- 按 topic 列出语料
SELECT * FROM sentences
WHERE topic_id = ? AND in_corpus = 1
ORDER BY created_at;

-- 全文搜索
SELECT s.* FROM sentences s
JOIN sentences_fts fts ON s.rowid = fts.rowid
WHERE sentences_fts MATCH ?
  AND s.in_corpus = 1;

-- 练习：抽取特定 topic 的未掌握句子
SELECT * FROM sentences
WHERE topic_id = ? AND in_corpus = 1
ORDER BY mastery ASC, practice_count ASC
LIMIT ?;

-- 统计：每个 topic 的句子数 + 掌握度
SELECT t.name, COUNT(*) AS total,
       AVG(s.mastery) AS avg_mastery
FROM topics t JOIN sentences s ON t.id = s.topic_id
WHERE s.in_corpus = 1
GROUP BY t.id;
```
