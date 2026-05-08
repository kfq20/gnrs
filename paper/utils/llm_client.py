from __future__ import annotations

import ast
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from paper.common import DEFAULT_CONFIG_PATH, extract_json, load_config
from paper.utils.cost_tracker import CostRecord, CostTracker, estimate_cost_usd


DEFAULT_PROXY_PATH = Path("/Users/fancy/tong/test_openai.py")


@dataclass(frozen=True)
class ProxySettings:
    api_key: str
    base_url: str
    default_model: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: int


def _literal_from_ast(node: ast.AST) -> Any:
    try:
        return ast.literal_eval(node)
    except Exception:
        return None


def load_proxy_settings(proxy_path: str | Path = DEFAULT_PROXY_PATH) -> ProxySettings:
    env_key = os.environ.get("OPENAI_API_KEY")
    env_base = os.environ.get("OPENAI_BASE_URL")
    env_model = os.environ.get("OPENAI_MODEL")
    if env_key and env_base:
        return ProxySettings(api_key=env_key, base_url=env_base, default_model=env_model or "gpt-4o-mini")

    path = Path(proxy_path)
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    api_key = ""
    base_url = ""
    default_model = "gpt-4o-mini"

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "model_list":
                    value = _literal_from_ast(node.value)
                    if isinstance(value, list) and value:
                        default_model = str(value[0])
        if isinstance(node, ast.Call):
            func_name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if func_name == "OpenAI":
                for keyword in node.keywords:
                    if keyword.arg == "api_key":
                        value = _literal_from_ast(keyword.value)
                        if value:
                            api_key = str(value)
                    elif keyword.arg == "base_url":
                        value = _literal_from_ast(keyword.value)
                        if value:
                            base_url = str(value)

    if not api_key or not base_url:
        raise RuntimeError(f"Could not read api_key/base_url from proxy script: {path}")
    return ProxySettings(api_key=api_key, base_url=base_url, default_model=default_model)


