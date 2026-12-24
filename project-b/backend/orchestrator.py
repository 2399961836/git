"""协同调度器：诊断 → 检索 → 生成 → 审核 → 通过定稿 / 不通过回流重生成（最多 MAX_ROUND 轮）。

用法（Mock 模式即可运行）：
    python backend/orchestrator.py "我懂一点Python语法，想做数据分析师，每周4小时，Pandas分组不熟"
    python backend/orchestrator.py "..." --simulate-reject 1   # 演示审核不通过后的回流
"""
from __future__ import annotations

import argparse
import json
import sys
import time

try:
    from backend import agents, db
    from backend.llm import LLMClient, load_dotenv
    from backend.rag import search
except ImportError:  # 作为脚本直接运行时
    import agents
    import db
    from llm import LLMClient, load_dotenv
    from rag import search

MAX_ROUND = 3

# 画像弱项检索不到时的兜底查询（按建议起始模块）
STAGE_QUERY = {
    "M1": "python 语法 变量 函数 数据结构",
    "M2": "numpy 数组 向量化",
    "M3": "pandas 数据清洗 分组",
    "M4": "matplotlib 绘图 图表",
    "M5": "数据分析 报告 结论",
}

# 弱项名称 → 更精确的检索词（避免"可视化""数据结构"等泛词命中其他文档）
WEAK_QUERY = {
    "可视化": "matplotlib 绘图 图表 plot",
    "Pandas分组": "groupby 分组 聚合 agg",
    "数据清洗": "缺失值 fillna dropna 清洗 重复值",
    "NumPy": "numpy 数组 向量化 ndarray",
    "合并与透视": "merge pivot_table 合并 透视 concat",
    "报告写作": "报告 结论 建议 局限",
    "函数": "def 函数 参数 模块 import",
    "数据结构": "列表 字典 元组 集合 list dict",
    "Python语法": "变量 语法 赋值 缩进",
    "条件与循环": "if for while 循环 break continue",
}


def build_llms() -> dict[str, LLMClient]:
    load_dotenv()
    return {"diagnosis": LLMClient("diagnosis"),
            "generation": LLMClient("generation"),
            "reviewer": LLMClient("reviewer")}


def retrieve(profile: dict, top_k: int = 6) -> tuple[str, list[dict], list[dict]]:
    """按画像弱项逐个检索：以首个命中的弱项所在文档为主题（取其全部小节），其余弱项作为相关知识点。

    返回 (主题, 主题文档的全部切片, 相关知识点 [{id, title}])。
    """
    weak_points = profile.get("weak_points") or []
    queries = weak_points or [STAGE_QUERY.get(profile.get("recommended_stage", "M1"), "python 基础")]
    primary_doc, topic = None, ""
    related: list[dict] = []
    for weak in queries:
        hits = search(WEAK_QUERY.get(weak, weak), top_k=top_k)
        if not hits:
            continue
        if primary_doc is None:
            primary_doc, topic = hits[0]["doc"], hits[0]["doc_title"]
        elif hits[0]["doc"] != primary_doc and all(h["id"] != hits[0]["id"] for h in related):
            related.append({"id": hits[0]["id"], "title": hits[0]["title"]})
    if primary_doc is None:
        fallback_hits = search("python 数据分析", top_k=1)
        if not fallback_hits:
            raise RuntimeError("知识库为空或索引不可用，请先运行：python knowledge/build_index.py")
        fallback = fallback_hits[0]
        primary_doc, topic = fallback["doc"], fallback["doc_title"]

    chunks = search(topic, top_k=top_k, doc=primary_doc)
    chunks.sort(key=lambda c: c["id"])
    return topic, chunks, related


