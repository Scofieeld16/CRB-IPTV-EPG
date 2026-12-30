#!/usr/bin/env python3
"""Audit 10 currently-uncovered CRB IPTV EPG IDs against public XMLTV feeds.

Read-only: does not modify channels-map.json, channels-map.csv, sources.json,
or any playlist. Uses only the Python standard library.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports"
USER_AGENT = "CRB-IPTV-EPG-Audit/1.0 (+read-only public XMLTV coverage check)"

SOURCES = [
    {
        "id": "arabic-epg",
        "name": "Arabic EPG",
        "url": "https://raw.githubusercontent.com/iimnm/arabic-epg/output/guide.xml.gz",
    },
    {
        "id": "bein-mena",
        "name": "beIN Sports MENA EPG",
        "url": "https://al7omed.github.io/bein-epg/guide.xml",
    },
    {
        "id": "teleonline",
        "name": "Teleonline EPG",
        "url": "https://teleonline.github.io/epg/epg.xml.gz",
    },
]

TARGETS = [
    {"id": "AlJazeeraMubasher.qa@SD", "label": "Al Jazeera Mubasher", "aliases": ["Al Jazeera Mubasher", "Al-Jazeera Mubasher", "Aljazeera Mubasher", "الجزيرة مباشر"]},
    {"id": "AlNahar.eg@SD", "label": "Al Nahar", "aliases": ["Al Nahar", "Al-Nahar", "Al Nahar TV", "Al-Nahar TV", "النهار"]},
    {"id": "AlhayatTV.eg@SD", "label": "Al Hayat TV (Egypt)", "aliases": ["Alhayat TV", "Al Hayat TV", "Al-Hayat TV", "Al Hayah", "الحياة"]},
    {"id": "CBCSofra.eg@SD", "label": "CBC Sofra", "aliases": ["CBC Sofra", "CBC Sofra TV", "سي بي سي سفرة"]},
    {"id": "ElHayatTV.dz@SD", "label": "El Hayat TV (Algeria)", "aliases": ["El Hayat TV", "El-Hayat TV", "El Hayat Algeria", "ELHAYATTV", "قناة الحياة"]},
    {"id": "NileNews.eg@SD", "label": "Nile News", "aliases": ["Nile News", "Nile News Channel", "Nile TV News", "النيل للأخبار", "قناة النيل للأخبار"]},
    {"id": "OnDrama.eg@SD", "label": "ON Drama", "aliases": ["ON Drama", "OnDrama", "ON E Drama", "أون دراما"]},
    {"id": "TV4.dz@SD", "label": "TV4 Algeria", "aliases": ["TV4", "TV 4", "Tamazight TV", "الجزائرية الرابعة", "تمازيغت"]},
    {"id": "TV5.dz@SD", "label": "TV5 Algeria", "aliases": ["TV5", "TV 5", "Coran TV", "Quran TV", "الجزائرية الخامسة", "قناة القرآن الكريم"]},
    {"id": "TV8.dz@SD", "label": "TV8 Algeria", "aliases": ["TV8", "TV 8", "El-Dhakira TV", "Dhakira TV", "الذاكرة", "الجزائرية الثامنة"]},
]


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return "".join(ch for ch in value if not unicodedata.combining(ch) and ch.isalnum())


def download(url: str, attempts: int = 3) -> bytes:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml,text/xml,*/*"})
            with urllib.request.urlopen(req, timeout=120) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}")
                return response.read()
        except Exception as exc:  # network errors should be recorded per source
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"download failed: {last_error}")


def parse_xmltv(raw: bytes) -> dict[str, Any]:
    if raw.startswith(b"\x1f\x8b"):
        stream: Any = gzip.GzipFile(fileobj=io.BytesIO(raw))
    else:
        stream = io.BytesIO(raw)

    channels: dict[str, dict[str, Any]] = {}
    programme_counts: defaultdict[str, int] = defaultdict(int)
    programme_ranges: dict[str, dict[str, str]] = {}
    stack: list[ET.Element] = []

    try:
        for event, elem in ET.iterparse(stream, events=("start", "end")):
            if event == "start":
                stack.append(elem)
                continue

            tag = local_name(elem.tag)
            if tag == "channel":
                channel_id = (elem.attrib.get("id") or "").strip()
                if channel_id:
                    display_names: list[str] = []
                    for child in list(elem):
                        if local_name(child.tag) == "display-name":
                            value = " ".join("".join(child.itertext()).split())
                            if value and value not in display_names:
                                display_names.append(value)
                    record = channels.setdefault(channel_id, {"id": channel_id, "displayNames": []})
                    for name in display_names:
                        if name not in record["displayNames"]:
                            record["displayNames"].append(name)
            elif tag == "programme":
                channel_id = (elem.attrib.get("channel") or "").strip()
                if channel_id:
                    programme_counts[channel_id] += 1
                    start = (elem.attrib.get("start") or "").strip()
                    stop = (elem.attrib.get("stop") or "").strip()
                    bounds = programme_ranges.setdefault(channel_id, {})
                    if start and ("firstStart" not in bounds or start < bounds["firstStart"]):
                        bounds["firstStart"] = start
                    if stop and ("lastStop" not in bounds or stop > bounds["lastStop"]):
                        bounds["lastStop"] = stop

            # Remove completed top-level channel/programme elements to keep memory bounded.
            if tag in {"channel", "programme"}:
                if len(stack) > 1:
                    try:
                        stack[-2].remove(elem)
                    except ValueError:
                        pass
                elem.clear()
            stack.pop()
    finally:
        try:
            stream.close()
        except Exception:
            pass

    for channel_id, record in channels.items():
        record["programmeCount"] = programme_counts.get(channel_id, 0)
        record["programmeRange"] = programme_ranges.get(channel_id, {})

    return {
        "channelCount": len(channels),
        "programmeCount": sum(programme_counts.values()),
        "channels": list(channels.values()),
    }


def score_candidate(target: dict[str, Any], channel: dict[str, Any]) -> tuple[int, str, str]:
    target_id_norm = normalize(target["id"])
    source_id_norm = normalize(channel["id"])
    if source_id_norm == target_id_norm:
        return 100, "exact-id", channel["id"]

    target_aliases = [target["label"], *target["aliases"]]
    names = channel.get("displayNames", []) or []
    best = (0, "", "")
    for source_name in names:
        source_norm = normalize(source_name)
        if not source_norm:
            continue
        for alias in target_aliases:
            alias_norm = normalize(alias)
            if not alias_norm:
                continue
            if source_norm == alias_norm:
                candidate = (98, "exact-name", source_name)
            elif min(len(source_norm), len(alias_norm)) >= 5 and (source_norm in alias_norm or alias_norm in source_norm):
                candidate = (86, "name-contains", source_name)
            else:
                ratio = SequenceMatcher(None, source_norm, alias_norm).ratio()
                candidate = (int(ratio * 100), "fuzzy-name", source_name)
            if candidate[0] > best[0]:
                best = candidate
    return best


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output: dict[str, Any] = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "purpose": "Read-only audit of uncovered CRB IPTV channel IDs against upstream XMLTV source channel IDs, display names and programme counts.",
        "targets": TARGETS,
        "sources": [],
        "notes": [
            "Exact IDs are the only automatically definitive matches.",
            "Name matches are candidates for human review; this script does not alter channels-map.json or channels-map.csv.",
            "A source can contain a channel record but zero programmes; programmeCount is reported separately.",
        ],
    }
    csv_rows: list[dict[str, Any]] = []

    for source in SOURCES:
        print(f"[FETCH] {source['name']}: {source['url']}", flush=True)
        try:
            parsed = parse_xmltv(download(source["url"]))
            channels = parsed["channels"]
            print(f"[OK] {source['name']}: {parsed['channelCount']} channels, {parsed['programmeCount']} programmes", flush=True)
            by_target: list[dict[str, Any]] = []
            for target in TARGETS:
                scored = []
                for channel in channels:
                    score, match_type, matched_name = score_candidate(target, channel)
                    # Keep likely candidates only; avoid noisy low-similarity matches.
                    threshold = 82 if match_type == "fuzzy-name" else 80
                    if score >= threshold:
                        scored.append({
                            "sourceChannelId": channel["id"],
                            "displayNames": channel.get("displayNames", []),
                            "programmeCount": channel.get("programmeCount", 0),
                            "programmeRange": channel.get("programmeRange", {}),
                            "score": score,
                            "matchType": match_type,
                            "matchedDisplayName": matched_name,
                        })
                        csv_rows.append({
                            "targetId": target["id"],
                            "targetLabel": target["label"],
                            "sourceId": source["id"],
                            "sourceChannelId": channel["id"],
                            "displayNames": " | ".join(channel.get("displayNames", [])),
                            "programmeCount": channel.get("programmeCount", 0),
                            "score": score,
                            "matchType": match_type,
                            "matchedDisplayName": matched_name,
                        })
                scored.sort(key=lambda item: (item["score"], item["programmeCount"]), reverse=True)
                by_target.append({"targetId": target["id"], "targetLabel": target["label"], "candidates": scored[:8]})

            output["sources"].append({
                "id": source["id"],
                "name": source["name"],
                "url": source["url"],
                "ok": True,
                "channelCount": parsed["channelCount"],
                "programmeCount": parsed["programmeCount"],
                "targets": by_target,
            })
        except Exception as exc:
            print(f"[ERROR] {source['name']}: {exc}", file=sys.stderr, flush=True)
            output["sources"].append({
                "id": source["id"],
                "name": source["name"],
                "url": source["url"],
                "ok": False,
                "error": str(exc),
            })

    json_path = REPORT_DIR / "candidate-audit.json"
    csv_path = REPORT_DIR / "candidate-audit.csv"
    json_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        columns = ["targetId", "targetLabel", "sourceId", "sourceChannelId", "displayNames", "programmeCount", "score", "matchType", "matchedDisplayName"]
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(csv_rows)

    print("\n[DONE] Read-only audit completed.")
    print(f"JSON: {json_path}")
    print(f"CSV : {csv_path}")
    print("No mapping files or playlists were changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
