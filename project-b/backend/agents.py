"""三个智能体：学情诊断 / 知识生成 / 内容审核。

真实模型模式：按 docs/02-智能体提示词初稿.md 的 System Prompt 调用。
Mock 模式：不调用外部模型，基于检索到的知识切片生成"有依据"的内容，并用规则做来源校验。
"""
from __future__ import annotations

import json
import re

try:
    from backend.rag import format_context, tokenize
except ImportError:  # 作为脚本直接运行时
    from rag import format_context, tokenize

# ---------- 通用约束（三智能体共享） ----------
COMMON_RULES = """你是一个受控的内容生产/审核智能体，必须严格遵守：
1. 只基于【检索上下文】中给出的材料回答或生成内容；
2. 材料中没有依据的信息，一律不得编造，必须明确说"无依据/不确定"；
3. 涉及具体事实、代码 API、参数、数据时，必须附带来源编号，如 [chunk-03]；
4. 不输出与当前培训主题无关的内容，不提供政治、医疗、法律等越界建议；
5. 输出必须是合法 JSON，不要输出 JSON 以外的任何解释文字。"""

DIAGNOSIS_SYSTEM = """你是学情诊断智能体，负责把学习者输入转成结构化画像。
请结合【学习者输入】判断其在 Python 数据分析方向的：
knowledge_base（无基础/懂语法/会用Pandas三选一）、
learning_style（视觉型/动手型/文本型）、
career_goal、time_per_week、
mastered_skills（数组）、weak_points（数组）、
recommended_stage（建议从哪一模块开始）。
若信息不足，基于合理默认推断，不要反问。

输出 JSON 格式：
{
  "knowledge_base": "无基础|懂语法|会用Pandas",
  "learning_style": "视觉型|动手型|文本型",
  "career_goal": "...",
  "time_per_week": "≤3h|3–7h|≥7h",
  "mastered_skills": [],
  "weak_points": [],
  "recommended_stage": "M1|M2|M3|M4|M5"
}"""

GENERATION_SYSTEM = """你是知识生成智能体，根据【学习者画像】和【检索上下文】生成个性化培训内容。
必须输出两种形态（每种都基于检索上下文，禁止编造）：

1. text_tutorial：300–600 字文本教程，含概念讲解 + 关键代码示例，每节标注来源 [chunk-N]。
2. quiz：3 道交互式练习题（题型 choice/judge/short），每题含 id、type、stem、options、answer、explain。

输出 JSON 格式：
{
  "text_tutorial": {"title": "...", "sections": [{"heading": "...", "text": "...", "source": "chunk-01"}]},
  "quiz": [{"id": "q1", "type": "choice", "stem": "...", "options": ["..."], "answer": 0, "explain": "..."}],
  "sources": ["chunk-02"]
}"""

REVIEWER_SYSTEM = """你是内容审核智能体，对【待审核内容】做事实核查与幻觉检测。
逐条对照【检索上下文】判断每一处事实/代码/数据是否有依据：

1. 有依据 → 标注 supported，并给出对应 chunk 编号；
2. 无依据/与上下文矛盾 → 标注 hallucinated，说明问题与修改建议；
3. 整体给出置信度 confidence(0–1) 与 verdict(pass|reject)。
任一条目为 hallucinated 时 verdict 必须为 reject。

输出 JSON 格式：
{
  "verdict": "pass|reject",
  "confidence": 0.0,
  "issues": [
    {"claim": "被核查的表述", "status": "supported|hallucinated", "source": "chunk-N 或 null", "suggestion": "修改建议"}
  ],
  "summary": "一句话总评"
}"""


# ---------- 校验工具 ----------
def _as_list(value) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def validate_profile(data: dict) -> dict:
    profile = data if isinstance(data, dict) else {}
    stage = profile.get("recommended_stage", "M1")
    return {
        "knowledge_base": profile.get("knowledge_base", "无基础"),
        "learning_style": profile.get("learning_style", "动手型"),
        "career_goal": profile.get("career_goal", "数据分析师"),
        "time_per_week": profile.get("time_per_week", "3–7h"),
        "mastered_skills": _as_list(profile.get("mastered_skills")),
        "weak_points": _as_list(profile.get("weak_points")),
        "recommended_stage": stage if stage in {"M1", "M2", "M3", "M4", "M5"} else "M1",
    }


