#!/usr/bin/env python3
"""Personal English Corpus — CLI client."""

import argparse
import json
import os
import sys
import webbrowser
from pathlib import Path

import requests

API_BASE = os.environ.get("PEC_API", "http://localhost:8900")


def api(method, path, **kwargs):
    url = f"{API_BASE}{path}"
    resp = requests.request(method, url, **kwargs)
    if not resp.ok:
        print(f"Error: {resp.status_code} — {resp.text}", file=sys.stderr)
        sys.exit(1)
    return resp.json() if resp.text else {}


def cmd_server(args):
    """Start the backend server."""
    import subprocess
    backend_dir = Path(__file__).resolve().parent.parent / "backend"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent)
    port = args.port or 8900
    env["PORT"] = str(port)

    print(f"Starting Personal English Corpus on http://localhost:{port}")
    if not args.no_browser:
        webbrowser.open(f"http://localhost:{port}")

    subprocess.run(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", str(port)],
        cwd=str(Path(__file__).resolve().parent.parent),
        env=env,
    )


def cmd_topic_list(args):
    topics = api("GET", "/api/topics")
    if not topics:
        print("No topics yet. Create one with: pec topic create <name>")
        return
    for t in topics:
        print(f"  [{t['id']}] {t['name']}  ({t['sentence_count']} sentences)")


def cmd_topic_create(args):
    t = api("POST", "/api/topics", json={"name": args.name, "description": args.description or ""})
    print(f"Created: [{t['id']}] {t['name']}")


def cmd_topic_analyze(args):
    result = api("POST", "/api/topics/analyze", json={"text": args.text})
    print(f"Keywords: {', '.join(result['keywords'])}")
    print(f"Suggested topic: {result['suggested_topic_name']}")
    if result['matched_topic_id']:
        print(f"Matched existing: [{result['matched_topic_id']}] (confidence: {result['match_confidence']})")


def cmd_corpus_list(args):
    topic_id = args.topic
    sentences = api("GET", f"/api/topics/{topic_id}/sentences") if topic_id else []
    if not sentences:
        print("No sentences. Add with: pec corpus add ...")
        return
    for s in sentences:
        audio = " 🔊" if s.get("audio_path") else ""
        print(f"  [{s['id']}] {s['text_en'][:80]}{'...' if len(s['text_en'])>80 else ''}{audio}")


def cmd_corpus_add(args):
    s = api("POST", "/api/sentences", json={
        "topic_id": args.topic,
        "text_en": args.text,
        "text_original": args.original or "",
        "source_type": "manual",
    })
    print(f"Added: [{s['id']}] {s['text_en'][:60]}...")


def cmd_generate(args):
    topic_id = args.topic
    if args.mode == "paraphrase":
        result = api("POST", "/api/generate/paraphrase", json={"text": args.text, "topic_id": topic_id, "source_text": args.text})
    elif args.mode == "template":
        result = api("POST", "/api/generate/template", json={"text": args.text, "topic_id": topic_id, "pattern": args.pattern, "source_text": args.text})
    else:
        print(f"Unknown mode: {args.mode}", file=sys.stderr)
        sys.exit(1)

    for s in result["sentences"]:
        print(f"  [{s['source_type']}] {s['text_en']}")
        print()

    # Ask to save
    if args.save:
        data = [{
            "topic_id": topic_id,
            "text_en": s["text_en"],
            "text_annotated": s.get("text_annotated", ""),
            "source_type": s["source_type"],
        } for s in result["sentences"]]
        api("POST", "/api/sentences/batch", json={"sentences": data})
        print("Saved to corpus.")


def cmd_tts(args):
    if args.all and args.topic:
        api("POST", "/api/tts/batch", json={"topic_id": args.topic, "voice": args.voice or "Chloe"})
        print(f"TTS batch started for topic: {args.topic}")
    elif args.sentence:
        api("POST", "/api/tts/generate", json={"sentence_id": args.sentence, "voice": args.voice or "Chloe"})
        print(f"TTS generated for: {args.sentence}")
    else:
        print("Use --sentence <id> or --topic <id> --all")


