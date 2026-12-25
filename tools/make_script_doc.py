#!/usr/bin/env python3
"""Writes docs/SCRIPT.md, the readable script of the whole game, from data/.

    python3 tools/make_script_doc.py

Run it after changing any dialogue, document, recording, ending or story event.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def main() -> None:
    english = load("data/localization/en.json")
    dialogue = load("data/dialogue/dialogue.json")
    documents = load("data/documents/documents.json")
    recordings = load("data/documents/audio_logs.json")
    endings = load("data/chapters/endings.json")
    events = load("data/chapters/story.json")["events"]
    rooms = load("data/rooms.json")
    used: set[str] = set()

    def name(speaker: str) -> str:
        return english.get("SPK_" + speaker.upper(), speaker)

    def spoken(key: str) -> list[str]:
        used.add(key)
        lines = [f"`{key}`", ""]
        for line in dialogue.get(key, []):
            mood = line.get("e", "")
            note = f" *({mood})*" if mood and mood != "neutral" else ""
            lines.append(f"- **{name(line['s'])}**{note}: {line['t']}")
        lines.append("")
        return lines

    out = [
        "# THE DEEP FACILITY: script",
        "",
        "**Full spoilers.** Generated from `data/` by `tools/make_script_doc.py`; edit the data, not this file.",
        "",
        "## Story, in order",
        "",
        "Each heading names the story event and what sets it off (see `data/chapters/story.json`).",
        "",
    ]
    for event in events:
        body: list[str] = []
        for step in event["do"]:
            if "chapter" in step:
                out += [f"## Chapter {english.get('CH_%d' % step['chapter'], step['chapter'])}", ""]
            elif "say" in step:
                body += spoken(step["say"])
            elif "objective" in step:
                body += [f"*Objective: {english.get(step['objective'], step['objective'])}*", ""]
            elif "document" in step:
                body += [f"*Shows the document “{documents[step['document']]['title']}”.*", ""]
            elif "encounter" in step:
                body += [f"*Encounter: {step['encounter'].replace('_', ' ')}.*", ""]
            elif "ending" in step:
                body += [f"*Ending: {step['ending']}.*", ""]
        if body:
            trigger = event["on"].replace("_", " ")
            out += [f"### {event['id']} ({trigger}: {event.get('ref', '')})", ""] + body

    out += ["## Looking around", "", "Lines heard when examining things or trying what is not ready yet.", ""]
    for room_id, room in rooms.items():
        words = set(re.findall(r"[a-z0-9_]+", json.dumps(room)))
        keys = [key for key in dialogue if key in words and key not in used]
        if keys:
            out += [f"### {english.get('ROOM_' + room_id.upper(), room_id)}", ""]
            for key in keys:
                out += spoken(key)
    ending_scenes = {ending.get("scene") for ending in endings.values()}
    rest = [key for key in dialogue if key not in used and key not in ending_scenes]
    if rest:
        out += ["### Elsewhere", ""]
        for key in rest:
            out += spoken(key)

    out += ["## Documents", ""]
    for document_id, document in documents.items():
        out += [f"### {document['title']}", "", f"`{document_id}` · {document.get('date', '')}", ""]
        # Two trailing spaces keep the document's own line breaks in Markdown.
        out += [(f"> {line}  " if line else ">") for line in document["body"].split("\n")]
        out.append("")

    out += ["## Recordings", ""]
    for recording_id, recording in recordings.items():
        out += [f"### {recording['title']}", "", f"`{recording_id}` · {recording.get('date', '')}", ""]
        out += [f"- **{name(line['s'])}**: {line['t']}" for line in recording["lines"]]
        out.append("")

    out += ["## Endings", ""]
    for ending in endings.values():
        out += [f"### {english.get(ending['title_key'], ending['title_key'])}", ""]
        if ending.get("scene") in dialogue:
            out += spoken(ending["scene"])
        for paragraph in ending["paragraphs"]:
            out += [paragraph, ""]

    target = ROOT / "docs" / "SCRIPT.md"
    target.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    print(f"wrote {target.relative_to(ROOT)}: {len(used)} dialogue sets, "
          f"{len(documents)} documents, {len(recordings)} recordings, {len(endings)} endings")


if __name__ == "__main__":
    main()