def orchestrate(learner_input: str, *, top_k: int = 6, max_round: int = MAX_ROUND,
                llms: dict[str, LLMClient] | None = None,
                simulate_reject_first: int = 0, logger=print) -> dict:
    """返回 {profile, topic, chunks, content, review, rounds, status, decision_log, models}。"""
    llms = llms or build_llms()
    log: list[dict] = []
    models = {role: client.describe() for role, client in llms.items()}

    def record(round_no: int, agent: str, action: str, **extra) -> None:
        entry = {"round": round_no, "agent": agent, "action": action, "ts": int(time.time()), **extra}
        log.append(entry)
        logger(f"[round {round_no}] {agent:10s} {action:12s} "
               + " ".join(f"{k}={v}" for k, v in extra.items()))

    # 0) 越界/无依据守卫
    scope = agents.out_of_scope(llms["diagnosis"], learner_input)
    record(0, "guard", "scope_check", in_scope=scope["in_scope"])
    if not scope["in_scope"]:
        return {
            "profile": None, "topic": "", "chunks": [], "related_topics": [],
            "content": None, "review": None, "rounds": 0, "status": "out_of_scope",
            "message": scope["reason"], "decision_log": log, "models": models,
        }

    # 1) 学情诊断
    profile = agents.diagnose(llms["diagnosis"], learner_input)
    record(0, "diagnosis", "diagnose", weak_points=len(profile["weak_points"]),
           stage=profile["recommended_stage"])

    # 2) 检索
    topic, chunks, related = retrieve(profile, top_k=top_k)
    record(0, "retriever", "retrieve", topic=topic, chunks=len(chunks), related=len(related))

    # 3) 生成 → 审核 → 回流
    content = agents.generate(llms["generation"], profile, chunks)
    record(1, "generation", "generate", sources=len(content["sources"]))

    review = None
    rounds = 0
    for round_no in range(1, max_round + 1):
        rounds = round_no
        review = agents.review(llms["reviewer"], content, chunks)
        forced = round_no <= simulate_reject_first
        if forced and review["verdict"] == "pass":
            review = {**review, "verdict": "reject", "confidence": 0.2,
                      "summary": "（模拟）审核未通过，用于演示回流重生成",
                      "issues": review["issues"] + [{"claim": "模拟意见", "status": "hallucinated",
                                                     "source": None, "suggestion": "补充更多来源引用"}]}
        record(round_no, "reviewer", "review", verdict=review["verdict"],
               issues=len([i for i in review["issues"] if i["status"] == "hallucinated"]),
               confidence=review["confidence"])
        if review["verdict"] == "pass":
            break
        if round_no < max_round:
            content = agents.generate(llms["generation"], profile, chunks, feedback=review["issues"])
            record(round_no, "generation", "regenerate", feedback=len(review["issues"]))

    status = "passed" if review and review["verdict"] == "pass" else "max_round_reached"
    return {
        "profile": profile,
        "topic": topic,
        "chunks": [{"id": c["id"], "title": c["title"]} for c in chunks],
        "related_topics": related,
        "content": content,
        "review": review,
        "rounds": rounds,
        "status": status,
        "decision_log": log,
        "models": models,
    }


def print_result(result: dict) -> None:
    if result["status"] == "out_of_scope":
        print("=" * 60)
        print(f"越界拒绝：{result['message']}")
        print(f"决策日志：[guard scope_check in_scope=False]")
        print("=" * 60)
        return
    profile, content = result["profile"], result["content"]
    print("=" * 60)
    print(f"模型：{result['models']}")
    print(f"画像：{json.dumps(profile, ensure_ascii=False)}")
    print(f"主题：{result['topic']}｜切片：{[c['id'] for c in result['chunks']]}｜"
          f"相关：{[r['title'] for r in result['related_topics']]}")
    print(f"轮次：{result['rounds']}｜状态：{result['status']}｜"
          f"审核：{result['review']['verdict']} (confidence={result['review']['confidence']})")
    print(f"教程：{content['text_tutorial']['title']}")
    for sec in content["text_tutorial"]["sections"]:
        print(f"  - {sec['heading']}  [{sec.get('source') or '-'}]")
    print(f"练习：{len(content['quiz'])} 题")
    for q in content["quiz"]:
        print(f"  - [{q['type']}] {q['stem'][:40]}  答案={q['answer']}")
    print("决策日志：")
    for entry in result["decision_log"]:
        print(f"  round={entry['round']} {entry['agent']:10s} {entry['action']}")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(description="多智能体协同生成个性化培训内容")
    parser.add_argument("input", help="学习者输入，例如：我懂Python语法，想做数据分析师")
    parser.add_argument("--simulate-reject", type=int, default=0,
                        help="前 N 轮强制审核不通过，用于演示回流重生成")
    parser.add_argument("--top-k", type=int, default=6, help="检索切片数")
    parser.add_argument("--no-save", action="store_true", help="不写入数据库")
    args = parser.parse_args()

    result = orchestrate(args.input, top_k=args.top_k,
                         simulate_reject_first=args.simulate_reject)
    print_result(result)
    if not args.no_save and result["status"] != "out_of_scope":
        saved = db.save_run(result)
        print(f"已入库：run_id={saved['run_id']} learner_id={saved['learner_id']} "
              f"resources={saved['resource_ids']} logs={len(saved['decision_log_ids'])}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
