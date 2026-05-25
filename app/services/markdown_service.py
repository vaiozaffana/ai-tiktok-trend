"""Markdown reporting for the TikTok trend pipeline.

Two reports are produced for every request:

* **Raw report** — rich Markdown with emojis, tables, code fences, blockquotes
  and a hashtag line. Saved under ``settings.markdown_output_raw_dir``.
* **Clean report** — plain structured Markdown intended for direct human
  consumption: no backticks, no code fences, no tables, no blockquotes, no
  ``#hashtag`` tags and no HTML tags. Saved under
  ``settings.markdown_output_clean_dir``.

Both reports are generated from the same source data so that the clean version
does not depend on lossy post-processing of the raw Markdown.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re

from app.core.settings import settings


class MarkdownService:
    _SCRIPT_LABELS = {
        "hook": "Hook",
        "pembuka": "Hook",
        "main content": "Main Content",
        "konten utama": "Main Content",
        "isi utama": "Main Content",
        "main": "Main Content",
        "content": "Main Content",
        "cta": "CTA",
        "call to action": "CTA",
        "ajakan bertindak": "CTA",
        "ajakan": "CTA",
    }

    # ------------------------------------------------------------------
    # Text normalization helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_text(value: object) -> str:
        """Normalize raw LLM text into compact plain text.

        Trims surrounding code fences, collapses repeated whitespace and
        normalizes line endings.
        """
        if value is None:
            return ""

        text = str(value)
        text = text.replace("\\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(
            r"^\s*```(?:markdown|md|text|json)?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(r"\s*```\s*$", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _strip_decorations(value: object) -> str:
        """Strip Markdown decorations to obtain pure prose.

        Removes code fences, inline backticks, HTML tags and ``#hashtag`` style
        tokens. Preserves paragraph structure.
        """
        text = MarkdownService._clean_text(value)
        text = re.sub(r"```[\w-]*", "", text)            # code fences
        text = text.replace("`", "")                     # inline backticks
        text = re.sub(r"<[^>]+>", "", text)              # HTML tags
        text = re.sub(r"(?<!\w)#\w[\w-]*", "", text)     # #hashtag tokens
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"(?m)[ \t]+$", "", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _format_paragraph(value: object) -> str:
        text = MarkdownService._clean_text(value)
        return re.sub(r"\n+", " ", text).strip()

    @staticmethod
    def _format_paragraph_clean(value: object) -> str:
        text = MarkdownService._strip_decorations(value)
        return re.sub(r"\n+", " ", text).strip()

    @staticmethod
    def _escape_table_cell(value: object) -> str:
        return MarkdownService._clean_text(value).replace("|", "\\|")

    # ------------------------------------------------------------------
    # Script & shot list parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_script_sections(script: object) -> list[tuple[str, str]]:
        """Split a free-form script into ``(label, body)`` sections.

        Returns ``[("", text)]`` when no recognised label is present.
        """
        text = MarkdownService._clean_text(script)
        if not text:
            return []

        labels = "|".join(
            re.escape(label)
            for label in sorted(MarkdownService._SCRIPT_LABELS, key=len, reverse=True)
        )
        label_pattern = re.compile(rf"(?im)(?:^|\n|(?<=\s))({labels})\s*:\s*")
        matches = list(label_pattern.finditer(text))
        if not matches:
            return [("", text)]

        sections: list[tuple[str, str]] = []
        for index, match in enumerate(matches):
            raw_label = match.group(1).lower()
            label = MarkdownService._SCRIPT_LABELS[raw_label]
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            body = text[start:end].strip(" \n:-")
            if body:
                sections.append((label, body))
        return sections

    @staticmethod
    def _format_script_raw(script: object) -> list[str]:
        """Markdown lines for the raw report (uses ``**Label:**`` bolding)."""
        sections = MarkdownService._parse_script_sections(script)
        if not sections:
            return ["Belum ada script yang dihasilkan."]

        if len(sections) == 1 and sections[0][0] == "":
            return [line.strip() for line in sections[0][1].split("\n") if line.strip()]

        lines: list[str] = []
        seen: set[str] = set()
        for label, body in sections:
            if label in seen:
                lines.append("")
                lines.append(body)
                continue
            if lines:
                lines.append("")
            lines.append(f"**{label}:** {body}")
            seen.add(label)
        return lines

    @staticmethod
    def _format_script_clean(script: object) -> list[str]:
        """Plain-text lines for the clean report (no Markdown emphasis)."""
        sections = MarkdownService._parse_script_sections(script)
        if not sections:
            return ["Belum ada script yang dihasilkan."]

        if len(sections) == 1 and sections[0][0] == "":
            text = MarkdownService._strip_decorations(sections[0][1])
            return [line.strip() for line in text.split("\n") if line.strip()]

        lines: list[str] = []
        for label, body in sections:
            cleaned_body = MarkdownService._strip_decorations(body)
            if lines:
                lines.append("")
            if label:
                lines.append(f"{label}:")
                lines.append(cleaned_body)
            else:
                lines.append(cleaned_body)
        return lines

    @staticmethod
    def _format_shot_list_items(shot_list: object, *, clean: bool = False) -> list[str]:
        """Return numbered shot-list items (without surrounding lines)."""
        text = MarkdownService._clean_text(shot_list)
        if not text:
            return ["Belum ada shot list yang dihasilkan."]

        if "|" in text:
            raw_items = text.split("|")
        elif re.search(r"\s+\d+[\).]\s+", text):
            raw_items = re.split(r"(?=\s+\d+[\).]\s+)", text)
        else:
            raw_items = text.split("\n")

        items: list[str] = []
        for item in raw_items:
            cleaned = re.sub(r"^\s*[-*]?\s*\d+[\).]\s*", "", item).strip()
            cleaned = cleaned.strip("-* ")
            if clean:
                cleaned = MarkdownService._strip_decorations(cleaned)
            if cleaned:
                items.append(cleaned)

        if not items:
            return [MarkdownService._strip_decorations(text) if clean else text]

        return [f"{idx}. {item}" for idx, item in enumerate(items, 1)]

    @staticmethod
    def _format_hashtags(hashtags: object) -> str:
        text = MarkdownService._clean_text(hashtags)
        tags = re.findall(r"#\w+", text)
        return " ".join(dict.fromkeys(tags)) if tags else text

    @staticmethod
    def _format_keywords(hashtags: object) -> str:
        """Return hashtag tokens as comma-separated plain keywords."""
        text = MarkdownService._clean_text(hashtags)
        tokens = re.findall(r"#(\w[\w-]*)", text)
        if tokens:
            return ", ".join(dict.fromkeys(tokens))
        # Fallback: best-effort cleanup if the LLM did not use the # prefix.
        return MarkdownService._strip_decorations(text)

    # ------------------------------------------------------------------
    # Raw markdown (rich) generator
    # ------------------------------------------------------------------

    @staticmethod
    def generate_raw_markdown(
        request_data: dict,
        trends: list[dict],
        contents: list[dict],
    ) -> str:
        """Generate the rich Markdown report (with emojis, tables, code fences)."""
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        fp = MarkdownService._format_paragraph
        ec = MarkdownService._escape_table_cell

        name = fp(request_data.get("name", "Creator")) or "Creator"
        niche = fp(request_data.get("niche", ""))
        region = fp(request_data.get("region", ""))
        language = fp(request_data.get("language", ""))
        duration = fp(request_data.get("duration", ""))

        content_map = {c.get("trend_id"): c for c in contents if c.get("trend_id")}

        lines: list[str] = [
            "# 🎵 TikTok Viral Trend Report",
            "",
            f"> Generated for **{name}** | {now}",
            "",
            "---",
            "",
            "## 📋 Creator Profile",
            "",
            "| Field | Value |",
            "|-------|-------|",
            f"| **Name** | {ec(name)} |",
            f"| **Niche** | {ec(niche)} |",
            f"| **Target Audience** | {ec(request_data.get('target_audience', ''))} |",
            f"| **Goal** | {ec(request_data.get('goal', ''))} |",
            f"| **Tone** | {ec(request_data.get('tone', ''))} |",
            f"| **Language** | {ec(language)} |",
            f"| **Region** | {ec(region)} |",
            f"| **Duration** | {ec(duration)} |",
            "",
            "---",
            "",
            f"## 🔥 Viral Trends Discovered ({len(trends)} trends)",
            "",
        ]

        for i, trend in enumerate(trends, 1):
            tid = trend.get("trend_id", "")
            trend_name = fp(trend.get("trend_name", "")) or "Unnamed Trend"
            lines += [
                f"### {i}. {trend_name}",
                "",
                f"**Trend ID:** `{tid}`  ",
                f"**Confidence:** {fp(trend.get('confidence_score', 'N/A'))}  ",
                f"**Possible Niches:** {fp(trend.get('possible_niches', ''))}",
                "",
                "**Summary:**  ",
                f"{fp(trend.get('summary', ''))}",
                "",
                "**Why It Fits You:**  ",
                f"{fp(trend.get('reason', ''))}",
                "",
                "---",
                "",
            ]

        lines += [
            f"## 🎬 Generated Content Scripts ({len(contents)} scripts)",
            "",
        ]

        for i, trend in enumerate(trends, 1):
            tid = trend.get("trend_id", "")
            content = content_map.get(tid)
            if not content:
                continue

            trend_name = fp(trend.get("trend_name", "")) or "Unnamed Trend"
            lines += [
                f"### Script {i}: {trend_name}",
                "",
                f"> **Trend ID:** `{tid}`",
                "",
                "#### 🪝 Hook (First 3 Seconds)",
                "",
                "```",
                fp(content.get("hook", "")),
                "```",
                "",
                "#### 📜 Full Script",
                "",
                *MarkdownService._format_script_raw(content.get("script", "")),
                "",
                "#### 🎥 Shot List",
                "",
                *MarkdownService._format_shot_list_items(content.get("shot_list", "")),
                "",
                "#### 📱 Caption",
                "",
                f"> {fp(content.get('caption', ''))}",
                "",
                "#### #️⃣ Hashtags",
                "",
                f"`{MarkdownService._format_hashtags(content.get('hashtags', ''))}`",
                "",
                "---",
                "",
            ]

        lines += [
            "",
            "*Report auto-generated by TikTok Trend Finder & Content Generator*",
            "*Powered by Openrouter LLM + Tavily Search*",
        ]

        return "\n".join(lines).strip() + "\n"

    # ------------------------------------------------------------------
    # Clean markdown (plain) generator
    # ------------------------------------------------------------------

    @staticmethod
    def generate_clean_markdown(
        request_data: dict,
        trends: list[dict],
        contents: list[dict],
    ) -> str:
        """Generate a structured plain Markdown report for human consumption.

        Output rules:

        * Headers use ``#`` / ``##`` / ``###`` only — no emojis.
        * No tables, code fences, blockquotes or inline backticks.
        * No ``#hashtag`` tokens; hashtag values are reformatted as keywords.
        * No HTML tags.
        """
        sd = MarkdownService._strip_decorations
        fpc = MarkdownService._format_paragraph_clean

        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        name = fpc(request_data.get("name", "Creator")) or "Creator"
        niche = fpc(request_data.get("niche", ""))
        target_audience = fpc(request_data.get("target_audience", ""))
        goal = fpc(request_data.get("goal", ""))
        tone = fpc(request_data.get("tone", ""))
        language = fpc(request_data.get("language", ""))
        region = fpc(request_data.get("region", ""))
        duration = fpc(request_data.get("duration", ""))

        content_map = {c.get("trend_id"): c for c in contents if c.get("trend_id")}

        lines: list[str] = [
            "# TikTok Viral Trend Report",
            "",
            f"Generated for {name} on {now}.",
            "",
            "## Creator Profile",
            "",
            f"- Name: {name}",
            f"- Niche: {niche}",
            f"- Target Audience: {target_audience}",
            f"- Goal: {goal}",
            f"- Tone: {tone}",
            f"- Language: {language}",
            f"- Region: {region}",
            f"- Duration: {duration}",
            "",
            f"## Viral Trends Discovered ({len(trends)} trends)",
            "",
        ]

        for i, trend in enumerate(trends, 1):
            trend_name = fpc(trend.get("trend_name", "")) or "Unnamed Trend"
            confidence = fpc(trend.get("confidence_score", "N/A"))
            possible_niches = fpc(trend.get("possible_niches", ""))
            summary = sd(trend.get("summary", ""))
            reason = sd(trend.get("reason", ""))

            lines += [
                f"### {i}. {trend_name}",
                "",
                f"- Confidence: {confidence}",
                f"- Possible Niches: {possible_niches}",
                "",
                "Summary:",
                summary or "-",
                "",
                "Why It Fits You:",
                reason or "-",
                "",
            ]

        lines += [
            f"## Generated Content Scripts ({len(contents)} scripts)",
            "",
        ]

        for i, trend in enumerate(trends, 1):
            tid = trend.get("trend_id", "")
            content = content_map.get(tid)
            if not content:
                continue

            trend_name = fpc(trend.get("trend_name", "")) or "Unnamed Trend"
            hook = fpc(content.get("hook", ""))
            caption = fpc(content.get("caption", ""))
            keywords = MarkdownService._format_keywords(content.get("hashtags", ""))

            lines += [
                f"### Script {i}: {trend_name}",
                "",
                "Hook (first 3 seconds):",
                hook or "-",
                "",
                "Full Script:",
                "",
                *MarkdownService._format_script_clean(content.get("script", "")),
                "",
                "Shot List:",
                "",
                *MarkdownService._format_shot_list_items(content.get("shot_list", ""), clean=True),
                "",
                "Caption:",
                caption or "-",
                "",
                f"Keywords: {keywords or '-'}",
                "",
            ]

        lines += [
            "",
            "Report auto-generated by TikTok Trend Finder and Content Generator.",
            "Powered by Openrouter LLM and Tavily Search.",
        ]

        text = "\n".join(lines).strip() + "\n"
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    # ------------------------------------------------------------------
    # Backwards-compatible alias
    # ------------------------------------------------------------------

    @staticmethod
    def generate_markdown(
        request_data: dict,
        trends: list[dict],
        contents: list[dict],
    ) -> str:
        """Alias kept for callers that still expect the original method name."""
        return MarkdownService.generate_raw_markdown(request_data, trends, contents)

    # ------------------------------------------------------------------
    # File IO
    # ------------------------------------------------------------------

    @staticmethod
    def _build_filename(request_id: str) -> str:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return f"tiktok_report_{timestamp}_{request_id[:8]}.md"

    @staticmethod
    def _write(content: str, output_dir: str, filename: str) -> str:
        directory = Path(output_dir)
        directory.mkdir(parents=True, exist_ok=True)
        filepath = directory / filename
        filepath.write_text(content, encoding="utf-8")
        return str(filepath)

    @staticmethod
    def save_raw_markdown(
        content: str,
        request_id: str,
        filename: str | None = None,
    ) -> str:
        """Persist the raw report to ``settings.markdown_output_raw_dir``."""
        return MarkdownService._write(
            content,
            settings.markdown_output_raw_dir,
            filename or MarkdownService._build_filename(request_id),
        )

    @staticmethod
    def save_clean_markdown(
        content: str,
        request_id: str,
        filename: str | None = None,
    ) -> str:
        """Persist the clean report to ``settings.markdown_output_clean_dir``."""
        return MarkdownService._write(
            content,
            settings.markdown_output_clean_dir,
            filename or MarkdownService._build_filename(request_id),
        )

    @staticmethod
    def save_reports(
        request_data: dict,
        trends: list[dict],
        contents: list[dict],
        request_id: str,
    ) -> tuple[str, str]:
        """Generate and persist both reports.

        Both files share the same filename so a raw/clean pair can be matched
        by basename. Returns ``(raw_path, clean_path)``.
        """
        raw_md = MarkdownService.generate_raw_markdown(request_data, trends, contents)
        clean_md = MarkdownService.generate_clean_markdown(request_data, trends, contents)
        filename = MarkdownService._build_filename(request_id)

        raw_path = MarkdownService.save_raw_markdown(raw_md, request_id, filename)
        clean_path = MarkdownService.save_clean_markdown(clean_md, request_id, filename)
        return raw_path, clean_path

    # Backwards-compat: existing callers expect ``save_markdown`` writing the
    # rich/raw report to disk.
    @staticmethod
    def save_markdown(content: str, request_id: str) -> str:
        return MarkdownService.save_raw_markdown(content, request_id)
