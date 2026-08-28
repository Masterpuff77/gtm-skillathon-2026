#!/usr/bin/env python3
"""Offline deterministic qualification and rendering for creator perk opportunities."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse


CADENCES = ("daily", "weekly", "monthly", "quarterly", "recurring")
EDUCATIONAL_UNITS = (
    "puzzle", "puzzles", "problem", "problems", "exercise", "exercises",
    "challenge", "challenges", "lesson", "lessons", "tutorial", "tutorials",
    "practice", "practices",
)
NAMED_SERIES_RE = re.compile(
    rf"\b(?P<cadence>{'|'.join(CADENCES)})\s+(?P<unit>{'|'.join(EDUCATIONAL_UNITS)})\b",
    re.IGNORECASE,
)

INSTRUCTION_TOKENS = {
    "build", "building", "guide", "guided", "lesson", "lessons", "tutorial",
    "tutorials", "walkthrough", "walkthroughs", "workflow", "workflows",
}
REPRODUCTION_TOKENS = {
    "exercise", "exercises", "follow", "practice", "practices", "replicate",
    "reproduce", "scratch", "step", "steps", "template", "templates",
}
STOP_TOKENS = {
    "a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on",
    "or", "the", "this", "to", "video", "with", "your",
} | INSTRUCTION_TOKENS | REPRODUCTION_TOKENS

ALLOWED_FORMATS = {
    "downloadable-workbook", "interactive-notebook", "annotated-solution-guide",
    "practice-pack", "template", "checklist",
}

PROHIBITED = (
    ("audience demand", re.compile(
        r"\b(?:audience|viewers?|subscribers?|fans?|users?|people)\b.{0,60}"
        r"\b(?:want|wants|need|needs|request|requested|ask(?:ed)?\s+for|"
        r"buy|buys|purchase|purchases|pay|pays)\b",
        re.IGNORECASE,
    )),
    ("purchase intent", re.compile(
        r"\b(?:will|would|likely\s+to|ready\s+to)\s+(?:buy|purchase|pay)\b",
        re.IGNORECASE,
    )),
    ("commercial demand", re.compile(
        r"\b(?:proven|validated|clear|strong|existing)\s+(?:audience\s+)?demand\b|"
        r"\bcommercial(?:ly)?\s+(?:viable|successful|appealing)\b",
        re.IGNORECASE,
    )),
    ("novelty or unavailability", re.compile(
        r"\b(?:novel|first[- ]of[- ]its[- ]kind|the\s+only|unique|unavailable|"
        r"not\s+available|does\s+not\s+exist|doesn't\s+exist|no\s+one\s+offers)\b",
        re.IGNORECASE,
    )),
)

INTEREST_TEST_CTA_RE = re.compile(
    r"^\s*(?:would\s+you\s+(?:use|try)|would\s+this\s+be\s+useful|interested\s+in)\b",
    re.IGNORECASE,
)
EXISTING_PRODUCT_CTA_RE = re.compile(
    r"\b(?:already\s+available|available\s+(?:now|today)|now\s+live|"
    r"download|access|get|open|buy|purchase|order|subscribe|sign\s+up)\b",
    re.IGNORECASE,
)


class ValidationError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValidationError(f"file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValidationError(f"invalid JSON in {path}: {exc}") from exc
    require(isinstance(data, dict), f"{path} must contain a JSON object")
    return data


def valid_iso_timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def valid_https_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def validate_snapshot(data: dict) -> list[dict]:
    require(data.get("schema_version") == 1, "snapshot schema_version must be 1")
    creator = data.get("creator")
    require(isinstance(creator, dict), "creator must be an object")
    require(isinstance(creator.get("name"), str) and creator["name"].strip(), "creator.name is required")
    require(valid_https_url(creator.get("channel_url")), "creator.channel_url must be an HTTPS URL")

    snapshot = data.get("snapshot")
    require(isinstance(snapshot, dict), "snapshot must be an object")
    require(valid_https_url(snapshot.get("source_url")), "snapshot.source_url must be an HTTPS URL")
    require(valid_iso_timestamp(snapshot.get("retrieved_at")), "snapshot.retrieved_at must be an ISO timestamp")

    videos = data.get("videos")
    require(isinstance(videos, list) and 6 <= len(videos) <= 8, "snapshot must contain 6–8 videos")
    seen_ids: set[str] = set()
    seen_urls: set[str] = set()
    for index, video in enumerate(videos):
        label = f"videos[{index}]"
        require(isinstance(video, dict), f"{label} must be an object")
        video_id = video.get("video_id")
        require(isinstance(video_id, str) and video_id.strip(), f"{label}.video_id is required")
        require(video_id not in seen_ids, f"duplicate video_id: {video_id}")
        seen_ids.add(video_id)
        require(isinstance(video.get("title"), str) and video["title"].strip(), f"{label}.title is required")
        require(valid_iso_timestamp(video.get("published_at")), f"{label}.published_at must be an ISO timestamp")
        url = video.get("url")
        require(valid_https_url(url), f"{label}.url must be an HTTPS URL")
        parsed = urlparse(url)
        require(parsed.netloc.lower() in {"youtube.com", "www.youtube.com", "youtu.be"}, f"{label}.url must be a YouTube URL")
        if parsed.netloc.lower() != "youtu.be":
            require(parse_qs(parsed.query).get("v", [None])[0] == video_id, f"{label}.url video ID mismatch")
        require(url not in seen_urls, f"duplicate video URL: {url}")
        seen_urls.add(url)
        excerpts = video.get("source_excerpts")
        require(isinstance(excerpts, list) and excerpts, f"{label}.source_excerpts must be nonempty")
        for excerpt_index, excerpt in enumerate(excerpts):
            excerpt_label = f"{label}.source_excerpts[{excerpt_index}]"
            require(isinstance(excerpt, dict), f"{excerpt_label} must be an object")
            require(excerpt.get("kind") in {"title", "description"}, f"{excerpt_label}.kind is invalid")
            require(isinstance(excerpt.get("text"), str) and excerpt["text"].strip(), f"{excerpt_label}.text is required")
            require(valid_https_url(excerpt.get("source_url")), f"{excerpt_label}.source_url must be HTTPS")
            require(valid_iso_timestamp(excerpt.get("retrieved_at")), f"{excerpt_label}.retrieved_at must be ISO")
    return videos


def singular_unit(unit: str) -> str:
    return unit[:-1] if unit.endswith("s") else unit


def evidence_items(video: dict) -> list[dict]:
    title_evidence = {
        "kind": "title",
        "text": video["title"],
        "source_url": video["url"],
        "retrieved_at": video["source_excerpts"][0]["retrieved_at"],
    }
    return [title_evidence, *video["source_excerpts"]]


def named_series_markers(video: dict) -> dict[str, list[dict]]:
    markers: dict[str, list[dict]] = {}
    for excerpt in evidence_items(video):
        for match in NAMED_SERIES_RE.finditer(excerpt["text"]):
            marker = f"{match.group('cadence').lower()} {singular_unit(match.group('unit').lower())}"
            markers.setdefault(marker, []).append(excerpt)
    return markers


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def generic_markers(video: dict) -> dict[str, list[dict]]:
    """Find repeated literal 2–6 word markers containing instruction and reproduction cues."""
    markers: dict[str, list[dict]] = {}
    for excerpt in evidence_items(video):
        tokens = words(excerpt["text"])
        for size in range(2, min(6, len(tokens)) + 1):
            for start in range(0, len(tokens) - size + 1):
                group = tokens[start:start + size]
                has_instruction = bool(set(group) & INSTRUCTION_TOKENS) or "how" in group
                has_reproduction = bool(set(group) & REPRODUCTION_TOKENS)
                has_substance = any(token not in STOP_TOKENS and len(token) > 2 for token in group)
                if has_instruction and has_reproduction and has_substance:
                    markers.setdefault(" ".join(group), []).append(excerpt)
    return markers


def choose_repeated_marker(videos: list[dict], extractor) -> tuple[str, list[dict]] | None:
    by_marker: dict[str, list[dict]] = {}
    for video in videos:
        for marker, excerpts in extractor(video).items():
            by_marker.setdefault(marker, []).append({"video": video, "excerpts": excerpts})
    repeated = [(marker, matches) for marker, matches in by_marker.items() if len(matches) >= 2]
    if not repeated:
        return None
    repeated.sort(key=lambda item: (-len(item[1]), item[0]))
    return repeated[0]


def qualification(data: dict) -> dict:
    videos = validate_snapshot(data)
    selected = choose_repeated_marker(videos, named_series_markers)
    mode = "named-educational-series"
    if selected is None:
        selected = choose_repeated_marker(videos, generic_markers)
        mode = "generic-instructional-pattern"

    base = {
        "creator": data["creator"]["name"],
        "snapshot_source_url": data["snapshot"]["source_url"],
        "retrieved_at": data["snapshot"]["retrieved_at"],
        "video_count": len(videos),
    }
    if selected is None:
        return {
            **base,
            "decision": "abstain",
            "confidence": "deterministic-abstain",
            "qualification_mode": None,
            "marker": None,
            "reason": "Fewer than two distinct videos contain the same explicit named-series evidence or the same explicit instructional and reproducible pattern evidence.",
            "qualifying_videos": [],
        }

    marker, matches = selected
    qualifying_videos = []
    for match in matches:
        video = match["video"]
        qualifying_videos.append({
            "video_id": video["video_id"],
            "title": video["title"],
            "published_at": video["published_at"],
            "url": video["url"],
            "evidence": [
                {
                    "kind": excerpt["kind"],
                    "excerpt": excerpt["text"],
                    "source_url": excerpt["source_url"],
                    "retrieved_at": excerpt["retrieved_at"],
                }
                for excerpt in match["excerpts"]
            ],
        })
    qualifying_videos.sort(key=lambda item: (item["published_at"], item["video_id"]), reverse=True)
    return {
        **base,
        "decision": "qualified",
        "confidence": "deterministic-pass",
        "qualification_mode": mode,
        "marker": marker,
        "reason": f"{len(qualifying_videos)} distinct videos contain repeated explicit evidence for the '{marker}' pattern under the {mode} rule.",
        "qualifying_videos": qualifying_videos,
    }


def all_strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        result: list[str] = []
        for nested in value.values():
            result.extend(all_strings(nested))
        return result
    if isinstance(value, list):
        result = []
        for nested in value:
            result.extend(all_strings(nested))
        return result
    return []


def validate_draft(draft: dict) -> None:
    require(set(draft) == {"specific_perk", "reasoning", "draft_cta"}, "draft must contain only specific_perk, reasoning, and draft_cta")
    perk = draft.get("specific_perk")
    require(isinstance(perk, dict), "specific_perk must be one object")
    require(set(perk) == {"name", "format", "description"}, "specific_perk must contain only name, format, and description")
    require(isinstance(perk.get("name"), str) and 1 <= len(perk["name"].strip()) <= 100, "specific_perk.name must be 1–100 characters")
    require(perk.get("format") in ALLOWED_FORMATS, f"specific_perk.format must be one of: {', '.join(sorted(ALLOWED_FORMATS))}")
    require(isinstance(perk.get("description"), str) and 1 <= len(perk["description"].strip()) <= 300, "specific_perk.description must be 1–300 characters")
    require(isinstance(draft.get("reasoning"), str) and 1 <= len(draft["reasoning"].strip()) <= 350, "reasoning must be 1–350 characters")
    cta = draft.get("draft_cta")
    require(isinstance(cta, str) and cta.strip(), "draft_cta is required")
    require(len(re.findall(r"\b[\w'-]+\b", cta)) <= 35, "draft_cta must be at most 35 words")
    require(INTEREST_TEST_CTA_RE.search(cta) is not None and cta.rstrip().endswith("?"), "draft_cta must be a hypothetical interest question beginning with Would you use, Would you try, Would this be useful, or Interested in")
    require(EXISTING_PRODUCT_CTA_RE.search(cta) is None, "draft_cta must not imply that the perk already exists")

    prose = "\n".join(all_strings(draft))
    require("http://" not in prose.lower() and "https://" not in prose.lower(), "draft must not supply URLs; the renderer injects sources")
    for label, pattern in PROHIBITED:
        require(pattern.search(prose) is None, f"draft contains prohibited {label} language")


def deterministic_limitations(result: dict) -> list[str]:
    retrieval_date = result["retrieved_at"].split("T", 1)[0]
    return [
        f"Based only on the supplied {result['video_count']}-video snapshot retrieved on {retrieval_date}.",
        "Existing offers outside the supplied snapshot were not checked.",
    ]


def markdown_for_abstention(result: dict) -> str:
    limitations = deterministic_limitations(result)
    return "\n".join([
        "# Creator perk opportunity",
        "",
        "- **Decision:** Abstain",
        f"- **Confidence:** {result['confidence']}",
        f"- **Qualification reason:** {result['reason']}",
        "",
        "## Limitations",
        "",
        f"- {limitations[0]}",
        f"- {limitations[1]}",
        "",
        "## Snapshot source",
        "",
        f"- [{result['snapshot_source_url']}]({result['snapshot_source_url']}) — retrieved {result['retrieved_at']}",
        "",
    ])


def markdown_for_qualified(result: dict, draft: dict) -> str:
    limitations = deterministic_limitations(result)
    lines = [
        "# Creator perk opportunity",
        "",
        f"- **Decision:** {draft['specific_perk']['name']}",
        f"- **Format:** {draft['specific_perk']['format']}",
        f"- **Confidence:** {result['confidence']}",
        f"- **Qualification reason:** {result['reason']}",
        "",
        "## Companion perk",
        "",
        draft["specific_perk"]["description"].strip(),
        "",
        "## Supporting videos",
        "",
    ]
    for video in result["qualifying_videos"][:4]:
        lines.append(f"### [{video['title']}]({video['url']})")
        lines.append("")
        for evidence in video["evidence"]:
            lines.append(f"> {evidence['excerpt']}")
            lines.append("")
            lines.append(f"Source: [{evidence['source_url']}]({evidence['source_url']}) — retrieved {evidence['retrieved_at']}")
            lines.append("")
    lines.extend([
        "## Reasoning",
        "",
        draft["reasoning"].strip(),
        "",
        "## Draft CTA",
        "",
        draft["draft_cta"].strip(),
        "",
        "## Limitations",
        "",
    ])
    lines.extend(f"- {item}" for item in limitations)
    lines.extend([
        "",
        "## Snapshot source",
        "",
        f"- [{result['snapshot_source_url']}]({result['snapshot_source_url']}) — retrieved {result['retrieved_at']}",
        "",
    ])
    return "\n".join(lines)


def run_inspect(args) -> int:
    result = qualification(read_json(args.input))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def run_render(args) -> int:
    result = qualification(read_json(args.input))
    if result["decision"] == "abstain":
        require(args.draft is None, "do not provide a draft when qualification abstains")
        markdown = markdown_for_abstention(result)
    else:
        require(args.draft is not None, "a qualified snapshot requires --draft")
        draft = read_json(args.draft)
        validate_draft(draft)
        markdown = markdown_for_qualified(result, draft)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(markdown, encoding="utf-8")
    print(json.dumps({
        "decision": result["decision"],
        "confidence": result["confidence"],
        "output": str(args.output),
    }, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    inspect_parser = subparsers.add_parser("inspect", help="deterministically qualify a snapshot")
    inspect_parser.add_argument("--input", type=Path, required=True)
    inspect_parser.set_defaults(handler=run_inspect)
    render_parser = subparsers.add_parser("render", help="requalify, validate, and render a result")
    render_parser.add_argument("--input", type=Path, required=True)
    render_parser.add_argument("--draft", type=Path)
    render_parser.add_argument("--output", type=Path, required=True)
    render_parser.set_defaults(handler=run_render)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.handler(args)
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
