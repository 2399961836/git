"""本地关键词检索（BM25 简化版），仅依赖 Python 标准库。

用法：
    python backend/rag.py "Pandas 缺失值填充"
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = ROOT / "knowledge" / "index.json"

_ASCII_RE = re.compile(r"[a-z0-9_]+")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]+")


def tokenize(text: str) -> list[str]:
    """英文/标识符按词切分；中文按二元组切分，无需分词库。"""
    text = text.lower()
    tokens = _ASCII_RE.findall(text)
    for seg in _CJK_RE.findall(text):
        if len(seg) == 1:
            tokens.append(seg)
        else:
            tokens.extend(seg[i:i + 2] for i in range(len(seg) - 1))
    return tokens


@lru_cache(maxsize=1)
def _load():
    if not INDEX_PATH.exists():
        raise RuntimeError(
            f"知识库索引不存在：{INDEX_PATH}\n请先运行：python knowledge/build_index.py")
    data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    if not data.get("chunks"):
        raise RuntimeError("知识库索引为空，请检查 knowledge/ 下的 Markdown 文档后重建索引")
    chunks = data["chunks"]
    docs_tokens = []
    df: Counter = Counter()
    total_len = 0
    for ch in chunks:
        tokens = tokenize(ch["title"] + "\n" + ch["text"])
        docs_tokens.append((Counter(tokens), len(tokens)))
        total_len += len(tokens)
        df.update(set(tokens))
    avgdl = total_len / max(len(chunks), 1)
    return chunks, docs_tokens, df, avgdl


def search(query: str, top_k: int = 5, doc: str | None = None) -> list[dict]:
    """按 BM25 相关度返回 top_k 个切片，id 形如 chunk-03。"""
    chunks, docs_tokens, df, avgdl = _load()
    q_tokens = tokenize(query)
    if not q_tokens:
        return []

    n = len(chunks)
    k1, b = 1.5, 0.75
    q_unique = set(q_tokens)
    scored = []
    for ch, (tf, dl) in zip(chunks, docs_tokens):
        if doc and doc not in ch["doc"]:
            continue
        score = 0.0
        for t in q_unique:
            f = tf.get(t, 0)
            if f == 0:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            score += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / avgdl))
        if score > 0:
            scored.append((score, ch))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [{
        "id": ch["id"],
        "doc": ch["doc"],
        "doc_title": ch["doc_title"],
        "section": ch["section"],
        "title": ch["title"],
        "text": ch["text"],
        "score": round(score, 4),
    } for score, ch in scored[:top_k]]


def get_chunk(chunk_id: str) -> dict | None:
    chunks, *_ = _load()
    for ch in chunks:
        if ch["id"] == chunk_id:
            return ch
    return None


def format_context(results: list[dict]) -> str:
    """拼接为可注入提示词的检索上下文，块编号形式 [chunk-XX]。"""
    return "\n\n".join(
        f"[{r['id']}] {r['title']}\n{r['text']}" for r in results
    )


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    query = " ".join(sys.argv[1:]) or "Pandas 缺失值填充"
    hits = search(query, top_k=5)
    print(f"query: {query}  (hits={len(hits)})")
    for h in hits:
        preview = h["text"].replace("\n", " ")[:80]
        print(f"  {h['id']}  score={h['score']:<9} {h['title']}  | {preview}")