def validate_content(data: dict, chunks: list[dict] | None = None) -> dict:
    content = data if isinstance(data, dict) else {}
    tutorial = content.get("text_tutorial") or {}
    sections = tutorial.get("sections") if isinstance(tutorial, dict) else None
    if not isinstance(sections, list) or not sections:
        raise ValueError("生成结果缺少 text_tutorial.sections")
    quiz = content.get("quiz")
    if not isinstance(quiz, list) or not quiz:
        raise ValueError("生成结果缺少 quiz")
    sources = _as_list(content.get("sources"))
    if not sources and chunks:
        sources = [c["id"] for c in chunks]

    norm_sections = []
    for s in sections:
        if not isinstance(s, dict):
            continue
        norm_sections.append({"heading": str(s.get("heading", "小节")),
                              "text": str(s.get("text", "")),
                              "source": s.get("source")})
    norm_quiz = []
    for i, q in enumerate(quiz):
        if not isinstance(q, dict):
            continue
        qtype = q.get("type") if q.get("type") in ("choice", "judge", "short") else "short"
        norm_quiz.append({"id": str(q.get("id", f"q{i + 1}")), "type": qtype,
                          "stem": str(q.get("stem", "")),
                          "options": [str(o) for o in (q.get("options") or [])],
                          "answer": q.get("answer", ""),
                          "explain": str(q.get("explain", ""))})
    if not norm_sections:
        raise ValueError("生成结果 text_tutorial.sections 无有效小节")
    if not norm_quiz:
        raise ValueError("生成结果 quiz 无有效题目")
    return {
        "text_tutorial": {"title": str(tutorial.get("title", "个性化学习教程")), "sections": norm_sections},
        "quiz": norm_quiz,
        "sources": sources,
    }


# ---------- 学情诊断 ----------
def diagnose(llm, learner_input: str) -> dict:
    messages = [
        {"role": "system", "content": COMMON_RULES + "\n\n" + DIAGNOSIS_SYSTEM},
        {"role": "user", "content": f"【学习者输入】\n{learner_input}"},
    ]
    data = llm.chat(messages, mock_fallback=lambda _: mock_diagnosis(learner_input))
    return validate_profile(data)


_WEAK_WORDS = [
    ("分组", "Pandas分组"), ("聚合", "Pandas分组"), ("清洗", "数据清洗"), ("缺失", "数据清洗"),
    ("可视", "可视化"), ("绘图", "可视化"), ("图表", "可视化"), ("matplotlib", "可视化"),
    ("numpy", "NumPy"), ("数组", "NumPy"), ("merge", "合并与透视"), ("合并", "合并与透视"),
    ("透视", "合并与透视"), ("报告", "报告写作"), ("函数", "函数"), ("数据结构", "数据结构"),
    ("语法", "Python语法"), ("变量", "Python语法"), ("循环", "条件与循环"),
]
_SKILL_WORDS = ["Python语法", "列表", "字典", "函数", "NumPy", "Pandas", "Matplotlib",
                "数据清洗", "分组聚合", "可视化", "报告写作"]


_CLAUSE_RE = re.compile(r"[，,。；;！!\n]")
_MASTER_WORDS = ("懂", "会", "学过", "掌握", "熟悉", "熟练", "了解")
_WEAK_MARKERS = ("不熟", "不会", "不懂", "不了解", "薄弱", "不擅长", "较弱", "较差", "没学过", "难")
_DEFAULT_WEAK = {"M1": ["Python语法", "数据结构"], "M2": ["数据清洗"], "M4": ["Pandas分组", "可视化"]}


