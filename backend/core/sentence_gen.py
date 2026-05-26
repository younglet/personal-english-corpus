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

    # ── Strategy A: Paraphrase ──

    PARAPHRASE_PROMPT = """You are an American English pronunciation coach.

Rewrite this statement into 4 natural spoken English variants expressing the SAME meaning. Input may be Chinese — translate to English.

For each sentence, ADD pronunciation annotations for spoken American English:
- **BOLD** the entire stressed word and UPPERCASE the stressed syllable (e.g. **COM**puter, edu**CA**tion)
- Add ‿ between words that naturally link in speech (e.g. kind‿of, turns‿into)
- Add ₍t₎ ₍d₎ ₍k₎ ₍g₎ ₍p₎ ₍b₎ for unreleased stops at word-final position before consonant
  (e.g. produc₍t₎ design, rapi₍d₎ coding)
- Add / for thought group pauses (e.g. First of all, / let me explain)

Output format (EXACTLY this, no JSON, no markdown):

LONG1: <annotated sentence>
LONG2: <annotated sentence>
SHORT1: <part1> | <part2> | <part3>
SHORT2: <part1> | <part2> | <part3>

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
            content = re.sub(r"^```[\s\S]*?\n", "", content)
            content = re.sub(r"```$", "", content)

            # Parse tagged format: LONG1: ... / SHORT1: ...
            result_map = {}
            for m in re.finditer(r'(LONG1|LONG2|SHORT1|SHORT2):\s*(.+?)(?=\n(?:LONG|SHORT)|$)', content, re.DOTALL):
                result_map[m.group(1).lower()] = m.group(2).strip()

            results = []
            for key, stype in [("long1", "paraphrase_long1"), ("long2", "paraphrase_long2")]:
                raw = result_map.get(key, "")
                if raw:
                    results.append({
                        "text_en": self._strip_annotations(raw),
                        "text_annotated": raw,
                        "source_type": stype,
                    })
            for key, stype in [("short1", "paraphrase_short1"), ("short2", "paraphrase_short2")]:
                raw = result_map.get(key, "")
                if raw:
                    for part in raw.split("|"):
                        part = part.strip()
                        if part:
                            results.append({
                                "text_en": self._strip_annotations(part),
                                "text_annotated": part,
                                "source_type": stype,
                            })
            return results

            return results
        except Exception as e:
            print(f"LLM generation failed: {e}")
            return self._fallback_paraphrase(text)

    # ── Strategy B: Template transform ──

    TEMPLATE_PROMPT = """Rewrite this into the given sentence pattern. Input may be Chinese — translate to English. Add pronunciation annotations:
- **BOLD** the stressed word, UPPERCASE the stressed syllable
- Add ‿ for linking, ₍t₎ ₍d₎ etc. for unreleased stops, / for thought groups

Pattern: {pattern_name} ({pattern_desc})
Example: {pattern_example}

Output ONLY the annotated sentence, nothing else.

Topic: {topic_name}
Statement: {source_text}"""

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
            # Remove any markdown quotes or extra wrapping
            content = content.strip('"').strip()

            clean = self._strip_annotations(content)
            return {
                "text_en": clean,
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
        """Remove pronunciation annotations for clean TTS text."""
        text = re.sub(r"\*\*", "", text)
        text = re.sub(r"₍[a-z]₎", "", text)
        text = re.sub(r"‿", "", text)
        text = re.sub(r"\s*/\s*", ", ", text)
        text = re.sub(r"\s+", " ", text).strip()
        # Normalize stress-induced uppercase: DEploy→Deploy, MICrocontroller→Microcontroller
        words = []
        for w in text.split():
            if re.search(r'[A-Z]{2,}', w) and len(w) > 2:
                w = w[0].upper() + w[1:].lower()
            elif re.search(r'[a-z][A-Z]', w):
                w = w[0].upper() + w[1:].lower()
            words.append(w)
        return " ".join(words)

    def _fallback_paraphrase(self, text: str) -> list[dict]:
        """Fallback when LLM unavailable."""
        return [
            {"text_en": f"This topic covers important concepts that are widely discussed in the field.",
             "text_annotated": "", "source_type": "paraphrase_long1"},
            {"text_en": f"From another perspective, this subject has significant implications for practitioners and learners alike.",
             "text_annotated": "", "source_type": "paraphrase_long2"},
            {"text_en": f"This is a key idea worth exploring. It connects to real-world applications. Understanding it makes a difference.",
             "text_annotated": "", "source_type": "paraphrase_short1"},
            {"text_en": f"Think about this more deeply. The underlying principles are universal. Apply them and see results.",
             "text_annotated": "", "source_type": "paraphrase_short2"},
        ]

    def _fallback_template(self, text: str, pattern: str) -> dict:
        templates = {
            "question": f"What is the key idea behind this topic?",
            "negative": f"This goes beyond surface-level understanding.",
            "exclamation": f"What an interesting and important topic!",
            "conditional": f"If we examine this carefully, the implications are significant.",
        }
        t = templates.get(pattern, f"This is related to the core topic.")
        return {"text_en": t, "text_annotated": "", "source_type": f"template_{pattern}"}
