"""Smoke test for MarkdownService.save_reports.

Builds realistic LLM-shaped fixtures (with hashtags, embedded code fences,
HTML, and labelled scripts), writes both reports to disk via the configured
settings dirs, and asserts the clean report contains no Markdown decorations.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from app.core.settings import settings
from app.services.markdown_service import MarkdownService


def main() -> int:
    creator_profile = {
        "name": "Smoke Tester",
        "niche": "Productivity",
        "target_audience": "Young professionals",
        "goal": "Grow followers",
        "tone": "Friendly",
        "language": "English",
        "region": "ID",
        "duration": "30s",
    }
    trends = [
        {
            "trend_id": "trend-001",
            "trend_name": "Morning Routine Reset",
            "summary": "<b>Quick</b> morning resets featuring 3-step rituals.",
            "possible_niches": "Productivity, Wellness",
            "reason": "Fits productivity creators with `actionable` tips.",
            "confidence_score": "High",
        },
        {
            "trend_id": "trend-002",
            "trend_name": "Phone-Free Hour",
            "summary": "Creators showcase a phone-free hour with timelapse.",
            "possible_niches": "Productivity, Lifestyle",
            "reason": "Easy to film, strong retention hook.",
            "confidence_score": "Medium",
        },
    ]
    contents = [
        {
            "trend_id": "trend-001",
            "hook": "What if your first 10 minutes set up the whole day?",
            "script": (
                "Hook: Most people grab their phone first thing.\n"
                "Main Content: Here is a 3-step reset: water, light, breath.\n"
                "CTA: Try it tomorrow and tag me!"
            ),
            "shot_list": (
                "1. Close-up of phone face-down | "
                "2. Wide shot drinking water | "
                "3. Window light on face | "
                "4. Breathing close-up | "
                "5. Smile to camera"
            ),
            "caption": "Reset your morning in 10 minutes.",
            "hashtags": "#productivity #morningroutine #reset #fyp #foryou",
        },
        {
            "trend_id": "trend-002",
            "hook": "Try this phone-free hour challenge.",
            "script": (
                "Pembuka: Letakkan ponselmu di laci.\n"
                "Konten Utama: Ini timelapse 1 jam tanpa ponsel.\n"
                "Ajakan Bertindak: Ikut tantangannya, tag aku!"
            ),
            "shot_list": "1. Drop phone in drawer\n2. Timelapse work\n3. Stretch\n4. Smile",
            "caption": "Phone-free for an hour. Result?",
            "hashtags": "#focus #digitaldetox #productivity",
        },
    ]

    request_id = "smoke-test-1234"

    md = MarkdownService()
    raw_path, clean_path = md.save_reports(creator_profile, trends, contents, request_id)

    raw_dir = Path(settings.markdown_output_raw_dir).resolve()
    clean_dir = Path(settings.markdown_output_clean_dir).resolve()

    raw_file = Path(raw_path).resolve()
    clean_file = Path(clean_path).resolve()

    print(f"raw_path   = {raw_file}")
    print(f"clean_path = {clean_file}")

    failures: list[str] = []

    if not raw_file.is_file():
        failures.append(f"raw report not written: {raw_file}")
    if not clean_file.is_file():
        failures.append(f"clean report not written: {clean_file}")

    if raw_file.parent != raw_dir:
        failures.append(f"raw report not under {raw_dir}: {raw_file}")
    if clean_file.parent != clean_dir:
        failures.append(f"clean report not under {clean_dir}: {clean_file}")

    if raw_file.name != clean_file.name:
        failures.append(
            f"raw and clean filenames differ: {raw_file.name!r} vs {clean_file.name!r}"
        )

    clean_text = clean_file.read_text(encoding="utf-8")

    # Hard rules for the clean report.
    forbidden_checks: list[tuple[str, re.Pattern[str] | str]] = [
        ("inline backtick", "`"),
        ("code fence", re.compile(r"```")),
        ("table pipe row", re.compile(r"^\s*\|.*\|\s*$", re.MULTILINE)),
        ("blockquote line", re.compile(r"^\s*>\s", re.MULTILINE)),
        ("#hashtag token", re.compile(r"(?<!\w)#\w[\w-]*")),
        ("HTML tag", re.compile(r"<[^>]+>")),
    ]

    for label, needle in forbidden_checks:
        if isinstance(needle, str):
            hit = needle in clean_text
        else:
            hit = needle.search(clean_text) is not None
        if hit:
            failures.append(f"clean report still contains {label}")

    # The clean report should still preserve real headers (start with '# ').
    if not re.search(r"(?m)^# TikTok Viral Trend Report\b", clean_text):
        failures.append("clean report missing top-level header")
    if not re.search(r"(?m)^## Creator Profile\b", clean_text):
        failures.append("clean report missing 'Creator Profile' section")
    if "Keywords:" not in clean_text:
        failures.append("clean report missing 'Keywords:' line (replaces hashtags)")

    # Sanity: raw report should still contain the rich decorations.
    raw_text = raw_file.read_text(encoding="utf-8")
    for must_have in ("```", "| **Name** |", "> **Trend ID:**", "#productivity"):
        if must_have not in raw_text:
            failures.append(f"raw report missing expected token: {must_have!r}")

    if failures:
        print("\nSMOKE TEST FAILED:")
        for line in failures:
            print(f"  - {line}")
        return 1

    print("\nSMOKE TEST PASSED")
    print(f"raw report:   {raw_file.stat().st_size} bytes")
    print(f"clean report: {clean_file.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