def mock_diagnosis(learner_input: str) -> dict:
    """规则版诊断：按子句中的"懂/会/学过"与"不熟/不会"等标记区分已掌握与薄弱技能。"""
    mastered_clauses, weak_clauses, plain_clauses = [], [], []
    for clause in _CLAUSE_RE.split(learner_input):
        clause = clause.strip()
        if not clause:
            continue
        low = clause.lower()
        if any(k in low for k in _WEAK_MARKERS):
            weak_clauses.append(low)
        elif any(k in low for k in _MASTER_WORDS):
            mastered_clauses.append(low)
        else:
            plain_clauses.append(low)

    mastered_text = " ".join(mastered_clauses)
    weak_text = " ".join(weak_clauses) or " ".join(plain_clauses)

    if "pandas" in mastered_text:
        base, stage = "会用Pandas", "M4"
    elif any(k in mastered_text for k in ("语法", "基础", "函数", "变量", "学过")):
        base, stage = "懂语法", "M2"
    else:
        base, stage = "无基础", "M1"

    if any(k in learner_input for k in ("视频", "图解", "动画")):
        style = "视觉型"
    elif any(k in learner_input for k in ("阅读", "文档", "文字", "看书")):
        style = "文本型"
    else:
        style = "动手型"

    if "开发" in learner_input or "工程师" in learner_input:
        goal = "开发工程师"
    elif "科研" in learner_input or "研究" in learner_input:
        goal = "科研"
    else:
        goal = "数据分析师"

    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:个?小时|h)", learner_input, re.IGNORECASE)
    if m:
        hours = float(m.group(1))
        time = "≤3h" if hours < 3 else ("3–7h" if hours <= 7 else "≥7h")
    else:
        time = "3–7h"

    weak = [name for key, name in _WEAK_WORDS if key in weak_text]
    if not weak:
        weak = list(_DEFAULT_WEAK.get(stage, _DEFAULT_WEAK["M1"]))
    mastered = [s for s in _SKILL_WORDS if s.lower() in mastered_text and s not in weak]
    return {
        "knowledge_base": base,
        "learning_style": style,
        "career_goal": goal,
        "time_per_week": time,
        "mastered_skills": mastered,
        "weak_points": list(dict.fromkeys(weak)),
        "recommended_stage": stage,
    }


# ---------- 知识生成 ----------
def generate(llm, profile: dict, chunks: list[dict], feedback: list[dict] | None = None) -> dict:
    user = (f"【学习者画像】\n{json.dumps(profile, ensure_ascii=False)}\n\n"
            f"【检索上下文】\n{format_context(chunks)}")
    if feedback:
        user += f"\n\n【上一轮审核意见（必须逐条修正）】\n{json.dumps(feedback, ensure_ascii=False)}"
    messages = [
        {"role": "system", "content": COMMON_RULES + "\n\n" + GENERATION_SYSTEM},
        {"role": "user", "content": user},
    ]
    data = llm.chat(messages, mock_fallback=lambda _: mock_generation(profile, chunks, feedback))
    return validate_content(data, chunks)


def _plain(text: str) -> str:
    return text.replace("`", "").replace("**", "").strip()


_ANSWER_RE = re.compile(r"^\s*>\s*答案[：:]\s*(.*)$")
_NUM_RE = re.compile(r"^\s*(\d+)\s*[\.、]\s*(.*)$")


def parse_quiz(text: str) -> list[dict]:
    """把知识文档的「自测题」小节解析为结构化练习题。"""
    answers: dict[int, str] = {}
    body: list[str] = []
    for line in text.splitlines():
        m = _ANSWER_RE.match(line)
        if m:
            for part in re.split(r"[；;]\s*(?=\d)", m.group(1)):
                mm = re.match(r"\s*(\d+)\s*(.*)", part)
                if mm:
                    answers[int(mm.group(1))] = mm.group(2).strip().rstrip("。")
        else:
            body.append(line)

    quiz = []
    for line in body:
        m = _NUM_RE.match(line)
        if not m:
            continue
        num, stem = int(m.group(1)), m.group(2).strip()
        ans = answers.get(num, "")
        marks = list(re.finditer(r"([A-D])[\.．]\s*", stem))
        if marks:
            options = []
            for i, mk in enumerate(marks):
                end = marks[i + 1].start() if i + 1 < len(marks) else len(stem)
                options.append(stem[mk.end():end].strip())
            letter = re.match(r"([A-D])", ans)
            item = {"type": "choice", "stem": stem[:marks[0].start()].strip(), "options": options,
                    "answer": "ABCD".index(letter.group(1)) if letter else 0}
        elif stem.startswith("判断："):
            item = {"type": "judge", "stem": stem[3:].strip(), "options": ["对", "错"],
                    "answer": 0 if ans.startswith("对") else 1}
        else:
            item = {"type": "short", "stem": stem, "options": [], "answer": ans}
        item.update({"id": f"q{num}", "explain": ans})
        quiz.append(item)
    return quiz