def cmd_practice(args):
    result = api("POST", "/api/practice/start", json={
        "mode": args.mode,
        "topic_id": args.topic or None,
        "count": args.count,
    })
    sentences = result
    print(f"Starting {args.mode} practice — {len(sentences)} sentences\n")

    for i, s in enumerate(sentences):
        print(f"[{i+1}/{len(sentences)}]")
        if args.mode == "read":
            print(f"  {s['text_en']}")
            input("  Press Enter for next...")
        elif args.mode == "shadow":
            print(f"  (Listen and repeat)")
            print(f"  {s['text_en']}")
            input("  Press Enter...")
        elif args.mode == "flashcard":
            hint = s.get("text_original", "") or f"Topic: {s['topic_id']}"
            print(f"  Hint: {hint}")
            input("  Press Enter to reveal...")
            print(f"  → {s['text_en']}")
            rating = input("  Rate (1-4): ")
        print()

    print("Practice complete!")


def cmd_search(args):
    result = api("GET", "/api/search", params={"q": args.query, "topic_id": args.topic or ""})
    print(f"Found {result['total']} results:\n")
    for s in result["sentences"]:
        print(f"  [{s['topic_id']}] {s['text_en'][:100]}")


def cmd_stats(args):
    stats = api("GET", "/api/stats")
    print(f"Total sentences:  {stats['total_sentences']}")
    print(f"Practiced:        {stats['total_practiced']}")
    print(f"Avg mastery:      {stats['avg_mastery']}/4")
    print()
    print("By topic:")
    for t in stats.get("topics", []):
        print(f"  {t['name']}: {t['cnt']} sentences")


def main():
    parser = argparse.ArgumentParser(description="Personal English Corpus CLI")
    sub = parser.add_subparsers(dest="command")

    # server
    p = sub.add_parser("server", help="Start backend + web server")
    p.add_argument("--port", type=int, default=8900)
    p.add_argument("--no-browser", action="store_true")

    # topic
    p = sub.add_parser("topic", help="Topic management")
    p.add_argument("action", choices=["list", "create", "analyze"])
    p.add_argument("--name", "-n")
    p.add_argument("--description", "-d")
    p.add_argument("--text", "-t")

    # corpus
    p = sub.add_parser("corpus", help="Corpus management")
    p.add_argument("action", choices=["list", "add"])
    p.add_argument("--topic", "-t")
    p.add_argument("--text")
    p.add_argument("--original", "-o")

    # generate
    p = sub.add_parser("generate", help="Generate sentences")
    p.add_argument("text")
    p.add_argument("--topic", "-t", required=True)
    p.add_argument("--mode", "-m", default="paraphrase", choices=["paraphrase", "template"])
    p.add_argument("--pattern", "-p", default="question")
    p.add_argument("--save", "-s", action="store_true")

    # tts
    p = sub.add_parser("tts", help="Text-to-speech")
    p.add_argument("--topic", "-t")
    p.add_argument("--sentence", "-s")
    p.add_argument("--all", "-a", action="store_true")
    p.add_argument("--voice", default="Chloe")

    # practice
    p = sub.add_parser("practice", help="Practice mode")
    p.add_argument("--mode", "-m", default="read", choices=["read", "shadow", "dictation", "flashcard"])
    p.add_argument("--topic", "-t")
    p.add_argument("--count", "-c", type=int, default=10)

    # search
    p = sub.add_parser("search", help="Search corpus")
    p.add_argument("query")
    p.add_argument("--topic", "-t")

    # stats
    sub.add_parser("stats", help="Show statistics")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    cmds = {
        "server": cmd_server,
        "topic": lambda a: {"list": cmd_topic_list, "create": cmd_topic_create, "analyze": cmd_topic_analyze}[a.action](a),
        "corpus": lambda a: {"list": cmd_corpus_list, "add": cmd_corpus_add}[a.action](a),
        "generate": cmd_generate,
        "tts": cmd_tts,
        "practice": cmd_practice,
        "search": cmd_search,
        "stats": cmd_stats,
    }

    handler = cmds.get(args.command)
    if handler:
        if callable(handler) and not isinstance(handler, type(lambda: None)):
            handler(args)
        else:
            handler(args)


if __name__ == "__main__":
    main()
