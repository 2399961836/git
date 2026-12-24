"""知识库切片与索引构建。

用法：
    python knowledge/build_index.py
产物：
    knowledge/index.json（按 `##` 小节切片的 chunk 列表，id 形如 chunk-01）
"""
from __future__ import annotations

import json
import re
from pathlib import Path

KNOWLEDGE_DIR = Path(__file__).resolve().parent
INDEX_PATH = KNOWLEDGE_DIR / "index.json"

SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")
TITLE_RE = re.compile(r"^#\s+(.+?)\s*$")


def parse_document(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    doc_title = path.stem
    in_fence = False
    for line in lines:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = TITLE_RE.match(line)
        if m:
            doc_title = m.group(1)
            break

    sections: list[tuple[str, list[str]]] = []
    current_title: str | None = None
    current_lines: list[str] = []
    in_fence = False
    for line in lines:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            if current_title is not None:
                current_lines.append(line)
            continue

        m = None if in_fence else SECTION_RE.match(line)
        if m:
            if current_title is not None:
                sections.append((current_title, current_lines))
            current_title = m.group(1)
            current_lines = []
        elif current_title is not None:
            current_lines.append(line)
    if current_title is not None:
        sections.append((current_title, current_lines))

    if not sections:
        sections = [("正文", lines)]

    chunks = []
    for section_title, body_lines in sections:
        body = "\n".join(body_lines).strip()
        if not body:
            continue
        chunks.append({
            "doc": path.name,
            "doc_title": doc_title,
            "section": section_title,
            "title": f"{doc_title} · {section_title}",
            "text": body,
        })
    return chunks


def build() -> dict:
    docs = sorted(KNOWLEDGE_DIR.glob("*.md"))
    chunks: list[dict] = []
    for path in docs:
        chunks.extend(parse_document(path))

    numbered = []
    for i, chunk in enumerate(chunks, start=1):
        numbered.append({"id": f"chunk-{i:02d}", **chunk})

    index = {
        "version": 1,
        "doc_count": len(docs),
        "chunk_count": len(numbered),
        "chunks": numbered,
    }
    INDEX_PATH.write_text(
        json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return index


if __name__ == "__main__":
    idx = build()
    print(f"docs={idx['doc_count']} chunks={idx['chunk_count']} -> {INDEX_PATH}")
    for ch in idx["chunks"]:
        print(f"  {ch['id']}  {ch['doc']}  ## {ch['section']}  ({len(ch['text'])} chars)")