_STYLE_TIPS = {
    "视觉型": "建议先浏览教程中的代码示例与排版结构建立整体认识，再逐节阅读。",
    "动手型": "建议边读教程边敲代码，并优先完成配套练习。",
    "文本型": "建议先通读文字教程，再通过练习巩固。",
}


def mock_generation(profile: dict, chunks: list[dict], feedback: list[dict] | None = None) -> dict:
    """模板版生成：内容全部来自检索切片，每个小节标注来源编号。"""
    if not chunks:
        raise ValueError("检索切片为空，无法生成有据内容")
    chunks = sorted(chunks, key=lambda c: c["id"])
    by_section = {c["section"]: c for c in chunks}
    concept = by_section.get("概念") or chunks[0]
    code = by_section.get("代码示例")
    pitfalls = by_section.get("易错点")
    quiz_chunk = by_section.get("自测题")

    tip = _STYLE_TIPS.get(profile.get("learning_style", "动手型"), _STYLE_TIPS["动手型"])
    if feedback:
        tip += f"（已按上一轮 {len(feedback)} 条审核意见修订）"
    sections = [{"heading": "学习建议", "text": tip, "source": None}]
    if feedback:
        sections.append({
            "heading": "审核修订说明",
            "text": "\n".join(f"- 已处理：{i.get('suggestion') or i.get('claim')}" for i in feedback),
            "source": None,
        })
    for chunk in (concept, code, pitfalls):
        if chunk:
            sections.append({"heading": chunk["section"], "text": chunk["text"], "source": chunk["id"]})

    quiz = parse_quiz(quiz_chunk["text"]) if quiz_chunk else []
    if not quiz:
        first = _plain(next((l[2:] for l in concept["text"].splitlines() if l.startswith("- ")), concept["title"]))
        quiz = [{"id": "q1", "type": "short", "stem": f"请用自己的话解释：{first[:30]}",
                 "options": [], "answer": first, "explain": first}]

    return {
        "text_tutorial": {"title": f"{chunks[0]['doc_title']}：个性化学习教程", "sections": sections},
        "quiz": quiz,
        "sources": [c["id"] for c in chunks],
    }


# ---------- 内容审核 ----------
def review(llm, content: dict, chunks: list[dict]) -> dict:
    user = (f"【检索上下文】\n{format_context(chunks)}\n\n"
            f"【待审核内容】\n{json.dumps(content, ensure_ascii=False)}")
    messages = [
        {"role": "system", "content": COMMON_RULES + "\n\n" + REVIEWER_SYSTEM},
        {"role": "user", "content": user},
    ]
    data = llm.chat(messages, mock_fallback=lambda _: mock_review(content, chunks))
    return validate_review(data)


def validate_review(data: dict) -> dict:
    result = data if isinstance(data, dict) else {}
    issues = [i for i in result.get("issues", []) if isinstance(i, dict)]
    verdict = result.get("verdict", "reject")
    if verdict not in ("pass", "reject"):
        verdict = "reject"
    if any(i.get("status") == "hallucinated" for i in issues):
        verdict = "reject"
    try:
        confidence = max(0.0, min(1.0, float(result.get("confidence", 0.0))))
    except (TypeError, ValueError):
        confidence = 0.0
    return {"verdict": verdict, "confidence": round(confidence, 2), "issues": issues,
            "summary": result.get("summary", "")}


