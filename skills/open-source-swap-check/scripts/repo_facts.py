#!/usr/bin/env python3
"""Collect facts from a local clone before you swap a paid tool for an open-source one.

Usage: python3 repo_facts.py <path-to-clone> [--days 90] [--now YYYY-MM-DD] [--json]

It reads licence files, documentation and git history. It runs nothing from the project
and sends nothing anywhere. Every line it prints is a lead with a location, not a verdict.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

SKIP = {".git", "node_modules", "vendor", "third_party", "third-party", "external", "dist", "build",
        "target", "test", "tests", "__tests__", "fixtures", "changelog", "changelogs", "i18n", "locales",
        "blog", "plans", "benchmarks"}
LANGUAGE_DIR = re.compile(r"^(?:ar|bn|br|bs|da|de|es|fr|he|hi|id|it|ja|ko|nb|nl|no|pl|pt|pt-br|ro|ru|sv|th|tr|uk|ur|vi|zh|zh-cn|zh-tw|zht)$", re.I)
TRANSLATED = re.compile(r"\.(?:[a-z]{2}|[a-z]{2}-[A-Z]{2})\.mdx?$")
LICENCE_FILE = re.compile(r"^(?:un)?licen[cs]e|^copying", re.I)
CODE = {".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rs", ".json", ".toml", ".yml", ".yaml"}
DOC_FILE = re.compile(r"\.(?:md|mdx|rst|adoc)$", re.I)

# Order matters: the first match names the licence.
LICENCES = [
    ("Functional Source License", "restricted", r"functional source licen[cs]e"),
    ("Business Source License", "restricted", r"business source licen[cs]e"),
    ("Elastic License", "restricted", r"elastic licen[cs]e"),
    ("Server Side Public License", "restricted", r"server side public licen[cs]e"),
    ("Commons Clause", "restricted", r"commons clause"),
    ("PolyForm", "restricted", r"polyform"),
    ("AGPL-3.0", "copyleft", r"gnu affero general public licen[cs]e"),
    ("LGPL", "copyleft", r"gnu (?:lesser|library) general public licen[cs]e"),
    ("GPL", "copyleft", r"gnu general public licen[cs]e"),
    ("MPL-2.0", "copyleft", r"mozilla public licen[cs]e"),
    ("Apache-2.0", "permissive", r"apache licen[cs]e"),
    ("MIT", "permissive", r"permission is hereby granted, free of charge"),
    ("BSD", "permissive", r"redistribution and use in source and binary forms"),
    ("ISC", "permissive", r"permission to use, copy, modify, and(?:/or)? distribute this software"),
    ("Unlicense", "permissive", r"free and unencumbered software"),
]
SPLIT = re.compile(r"portions of this (?:software|repository)|all content that resides under|"
                   r"content outside of the above|additional terms|with the following exception", re.I)

LEADS = {
    "model": [
        r"\b(?:llm|openai|anthropic|gemini|ai|model|provider|your)[ -]api[ _-]?keys?\b",
        r"bring[ -]your[ -]own", r"\bbyok\b",
        r"\b(?:your|existing|own)\b[^.\n]{0,40}\b(?:subscription|claude code|codex|chatgpt|copilot)\b",
        r"\bollama\b|\blm studio\b|\blocal(?:ly)?[- ](?:hosted )?models?\b", r"\bcompletely offline\b|\bruns? offline\b",
    ],
    "reach": [
        r"full access to|full[- ](?:filesystem|file system|disk) access|full-access",
        r"without (?:requiring |asking for |any )?(?:approval|confirmation|permission|prompting)",
        r"\b(?:autonomous|auto-?approve|yolo)\b[^.\n]{0,60}\bdefault", r"\bdefault\b[^.\n]{0,60}\b(?:autonomous|auto-?approve|yolo)\b",
        r"default (?:policy|permission|mode)[^.\n]{0,60}\ballow", r"without a (?:docker )?sandbox",
        r"/var/run/docker\.sock", r"\bprivileged: *true|--privileged\b", r"dangerously[- ]",
    ],
    "data": [
        r"\btelemetry\b", r"\b(?:usage|product) (?:analytics|data|metrics)\b", r"\bsession replay\b", r"\bposthog\b",
    ],
    "care": [
        r"\b(?:no longer|not) (?:actively )?maintained\b", r"\bproject (?:is|was|has been) (?:archived|deprecated|sunset)\b",
        r"\blegacy project\b", r"community[- ](?:maintained|owned)", r"\bin maintenance mode\b", r"\bhas donated\b",
        r"\b(?:linux|apache software|cloud native computing|eclipse) foundation\b", r"\ba new home\b",
    ],
}
LEADS = {topic: [re.compile(p, re.I) for p in patterns] for topic, patterns in LEADS.items()}
BOT = re.compile(r"\[bot\]|\bbot\b|dependabot|renovate|github-actions", re.I)


def files(root):
    for folder, dirs, names in os.walk(root):
        here = Path(folder)
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP and not d.startswith(".") and not LANGUAGE_DIR.match(d) and not (here / d).is_symlink())
        for name in sorted(names):
            if not (here / name).is_symlink():
                yield here / name


def read(path, limit=400_000):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read(limit)


def name_licence(text):
    for name, kind, pattern in LICENCES:
        # Look at the opening only: long licences mention other licences further down.
        if re.search(pattern, " ".join(text[:1500].split()), re.I):
            return name, kind
    return "Unrecognised", "read it"


def licences(root, found):
    rows = []
    for path in found:
        if not LICENCE_FILE.match(path.name) or path.suffix.lower() in CODE:
            continue
        text = read(path)
        name, kind = name_licence(text)
        where = path.relative_to(root)
        rows.append({"path": where.as_posix(), "covers": "whole project" if where.parent == Path(".") else f"{where.parent.as_posix()}/",
                     "name": name, "kind": kind, "split_terms": bool(SPLIT.search(text[:1500]))})
    return sorted(rows, key=lambda r: (r["path"].count("/"), r["path"]))


def rank(path):
    """Root README first, then documentation folders, then other root pages, then the rest."""
    folders = [part.lower() for part in path.parts[:-1]]
    is_readme = path.name.lower().startswith("readme")
    place = 0 if not folders and is_readme else 1 if any(f in {"docs", "doc", "documentation"} for f in folders) else 2 if not folders else 3
    return place, not is_readme, len(folders), str(path)


def leads(root, found, per_topic):
    out = {topic: [] for topic in LEADS}
    docs = [p for p in found if DOC_FILE.search(p.name) and not TRANSLATED.search(p.name) and "changelog" not in p.name.lower()]
    docs.sort(key=lambda p: rank(p.relative_to(root)))
    for path in docs:
        hits = Counter()
        for number, line in enumerate(read(path).splitlines(), 1):
            plain = " ".join(re.sub(r"https?://\S+|<[^>]+>|!\[[^\]]*\]", " ", line).split())
            for topic, patterns in LEADS.items():
                # Six per file, so that one long page cannot hide the rest.
                if len(out[topic]) < per_topic and hits[topic] < 6 and any(p.search(plain) for p in patterns):
                    hits[topic] += 1
                    out[topic].append({"where": f"{path.relative_to(root).as_posix()}:{number}", "text": plain[:220]})
    return out


def git(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout.strip() if done.returncode == 0 else None


def history(root, days, now):
    # A folder inside another repository must not borrow that repository's history.
    top = git(root, "rev-parse", "--show-toplevel")
    log = git(root, "log", "--format=%cI%x09%an") if top and Path(top).resolve() == root.resolve() else None
    if not log:
        return {"status": "Not found", "note": "no git history in this folder"}
    rows = [line.split("\t", 1) for line in log.splitlines()]
    dates = [datetime.fromisoformat(d.replace("Z", "+00:00")) for d, _ in rows]
    since = now - timedelta(days=days)
    people = Counter(name for (_, name), d in zip(rows, dates) if since <= d <= now and not BOT.search(name))
    total = sum(people.values())
    result = {"status": "ok", "last_commit": max(dates).date().isoformat(), "days_since_last_commit": (now - max(dates)).days,
              "window_days": days, "human_commits": total, "human_authors": len(people),
              "top_author_share": round(people.most_common(1)[0][1] / total, 2) if total else None}
    if git(root, "rev-parse", "--is-shallow-repository") == "true" and min(dates) > since:
        result["note"] = f"shallow clone, history starts {min(dates).date()}, so the counts may be too low"
    return result


def show(facts):
    print(f"# {facts['project']}\n\n## Licences")
    for r in facts["licences"]:
        print(f"- {r['path']}: {r['name']} ({r['kind']}), covers {r['covers']}" + ("  <- says parts have other terms" if r["split_terms"] else ""))
    if not facts["licences"]:
        print("- Not found. Without a licence you have no permission to copy or change the code. Ask the owner.")
    if facts["licences_hidden"]:
        print(f"- {facts['licences_hidden']} more permissive licence files in subfolders. Use --json to list them.")
    for topic, title in (("model", "Who runs the model"), ("reach", "What it can touch"), ("data", "What it sends out"), ("care", "Who looks after it")):
        print(f"\n## {title}")
        for r in facts["leads"][topic]:
            print(f"- {r['where']}: {r['text']}")
        if not facts["leads"][topic]:
            print("- Not found in the documentation. That is not proof of anything. Check the code.")
        if topic == "care":
            print("- git: " + ", ".join(f"{k}={v}" for k, v in facts["history"].items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clone", type=Path)
    ap.add_argument("--days", type=int, default=90, help="window for commits and authors (default 90)")
    ap.add_argument("--now", help="treat this date as today, for repeatable results")
    ap.add_argument("--max", type=int, default=15, help="leads to keep per topic (default 15)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.clone.is_dir():
        ap.error(f"{a.clone} is not a folder. Clone the project first and pass its path.")
    now = datetime.fromisoformat(a.now).replace(tzinfo=timezone.utc) if a.now else datetime.now(timezone.utc)
    found = list(files(a.clone))
    rows = licences(a.clone, found)
    keep = rows if a.json else [r for r in rows if r["covers"] == "whole project" or r["kind"] != "permissive" or r["split_terms"]]
    facts = {"project": a.clone.resolve().name, "licences": keep, "licences_hidden": len(rows) - len(keep),
             "leads": leads(a.clone, found, a.max), "history": history(a.clone, a.days, now)}
    print(json.dumps(facts, indent=2, ensure_ascii=False) if a.json else "", end="\n" if a.json else "")
    if not a.json:
        show(facts)


if __name__ == "__main__":
    sys.exit(main())
