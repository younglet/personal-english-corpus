"""Topic analysis engine — extract keywords from text."""

import re
import jieba

# Common English stop words
STOP_WORDS_EN = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "shall",
    "should", "may", "might", "must", "can", "could", "i", "you", "he",
    "she", "it", "we", "they", "me", "him", "her", "us", "them", "my",
    "your", "his", "its", "our", "their", "this", "that", "these", "those",
    "of", "in", "to", "for", "on", "with", "at", "by", "from", "as",
    "into", "about", "like", "through", "after", "over", "between", "out",
    "against", "during", "without", "before", "under", "around", "among",
    "and", "but", "or", "so", "because", "if", "when", "where", "how",
    "all", "each", "every", "both", "few", "more", "most", "other", "some",
    "such", "no", "nor", "not", "only", "own", "same", "than", "too",
    "very", "just", "also", "now", "then", "here", "there", "up", "down",
}

# Common Chinese stop words
STOP_WORDS_ZH = {
    "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "他", "她", "它", "们", "那", "些",
    "什么", "怎么", "如何", "为什么", "可以", "这个", "那个", "所以", "因为",
    "但是", "然后", "如果", "虽然", "而且", "还是", "只是", "已经", "把",
    "被", "让", "向", "从", "对", "与", "或", "等", "及", "等",
    "一下", "以及", "还有", "及其", "其中", "这种", "那种", "各种",
    "来说", "来讲", "而言", "介绍", "主要", "内容",
}


def extract_keywords(text: str, top_n: int = 5) -> list[str]:
    """Extract top N keywords from mixed Chinese/English text using jieba + frequency."""
    # Separate Chinese and English
    words = []

    # Chinese segmentation
    chinese_parts = re.findall(r"[\u4e00-\u9fff]+", text)
    for part in chinese_parts:
        segs = jieba.cut(part)
        for w in segs:
            w = w.strip()
            if w and len(w) >= 2 and w not in STOP_WORDS_ZH:
                words.append(w)

    # English words
    english_parts = re.findall(r"[a-zA-Z]{3,}", text)
    for w in english_parts:
        wl = w.lower()
        if wl not in STOP_WORDS_EN:
            words.append(wl)

    # Count frequency
    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1

    # Sort by frequency, return top N
    sorted_words = sorted(freq.items(), key=lambda x: -x[1])
    return [w for w, _ in sorted_words[:top_n]]


def suggest_topic(text: str, existing_topics: list[dict]) -> dict:
    """Analyze text and suggest matching topics + new topic options."""
    keywords = extract_keywords(text, top_n=8)

    result = {
        "keywords": keywords,
        "matched_topics": [],    # [{id, name, score}]
        "suggested_new": [],     # ["name1", "name2"]
    }

    if not keywords:
        result["suggested_new"] = ["general"]
        return result

    # Score all existing topics
    scored = []
    for topic in existing_topics:
        topic_kw = set(topic.get("keywords", []))
        if not topic_kw:
            continue
        match_kw = topic_kw & set(keywords)
        score = len(match_kw) / max(len(topic_kw), 1)
        if score >= 0.15:
            scored.append({"id": topic["id"], "name": topic["name"], "score": round(score, 2)})

    scored.sort(key=lambda x: -x["score"])
    result["matched_topics"] = scored[:5]

    # Generate new topic name suggestions (2-3 variants)
    names = []
    if len(keywords) >= 2:
        names.append(" ".join(keywords[:2]).title().replace(" ", "-"))
    if len(keywords) >= 1:
        names.append(keywords[0].title().replace(" ", "-"))
    if len(keywords) >= 3:
        names.append(" ".join(keywords[1:3]).title().replace(" ", "-"))
    # Deduplicate
    seen = set()
    unique = []
    for n in names:
        if n.lower() not in seen:
            seen.add(n.lower())
            unique.append(n)
    result["suggested_new"] = unique[:3]

    return result
