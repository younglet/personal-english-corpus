"""Sentence generator — paraphrase & template-based variants."""

import json
import os
import re
from openai import OpenAI


class SentenceGenerator:
    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.client = None
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    # ── Strategy A: Paraphrase (same meaning, 4 variants) ──

    PARAPHRASE_PROMPT = """You are an American English speaking coach.

Given a statement about a specific topic, generate 4 natural spoken English variants
that express the SAME core meaning in different ways:

1. **long1**: A complete, formal, explanatory long sentence.
2. **long2**: Another long sentence from a different angle, more conversational.
3. **short1**: 2-3 short punchy sentences together.
4. **short2**: 2-3 different short sentences from yet another angle.

Rules:
- All sentences must sound NATURAL in spoken American English.
- Keep the core meaning but vary vocabulary, structure, and perspective.
- For short variants, separate sentences with " | ".
- Add pronunciation annotations: **bold** stressed words, UPPERCASE stressed syllables.
  Example: "**WHALE** RObo**₍t₎** **‿** is **‿** a **CHI**nese **‿** edu**CA**tional **RO**botics **BRAND**"

Output ONLY valid JSON, no markdown, no explanation:
{{
  "long1": "...",
  "long2": "...",
  "short1": "...|...|...",
  "short2": "...|...|..."
}}

Topic: {topic_name}
Statement: {source_text}"""

    def generate_paraphrase(self, text: str, topic_name: str = "") -> list[dict]:
        """Generate 4 paraphrase variants. Returns list of {text_en, text_annotated, source_type}."""
        if not self.client:
            return self._fallback_paraphrase(text)

        prompt = self.PARAPHRASE_PROMPT.format(
            topic_name=topic_name or "general",
            source_text=text,
        )

        try:
            resp = self.client.chat.completions.create(
                model=os.environ.get("LLM_MODEL", "deepseek-chat"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8,
                max_tokens=800,
            )
            content = resp.choices[0].message.content.strip()
            # Strip markdown code fences
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
            data = json.loads(content)

            results = []

            # long1, long2
            for key, stype in [("long1", "paraphrase_long1"), ("long2", "paraphrase_long2")]:
                raw = data.get(key, "")
                if raw:
                    results.append({
                        "text_en": self._strip_annotations(raw),
                        "text_annotated": raw,
                        "source_type": stype,
                    })

            # short1, short2 — split by " | "
            for key, stype in [("short1", "paraphrase_short1"), ("short2", "paraphrase_short2")]:
                raw = data.get(key, "")
                if raw:
                    parts = [p.strip() for p in raw.split("|") if p.strip()]
                    for part in parts:
                        results.append({
                            "text_en": self._strip_annotations(part),
                            "text_annotated": part,
                            "source_type": stype,
                        })

            return results
        except Exception as e:
            print(f"LLM generation failed: {e}")
            return self._fallback_paraphrase(text)

    # ── Strategy B: Template transform ──

    TEMPLATE_PROMPT = """You are an American English coach. Rewrite this statement
into a specific sentence pattern while keeping the core meaning.

Pattern: {pattern_name} ({pattern_desc})
Example: {pattern_example}

Topic: {topic_name}
Statement: {source_text}

Output ONLY the rewritten sentence with pronunciation annotations
(**bold** stressed words, UPPERCASE stressed syllables).
No markdown, no explanation. Just the annotated sentence."""

    PATTERNS = {
        "question": {
            "name": "疑问句",
            "desc": "A natural question where the answer is the original statement",
            "example": "What makes this approach effective for teaching children?",
        },
        "negative": {
            "name": "否定句",
            "desc": "A negative statement expressing the opposite",
            "example": "This isn't just about coding — it's about thinking.",
        },
        "exclamation": {
            "name": "感叹句",
            "desc": "An exclamatory sentence expressing enthusiasm about the topic",
            "example": "What an incredible way to teach programming!",
        },
        "conditional": {
            "name": "条件句",
            "desc": "An if/when/unless conditional sentence",
            "example": "If you use hands-on robotics, kids learn programming much faster.",
        },
        "comparative": {
            "name": "比较句",
            "desc": "A comparative sentence showing contrast",
            "example": "This method is far more engaging than traditional screen-based coding.",
        },
        "passive": {
            "name": "被动句",
            "desc": "A passive voice construction",
            "example": "The robot kits are designed to be assembled by children aged 6-15.",
        },
        "perfect": {
            "name": "完成时",
            "desc": "A sentence using present perfect or past perfect tense",
            "example": "We've already seen how effective hands-on learning can be.",
        },
        "subjunctive": {
            "name": "虚拟语气",
            "desc": "A subjunctive mood expressing hypothetical situations",
            "example": "If I were teaching programming, I'd definitely use these robot kits.",
        },
        "emphasis": {
            "name": "强调句",
            "desc": "An emphatic sentence using 'it is...that' or 'what...is'",
            "example": "What really matters is that children can see their code come to life.",
        },
        "inversion": {
            "name": "倒装句",
            "desc": "Inverted sentence structure for stronger expression",
            "example": "Not only does it teach coding, but it also builds engineering intuition.",
        },
    }

    def generate_template(self, text: str, pattern: str, topic_name: str = "") -> dict:
        """Generate a template-transformed sentence. Returns {text_en, text_annotated, source_type}."""
        if not self.client or pattern not in self.PATTERNS:
            return self._fallback_template(text, pattern)

        pat = self.PATTERNS[pattern]
        prompt = self.TEMPLATE_PROMPT.format(
            pattern_name=pat["name"],
            pattern_desc=pat["desc"],
            pattern_example=pat["example"],
            topic_name=topic_name or "general",
            source_text=text,
        )

        try:
            resp = self.client.chat.completions.create(
                model=os.environ.get("LLM_MODEL", "deepseek-chat"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8,
                max_tokens=300,
            )
            content = resp.choices[0].message.content.strip()
            content = re.sub(r"^```\s*", "", content)
            content = re.sub(r"\s*```$", "", content)

            return {
                "text_en": self._strip_annotations(content),
                "text_annotated": content,
                "source_type": f"template_{pattern}",
            }
        except Exception as e:
            print(f"Template generation failed: {e}")
            return self._fallback_template(text, pattern)

    def get_patterns(self) -> dict:
        return {
            k: {"name": v["name"], "desc": v["desc"], "example": v["example"]}
            for k, v in self.PATTERNS.items()
        }

    # ── Helpers ──

    def _strip_annotations(self, text: str) -> str:
        """Remove pronunciation annotations for clean text."""
        text = re.sub(r"\*\*", "", text)
        text = re.sub(r"₍[a-z]₎", "", text)
        text = re.sub(r"‿", "", text)
        text = re.sub(r"\s*/\s*", ", ", text)
        return re.sub(r"\s+", " ", text).strip()

    def _fallback_paraphrase(self, text: str) -> list[dict]:
        """Fallback when LLM unavailable — provide generic English templates."""
        return [
            {"text_en": f"Let me explain this concept: {text}. It plays an important role in modern technology and education.",
             "text_annotated": "", "source_type": "paraphrase_long1"},
            {"text_en": f"Here's another way to think about it — {text}. This approach has proven effective in real-world applications.",
             "text_annotated": "", "source_type": "paraphrase_long2"},
            {"text_en": f"This is a key idea. It matters because it solves a real problem. Many people find it useful.",
             "text_annotated": "", "source_type": "paraphrase_short1"},
            {"text_en": f"Think about this carefully. The impact is significant. Results speak for themselves.",
             "text_annotated": "", "source_type": "paraphrase_short2"},
        ]

    def _fallback_template(self, text: str, pattern: str) -> dict:
        """Basic fallback template."""
        templates = {
            "question": f"What is the main idea behind {text}?",
            "negative": f"This isn't just about the surface — {text} goes deeper.",
            "exclamation": f"How fascinating that {text}!",
            "conditional": f"If we consider this carefully, {text}.",
        }
        t = templates.get(pattern, text)
        return {"text_en": t, "text_annotated": t, "source_type": f"template_{pattern}"}