class LLMClient:
    def __init__(
        self,
        *,
        proxy_path: str | Path = DEFAULT_PROXY_PATH,
        default_model: str = "gpt-4o-mini",
        tracker: CostTracker | None = None,
        dry_run: bool = False,
        timeout_s: float = 45.0,
        max_retries: int = 1,
    ) -> None:
        self.proxy_path = Path(proxy_path)
        self.default_model = default_model
        self.tracker = tracker
        self.dry_run = dry_run
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self._client: Any | None = None

    @classmethod
    def from_config(
        cls,
        config_path: str | Path = DEFAULT_CONFIG_PATH,
        *,
        tracker: CostTracker | None = None,
        dry_run: bool = False,
    ) -> "LLMClient":
        cfg = load_config(config_path)
        llm_cfg = cfg.get("llm", {})
        return cls(
            proxy_path=llm_cfg.get("proxy_path", str(DEFAULT_PROXY_PATH)),
            default_model=llm_cfg.get("cheap_model", "gpt-4o-mini"),
            tracker=tracker,
            dry_run=dry_run,
            timeout_s=float(llm_cfg.get("timeout_s", 45)),
            max_retries=int(llm_cfg.get("max_retries", 1)),
        )

    def _openai_client(self) -> Any:
        if self._client is None:
            from openai import OpenAI

            settings = load_proxy_settings(self.proxy_path)
            self._client = OpenAI(
                api_key=settings.api_key,
                base_url=settings.base_url,
                timeout=self.timeout_s,
                max_retries=self.max_retries,
            )
            if self.default_model == "gpt-4o-mini":
                self.default_model = settings.default_model
        return self._client

    def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        seed: int | None = None,
        json_mode: bool = False,
        role: str = "generator",
        experiment: str = "dev",
        method: str = "",
        goal_id: str = "",
        prompt_version: str = "",
    ) -> LLMResponse:
        model_name = model or self.default_model
        started = time.time()
        if self.dry_run or os.environ.get("PAPER_LLM_DRY_RUN") == "1":
            content = self._dry_content(messages, json_mode=json_mode, role=role)
            latency_ms = int((time.time() - started) * 1000)
            input_tokens = sum(len(item.get("content", "").split()) for item in messages)
            output_tokens = len(content.split())
            response = LLMResponse(
                content=content,
                model=model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost_usd=0.0,
                latency_ms=latency_ms,
            )
            self._log(response, experiment, method, goal_id, seed, prompt_version, role, "dry_run")
            return response

        kwargs: dict[str, Any] = {
            "model": model_name,
            "messages": list(messages),
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        if seed is not None:
            kwargs["extra_body"] = {"seed": seed}

        last_error: Exception | None = None
        for attempt in range(3):
            attempt_started = time.time()
            try:
                completion = self._openai_client().chat.completions.create(**kwargs)
                content = completion.choices[0].message.content or ""
                usage = getattr(completion, "usage", None)
                input_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
                output_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
                latency_ms = int((time.time() - started) * 1000)
                cost = estimate_cost_usd(model_name, input_tokens, output_tokens)
                response = LLMResponse(
                    content=content,
                    model=model_name,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost_usd=cost,
                    latency_ms=latency_ms,
                )
                self._log(response, experiment, method, goal_id, seed, prompt_version, role, "ok")
                return response
            except Exception as exc:
                last_error = exc
                input_tokens = sum(len(item.get("content", "").split()) for item in messages)
                latency_ms = int((time.time() - attempt_started) * 1000)
                response = LLMResponse(
                    content="",
                    model=model_name,
                    input_tokens=input_tokens,
                    output_tokens=0,
                    cost_usd=0.0,
                    latency_ms=latency_ms,
                )
                self._log(response, experiment, method, goal_id, seed, prompt_version, role, "error", str(exc))
                if attempt < 2:
                    time.sleep([1, 4, 16][attempt])
        raise RuntimeError(f"LLM request failed after retries: {last_error}")

    def complete_json(self, messages: Sequence[Mapping[str, str]], retries: int = 3, **kwargs: Any) -> tuple[Any, LLMResponse]:
        last_error: Exception | None = None
        for attempt in range(retries):
            try:
                response = self.complete(messages, json_mode=True, **kwargs)
                return extract_json(response.content), response
            except Exception as exc:
                last_error = exc
                if attempt + 1 < retries:
                    time.sleep([1, 4, 16][min(attempt, 2)])
        raise RuntimeError(f"LLM JSON parse failed after {retries} attempts: {last_error}")

    def _log(
        self,
        response: LLMResponse,
        experiment: str,
        method: str,
        goal_id: str,
        seed: int | None,
        prompt_version: str,
        role: str,
        status: str,
        error: str = "",
    ) -> None:
        if self.tracker is None:
            return
        self.tracker.log(
            CostRecord(
                experiment=experiment,
                method=method,
                goal_id=goal_id,
                seed=seed,
                model=response.model,
                prompt_version=prompt_version,
                role=role,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                cost_usd=response.cost_usd,
                latency_ms=response.latency_ms,
                status=status,
                error=error,
            )
        )

    def _dry_content(self, messages: Sequence[Mapping[str, str]], *, json_mode: bool, role: str) -> str:
        if json_mode and role in {"rubric_eval", "judge_opus", "judge_gpt4o"}:
            return (
                '{"specificity": 4, "executability": 4, "fluency": 4, '
                '"professional_readability": 4, "faithfulness": 4, '
                '"rationale": "Dry-run score."}'
            )
        if json_mode and role == "llm_augmented":
            return (
                '{"TRIGGER":[{"label":"dry grounded trigger","payloads":["rule is checked around action CheckIn"],"score_hint":0.8}],'
                '"NORM_BODY":[{"label":"dry norm","payloads":["CheckIn"],"score_hint":0.8}],'
                '"EVIDENCE_POLICY":[{"label":"dry evidence","payloads":["checkin_log"],"score_hint":0.8}],'
                '"EXCEPTION":[{"label":"dry exception","payloads":["state_log exception"],"score_hint":0.7}],'
                '"ENFORCEMENT":[{"label":"dry enforcement","payloads":["restore object or room state"],"score_hint":0.7}],'
                '"APPEAL":[{"label":"dry appeal","payloads":["review movement_log"],"score_hint":0.7}]}'
            )
        if json_mode:
            return (
                '{"scope":{"roles":["member"],"scenes":["public_square"],"objects":[]},'
                '"trigger":{"kind":"event","description":"rule is checked around action MoveTo","parameters":{}},'
                '"norm_body":{"kind":"obligation","required_actions":["MoveTo"],"forbidden_actions":[]},'
                '"evidence_policy":{"atoms":["movement_log"],"policy":"single"},'
                '"procedure":{"exceptions":["state_log exception"],"enforcement":["restore object or room state"],'
                '"appeals":["review movement_log"],"parameters":{}}}'
            )
        user = "\n".join(item.get("content", "") for item in messages if item.get("role") == "user")
        title = user.splitlines()[0] if user.splitlines() else "Dry-run clause"
        return f"{title}. Members must follow the grounded rule, keep evidence, allow exceptions, enforcement, and appeal."
