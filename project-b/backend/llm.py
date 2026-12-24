"""LLMClient：统一的大模型调用封装（OpenAI 兼容接口 / Mock 兜底）。

配置来源：环境变量或项目根目录 .env（参考 .env.example）。
    LLM_BASE_URL / LLM_API_KEY   任一为空 => Mock 模式，由调用方提供 mock_fallback
    LLM_MODEL_DIAGNOSIS          学情诊断模型（默认 deepseek-v4.1-flash）
    LLM_MODEL_GENERATION         知识生成模型（默认 deepseek-v4.1-flash）
    LLM_MODEL_REVIEWER           内容审核模型（默认 glm-5.4，与生成端不同模型）
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent

ROLE_MODELS = {
    "diagnosis": ("LLM_MODEL_DIAGNOSIS", "deepseek-v4.1-flash"),
    "generation": ("LLM_MODEL_GENERATION", "deepseek-v4.1-flash"),
    "reviewer": ("LLM_MODEL_REVIEWER", "glm-5.4"),
}

MockFallback = Callable[[list[dict]], dict]


class LLMError(RuntimeError):
    """模型调用或解析失败。"""


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """加载最简格式的 .env（KEY=VALUE），不依赖第三方库。"""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def extract_json(text: str) -> dict:
    """从模型输出中提取 JSON 对象，兼容 ```json 围栏与前后多余文字。"""
    cleaned = text.strip()
    cleaned = cleaned.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise LLMError(f"模型未返回合法 JSON：{text[:200]!r}")
    try:
        return json.loads(cleaned[start:end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError(f"模型返回的 JSON 无法解析：{exc}") from exc


class LLMClient:
    """单个角色的模型客户端；三个智能体各自实例化，可配置不同模型。"""

    def __init__(self, role: str, *, model: str | None = None,
                 base_url: str | None = None, api_key: str | None = None,
                 timeout: int = 60):
        if role not in ROLE_MODELS:
            raise ValueError(f"未知角色：{role}，可选 {list(ROLE_MODELS)}")
        env_key, default_model = ROLE_MODELS[role]
        self.role = role
        self.model = model or os.getenv(env_key, default_model)
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.timeout = timeout
        self.mock = not (self.base_url and self.api_key)
        self.calls = 0

    def describe(self) -> str:
        return f"mock({self.model})" if self.mock else self.model

    def chat(self, messages: list[dict], *, json_mode: bool = True,
             temperature: float = 0.3, mock_fallback: MockFallback | None = None) -> dict | str:
        """返回 dict（json_mode=True）或 str。Mock 模式下必须提供 mock_fallback。"""
        self.calls += 1
        if self.mock:
            if mock_fallback is None:
                raise LLMError("Mock 模式需要提供 mock_fallback")
            return mock_fallback(messages)

        payload = {"model": self.model, "messages": messages, "temperature": temperature}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        def post(body: dict) -> dict:
            request = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json",
                         "Authorization": f"Bearer {self.api_key}"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                raise LLMError(f"模型接口返回 {exc.code}：{exc.read()[:300]!r}") from exc
            except urllib.error.URLError as exc:
                raise LLMError(f"模型接口无法连接：{exc.reason}") from exc

        try:
            data = post(payload)
        except LLMError as exc:
            # 部分兼容端点不支持 response_format，去掉后重试一次
            if json_mode and "response_format" in str(exc):
                payload.pop("response_format", None)
                data = post(payload)
            else:
                raise

        content = data["choices"][0]["message"]["content"]
        return extract_json(content) if json_mode else content