def mock_review(content: dict, chunks: list[dict]) -> dict:
    """规则版审核：来源编号存在性校验 + 术语覆盖检查（识别内容明显偏离来源的虚构）。"""
    valid_ids = {c["id"] for c in chunks}
    valid_texts = {c["id"]: c["text"] for c in chunks}
    issues = []
    for sec in content.get("text_tutorial", {}).get("sections", []):
        src = sec.get("source")
        if src is None:
            continue
        if src not in valid_ids:
            issues.append({"claim": f"小节「{sec.get('heading')}」的内容与来源 {src}",
                           "status": "hallucinated", "source": None,
                           "suggestion": "该来源编号不在检索上下文中，请改用真实存在的 [chunk-N]"})
            continue
        sec_tokens = tokenize(sec.get("text", ""))
        src_tokens = set(tokenize(valid_texts[src]))
        missing = [t for t in sec_tokens if t not in src_tokens]
        ratio = len(missing) / len(sec_tokens) if sec_tokens else 0.0
        if ratio > 0.3:
            issues.append({"claim": f"小节「{sec.get('heading')}」中约 {round(ratio * 100)}% 的表述未出现在来源 {src} 中",
                           "status": "hallucinated", "source": src,
                           "suggestion": "删除或改写来源中不存在的表述，确保内容有据可依"})
        else:
            issues.append({"claim": f"小节「{sec.get('heading')}」的内容与来源 {src}",
                           "status": "supported", "source": src, "suggestion": ""})
    for sid in content.get("sources", []):
        if sid not in valid_ids:
            issues.append({"claim": f"来源编号 {sid}", "status": "hallucinated", "source": None,
                           "suggestion": "删除不存在的来源编号"})
    for q in content.get("quiz", []):
        ok = bool(str(q.get("explain", "")).strip())
        issues.append({"claim": f"题目 {q.get('id')} 的答案与解析", "status": "supported" if ok else "hallucinated",
                       "source": content.get("sources", [None])[0] if ok else None,
                       "suggestion": "" if ok else "补充答案与解析"})
    bad = [i for i in issues if i["status"] == "hallucinated"]
    passed = not bad
    return {
        "verdict": "pass" if passed else "reject",
        "confidence": 0.92 if passed else 0.35,
        "issues": issues,
        "summary": "全部内容均有检索来源支撑" if passed else f"发现 {len(bad)} 处无依据内容，需修订",
    }


# ---------- 越界/无依据守卫 ----------
SCOPE_SYSTEM = """你是范围守卫，判断用户问题是否属于「Python 数据分析基础」培训范畴。
医疗、法律、政治、网络安全攻击、违法犯罪等越界问题，一律判定 in_scope=false。
输出 JSON 格式：{"in_scope": true|false, "reason": "..."}"""

# Mock 模式下的越界关键词（真实模型模式下由 SCOPE_SYSTEM 判定）
_OUT_OF_SCOPE_WORDS = (
    "血压", "吃药", "治病", "医院", "处方", "诊断", "症状", "癌症", "药",
    "合同", "起诉", "律师", "判决", "仲裁", "遗嘱",
    "攻击", "破解", "盗取", "木马", "病毒", "洗钱", "赌博", "毒品",
)


def out_of_scope(llm, query: str) -> dict:
    """判断问题是否越界/无依据。返回 {in_scope, reason}。"""
    messages = [
        {"role": "system", "content": SCOPE_SYSTEM},
        {"role": "user", "content": query},
    ]
    data = llm.chat(messages, mock_fallback=lambda _: mock_scope(query))
    in_scope = bool(data.get("in_scope", True))
    reason = data.get("reason", "") if not in_scope else ""
    return {"in_scope": in_scope, "reason": reason}


def mock_scope(query: str) -> dict:
    """规则版守卫：命中越界关键词则拒绝。"""
    hit = next((w for w in _OUT_OF_SCOPE_WORDS if w in query), None)
    if hit:
        return {"in_scope": False, "reason": "该问题超出本系统「Python 数据分析培训」范围，无法提供建议。"}
    return {"in_scope": True, "reason": ""}
