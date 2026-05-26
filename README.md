# Personal English Corpus 📚

> 你的英文世界分身 — 个人化口语语料库系统

以用户真实生活/工作为锚点，所有语料对你有意义、值得练习甚至背诵。

---

## 🚀 快速启动

```bash
cd ~/Documents/projects/personal-english-corpus

# 设置环境变量（一次性）
export PYTHONPATH=.
export MIMO_API_KEY="sk-ctoqjzj..."
export OPENAI_API_KEY="sk-8331a414..."
export OPENAI_BASE_URL="https://api.deepseek.com/v1"

# 启动
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8900
```

浏览器打开 **http://localhost:8900**

---

## ✨ 核心功能

| 功能 | 说明 |
|------|------|
| 🏷️ **Topic 自动分析** | 粘贴文本 → jieba 分词 → 推荐已有 topic + 建议新建，多选勾选 |
| ✨ **句子生成** | DeepSeek LLM — 策略A(同义4变体) + 策略B(10种句式套用) |
| 🔊 **TTS 朗读** | Xiaomi MiMo TTS — Chloe/Mia/Milo/Dean，逐句生成 + 缓存 |
| 📖 **4种练习模式** | 朗读 / 影子跟读 / 听写 / 闪卡 |
| 🔍 **全文检索** | SQLite FTS5 搜索引擎 |
| 💾 **选择性入库** | 生成句子后勾选入库，不想要的直接丢弃 |

---

## 🏗️ 技术架构

```
         Browser (Vue 3 SPA)       CLI (Python)
              │                        │
              ▼                        ▼
     ┌────────────────────────────────────┐
     │     FastAPI Backend (:8900)         │
     │                                    │
     │  /api/topics/*     Topic CRUD       │
     │  /api/sentences/*  Sentence CRUD    │
     │  /api/generate/*   LLM 句子生成      │
     │  /api/tts/*        MiMo TTS         │
     │  /api/search/*     FTS5 全文搜索     │
     │  /api/practice/*   练习模式          │
     └────────────────────────────────────┘
                      │
     ┌────────────────┴────────────────┐
     │  SQLite + FTS5  │  Audio *.wav   │
     │  corpus.db       │  corpus/audio/ │
     └─────────────────┴───────────────┘
```

**技术栈**: Python FastAPI / Vue 3 CDN / SQLite FTS5 / Xiaomi MiMo TTS / DeepSeek LLM / jieba

---

## 📂 项目结构

```
personal-english-corpus/
├── backend/
│   ├── main.py               # FastAPI app + 路由
│   ├── models.py             # Pydantic 模型
│   └── core/
│       ├── storage.py        # SQLite + FTS5
│       ├── topic_engine.py   # jieba 分词 + 话题推荐
│       ├── sentence_gen.py   # LLM 句子生成（策略A+B）
│       └── tts_engine.py     # MiMo TTS + 缓存
├── web/
│   ├── index.html            # Vue 3 SPA
│   ├── css/style.css
│   └── js/app.js
├── cli/main.py               # CLI 客户端
├── corpus/                   # 数据（SQLite + 音频）
├── docs/schema.md            # 数据库设计文档
└── requirements.txt
```

---

## 🎯 句子生成策略

### 策略 A：同义多角度 (Paraphrase)

同一含义 → 4 种自然口语变体：长句1、长句2、短句组合1、短句组合2

### 策略 B：模板套用 (Template)

| 句式 | 示例 |
|------|------|
| 疑问句 | What is...? How does...? |
| 否定句 | This isn't just about... |
| 感叹句 | What a...! How...! |
| 条件句 | If..., then... |
| 比较句 | ... is more ... than... |
| 被动句 | ... is designed to... |
| 完成时 | I have been... |
| 虚拟语气 | If I were..., I would... |
| 强调句 | It is ... that... |
| 倒装句 | Not only..., but also... |

---

## 🎤 音色选择

| Voice ID | 描述 |
|----------|------|
| Chloe | 美式女声（默认） |
| Mia | 美式女声 |
| Milo | 美式男声 |
| Dean | 美式男声 |

---

## 📖 练习模式

| 模式 | 说明 |
|------|------|
| 📖 Read Along | 显示句子 + 播放音频 → 跟读 |
| 🎙️ Shadow | 播放音频 → 同步跟读 |
| ✍️ Dictation | 播放音频 → 键入 → 对比正确率 |
| 🃏 Flashcard | 提示 → 回忆英文 → 翻转 → 自评 |

---

## 💾 数据模型

```sql
topics (id, name, description, keywords JSON, created_at, updated_at)
sentences (id, topic_id FK, text_original, text_en, text_annotated,
           source_type, parent_id, audio_path, in_corpus,
           practice_count, last_practiced, mastery 0-4, created_at)
practice_logs (id, sentence_id FK, mode, score, created_at)
sentences_fts (FTS5 virtual table on text_en + text_original)
```

---

## 🔧 CLI 命令

```bash
pec topic list / create / analyze
pec corpus list / add
pec generate "text" --mode paraphrase --save
pec tts --topic xxx --all
pec practice --mode shadow --topic xxx
pec search "keyword"
pec stats
```

---

## 🧩 关联 Skills

| Skill | 路径 | 说明 |
|-------|------|------|
| spoken-english-coach | `~/.pi/agent/skills/spoken-english-coach/` | 口语材料 + 发音标注 |
| minimax-tts | `~/.pi/agent/skills/minimax-tts/` | Minimax TTS 朗读 |
| mimo-tts | `~/.pi/agent/skills/mimo-tts/` | Xiaomi MiMo TTS 朗读 |

---

## 🚧 环境变量

| 变量 | 说明 |
|------|------|
| `MIMO_API_KEY` | Xiaomi MiMo API Key |
| `OPENAI_API_KEY` | DeepSeek API Key |
| `OPENAI_BASE_URL` | `https://api.deepseek.com/v1` |
| `PORT` | 服务端口（默认 8900） |
| `LLM_MODEL` | LLM 模型名（默认 `deepseek-chat`） |

---

*项目路径: ~/Documents/projects/personal-english-corpus/*
*最后更新: 2026-05-26*
