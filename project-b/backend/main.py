"""FastAPI 服务：多智能体 API + 前端静态页面。

启动：
    python backend/main.py          # http://127.0.0.1:8000/
    或 uvicorn backend.main:app --port 8000
接口：
    GET  /api/health                模型配置与 Mock 状态
    POST /api/profile               学情诊断
    POST /api/generate              画像→检索→生成→审核→定稿（含决策日志）
    POST /api/feedback              提交练习得分/反馈（动态迭代）
    GET  /api/report?learner_id=1   学情报告（掌握度雷达 + 进度）
    GET  /api/knowledge/search?q=   检索调试
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend import agents, db
from backend.orchestrator import build_llms, orchestrate
from backend.rag import search

app = FastAPI(title="领域知识个性化生成与多智能体协同决策系统", version="0.4")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

SESSIONS: dict[int, dict] = {}   # learner_id -> 最近一次生成结果

MODULES = ["M1 语言基础", "M2 NumPy", "M3 Pandas", "M4 可视化", "M5 分析思维"]
SKILL_TO_MODULE = {
    "Python语法": 0, "数据结构": 0, "条件与循环": 0, "函数": 0, "列表": 0, "字典": 0,
    "NumPy": 1, "数组": 1,
    "Pandas": 2, "数据清洗": 2, "Pandas分组": 2, "合并与透视": 2, "分组聚合": 2,
    "可视化": 3, "Matplotlib": 3,
    "报告写作": 4,
}
STAGE_PERCENT = {"M1": 20, "M2": 35, "M3": 55, "M4": 70, "M5": 85}


class ProfileRequest(BaseModel):
    input: str


class GenerateRequest(BaseModel):
    input: str
    top_k: int = 6
    simulate_reject: int = 0


class FeedbackRequest(BaseModel):
    learner_id: int
    quiz_score: float | None = None
    feedback: str = ""


def compute_report(profile: dict, records: list[dict]) -> dict:
    """掌握度雷达（5 模块）+ 总进度：基础值 ± 已掌握/弱项修正，练习得分与学习次数加权。"""
    mastery = {name: 40.0 for name in MODULES}
    for skill in profile.get("mastered_skills", []):
        idx = SKILL_TO_MODULE.get(skill)
        if idx is not None:
            mastery[MODULES[idx]] = min(95, mastery[MODULES[idx]] + 25)
    for skill in profile.get("weak_points", []):
        idx = SKILL_TO_MODULE.get(skill)
        if idx is not None:
            mastery[MODULES[idx]] = max(10, mastery[MODULES[idx]] - 20)
    scores = [r["quiz_score"] for r in records if r.get("quiz_score") is not None]
    avg = round(sum(scores) / len(scores), 1) if scores else None
    progress = STAGE_PERCENT.get(profile.get("recommended_stage", "M1"), 20)
    progress += 5 * len(records) + (int(avg * 0.2) if avg is not None else 0)
    return {
        "modules": MODULES,
        "mastery": [round(mastery[m]) for m in MODULES],
        "progress": min(95, progress),
        "avg_quiz_score": avg,
        "records": records,
    }


@app.get("/api/health")
def api_health():
    llms = build_llms()
    return {"mock": any(c.mock for c in llms.values()),
            "models": {k: v.describe() for k, v in llms.items()}}


@app.post("/api/profile")
def api_profile(req: ProfileRequest):
    return agents.diagnose(build_llms()["diagnosis"], req.input)


@app.post("/api/generate")
def api_generate(req: GenerateRequest):
    req.top_k = max(1, min(10, req.top_k))
    req.simulate_reject = max(0, min(2, req.simulate_reject))
    try:
        result = orchestrate(req.input, top_k=req.top_k,
                             simulate_reject_first=req.simulate_reject, logger=lambda *_: None)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(400, str(exc))
    if result["status"] == "out_of_scope":
        return result
    saved = db.save_run(result)
    session = {**result, "learner_id": saved["learner_id"], "run_id": saved["run_id"],
               "resource_ids": saved["resource_ids"]}
    SESSIONS[saved["learner_id"]] = session
    return session


@app.post("/api/feedback")
def api_feedback(req: FeedbackRequest):
    session = SESSIONS.get(req.learner_id)
    resource_id = session["resource_ids"]["quiz"] if session else 0
    row = db.get_learner(req.learner_id)
    if not row:
        raise HTTPException(404, "learner not found")
    record_id = db.add_learning_record(req.learner_id, resource_id, req.quiz_score, req.feedback)
    profile = json.loads(row["profile_json"])
    return {"ok": True, "record_id": record_id,
            "report": compute_report(profile, db.list_records(req.learner_id))}


@app.get("/api/report")
def api_report(learner_id: int):
    row = db.get_learner(learner_id)
    if not row:
        raise HTTPException(404, "learner not found")
    profile = json.loads(row["profile_json"])
    return {"profile": profile, **compute_report(profile, db.list_records(learner_id))}


@app.get("/api/knowledge/search")
def api_knowledge_search(q: str, k: int = 5):
    return {"hits": search(q, top_k=k)}


app.mount("/", StaticFiles(directory=str(ROOT / "frontend"), html=True), name="frontend")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
