"""TTS engine — wraps MiMo TTS API with local audio caching."""

import base64
import os
from pathlib import Path

from openai import OpenAI

BASE_URL = "https://api.xiaomimimo.com/v1"
DEFAULT_MODEL = "mimo-v2.5-tts"
DEFAULT_VOICE = "Chloe"


class TtsEngine:
    def __init__(self, api_key: str, audio_dir: str):
        self.api_key = api_key
        self.audio_dir = Path(audio_dir)
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self.client = OpenAI(api_key=api_key, base_url=BASE_URL)

    def generate(self, sentence_id: str, topic_id: str, text: str,
                 voice: str = DEFAULT_VOICE, style: str = "") -> str:
        """Generate audio for a sentence. Returns relative audio path. Cached."""
        # Cache path
        topic_dir = self.audio_dir / topic_id
        topic_dir.mkdir(parents=True, exist_ok=True)
        audio_file = topic_dir / f"{sentence_id}.wav"
        rel_path = f"audio/{topic_id}/{sentence_id}.wav"

        if audio_file.exists():
            return rel_path

        # Build prompt
        assistant_content = text
        if style:
            assistant_content = f"({style}){text}"

        user_content = ""
        if voice in ("Mia", "Chloe", "Milo", "Dean"):
            user_content = "Natural, expressive American English. Clear pronunciation."

        completion = self.client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=[
                {"role": "user", "content": user_content},
                {"role": "assistant", "content": assistant_content},
            ],
            audio={"format": "wav", "voice": voice},
        )

        message = completion.choices[0].message
        audio_data = getattr(message, "audio", None)
        if audio_data is None:
            raise RuntimeError(f"No audio data for sentence {sentence_id}")

        audio_bytes = base64.b64decode(audio_data.data)
        audio_file.write_bytes(audio_bytes)
        return rel_path

    def batch_generate(self, sentences: list[dict], voice: str = DEFAULT_VOICE,
                       style: str = "") -> list[str]:
        """Generate audio for multiple sentences. Returns list of paths."""
        results = []
        for s in sentences:
            try:
                path = self.generate(
                    s["id"], s["topic_id"], s["text_en"],
                    voice=voice, style=style,
                )
                results.append(path)
            except Exception as e:
                print(f"TTS failed for {s['id']}: {e}")
                results.append(None)
        return results

    def get_audio_path(self, topic_id: str, sentence_id: str) -> str:
        return f"audio/{topic_id}/{sentence_id}.wav"

    def has_audio(self, topic_id: str, sentence_id: str) -> bool:
        p = self.audio_dir / topic_id / f"{sentence_id}.wav"
        return p.exists()
