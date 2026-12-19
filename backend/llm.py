"""Ollama-first generation, bounded retries and a local-only embedding channel."""

import asyncio
import logging
import os
import time
from contextvars import ContextVar

import httpx
import json_repair
import jsonschema

from . import config as cfg
from . import db

_lock = asyncio.Lock()
_loaded = {}
_backoff = {}
_cloud_ok = None
_trace = ContextVar("llm_fallback", default="")
def _remote_timeout() -> float:
    try:
        return max(1.0, min(15.0, float(os.getenv("REMOTE_LLM_TIMEOUT", "3.0"))))
    except ValueError:
        return 3.0


REMOTE_TIMEOUT = _remote_timeout()
_failed = set()
logging.getLogger("httpx").setLevel(logging.WARNING)


def settings() -> dict:
    selected = db.setting("llm", dict(provider="ollama", model=cfg.LLM_MODEL))
    overrides = db.setting("agent_models", {})
    if cfg.OFFLINE:
        if (
            cfg.OFFLINE_REMOTE
            or selected["provider"] != "ollama"
            or not cfg.valid_model(selected["model"])
        ):
            selected = dict(provider="ollama", model=cfg.LLM_MODEL)
        overrides = {
            k: v
            for k, v in overrides.items()
            if not cfg.OFFLINE_REMOTE and v["provider"] == "ollama" and cfg.valid_model(v["model"])
        }
    provider = selected["provider"]
    return dict(
        provider=provider,
        model=selected["model"],
        key_set=bool(cfg.key(provider)),
        cloud_active=provider != "ollama" or any(v["provider"] != "ollama" for v in overrides.values()),
        agent_models=overrides,
    )


def validate(provider, model):
    if provider not in cfg.PROVIDERS or not model or not cfg.valid_model(model):
        raise ValueError("Invalid provider or model")
    if provider == "ollama":
        if "cloud" in model.lower():
            raise ValueError("Remote model")
    elif cfg.OFFLINE:
        raise ValueError("Offline mode")
    elif provider == "compatible" and not os.getenv("OPENAI_COMPATIBLE_URL"):
        raise ValueError("Configure OPENAI_COMPATIBLE_URL")
    return dict(provider=provider, model=model)


def configure(provider=None, model=None, api_key=None, agent_models=None):
    global _cloud_ok
    if provider is None and model is None and agent_models is None:
        raise ValueError("Missing settings")
    changes = {}
    secrets = {}
    if provider is not None or model is not None:
        changes["llm"] = validate(provider, model)
        if api_key and provider != "ollama":
            secrets[provider] = api_key
    if agent_models is not None:
        if not set(agent_models) <= set(cfg.ICONS):
            raise ValueError("Invalid agent")
        changes["agent_models"] = {}
        for name, choice in agent_models.items():
            p = choice["provider"]
            changes["agent_models"][name] = validate(p, choice["model"])
            if choice.get("api_key") and p != "ollama":
                secrets[p] = choice["api_key"]
    if any(not key.strip() or not key.isprintable() for key in secrets.values()):
        raise ValueError("Invalid credential")
    for p, key in secrets.items():
        cfg.save_key(p, key.strip())
    db.save_settings(changes)
    _backoff.clear()
    _cloud_ok = None
    return settings()


def resolve(agent=None):
    state = settings()
    selected = state["agent_models"].get(agent, state)
    return selected["provider"], selected["model"]


def local_default():
    state = settings()
    return state["model"] if state["provider"] == "ollama" else cfg.LLM_MODEL


def cooling(provider, model):
    return _backoff.get((provider, model), 0) > time.monotonic()


def reset_trace():
    _trace.set("")


def fallback_note():
    return _trace.get()


def runtime():
    provider, model = resolve()
    if cfg.NO_LLM:
        return dict(model=model, host="database", fallback=True)
    if provider != "ollama" and cfg.key(provider) and not cooling(provider, model):
        return dict(model=model, host=provider, fallback=False)
    default = local_default()
    if (cfg.OLLAMA, default) in _failed:
        if cfg.has_remote() and (cfg.OLLAMA_FALLBACK_URL, cfg.LLM_FALLBACK_MODEL) not in _failed:
            return dict(model=cfg.LLM_FALLBACK_MODEL, host=cfg.OLLAMA_FALLBACK_URL, fallback=True)
        return dict(model=default, host="database", fallback=True)
    return dict(model=default, host=cfg.OLLAMA, fallback=provider != "ollama")


def unavailable(agent):
    if cfg.NO_LLM:
        return True
    provider, model = resolve(agent)
    if provider != "ollama":
        if cfg.key(provider) and not cooling(provider, model):
            return False
        model = local_default()
    return (cfg.OLLAMA, model) in _failed and (
        not cfg.has_remote() or (cfg.OLLAMA_FALLBACK_URL, cfg.LLM_FALLBACK_MODEL) in _failed
    )


def obj(**fields):
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


def message(prompt: str, data: str) -> list:
    return [{"role": "system", "content": prompt}, {"role": "user", "content": data}]


async def _post(url, payload, headers=None, timeout=12):
    async with httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=2), trust_env=False) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
        return r.json()


async def local_models(host=None) -> list[str]:
    if cfg.NO_LLM:
        return []
    try:
        async with httpx.AsyncClient(timeout=1.5, trust_env=False) as client:
            result = await client.get((host or cfg.OLLAMA) + "/api/tags")
            result.raise_for_status()
            return [m["name"] for m in result.json()["models"]]
    except Exception:
        return []


async def health():
    active = runtime()
    if active["host"] == "database":
        return "down"
    if active["host"] in cfg.PROVIDERS:
        return "ok" if _cloud_ok else "down"
    if active["fallback"]:
        return "fallback"
    names = await local_models(active["host"])
    return "ok" if active["model"] in names or active["model"] + ":latest" in names else "down"


async def _single(host, model, messages, schema, warm=False, limit=260):
    if not cfg.valid_model(model) or "cloud" in model.lower():
        raise ValueError("Invalid local model")
    async with _lock:
        previous = _loaded.get(host)
        if previous and previous != model:
            try:
                await _post(host + "/api/generate", {"model": previous, "keep_alive": 0}, timeout=2)
            except httpx.HTTPStatusError as e:
                if e.response.status_code != 404:
                    raise
            _loaded.pop(host, None)
        payload = dict(
            model=model,
            messages=messages,
            stream=False,
            keep_alive="30m",
            options=dict(temperature=0, num_ctx=4096, num_predict=1 if warm else limit),
        )
        if model.lower().startswith("qwen3"):
            payload["think"] = False
        if schema:
            payload["format"] = schema
        result = await _post(host + "/api/chat", payload, timeout=35 if warm else 12)
        _loaded[host] = model
        _failed.discard((host, model))
        return result.get("message", {}).get("content", "")


def targets(model):
    endpoints = [(cfg.OLLAMA, model)]
    if cfg.has_remote():
        endpoints.append((cfg.OLLAMA_FALLBACK_URL, cfg.LLM_FALLBACK_MODEL))
    return endpoints


async def _local(model, messages, schema, warm=False, limit=260):
    for index, (host, selected) in enumerate(targets(model)):
        if (host, selected) in _failed and not warm:
            continue
        if index:
            _trace.set("Lokal model · " + selected)
        timeout = (
            REMOTE_TIMEOUT
            if cfg.has_remote() and index == 0
            else (40 if warm else (12 if limit == 80 else 16))
        )
        try:
            return await asyncio.wait_for(
                _single(host, selected, messages, schema, warm, limit), timeout=timeout
            )
        except (TimeoutError, httpx.HTTPError, OSError, KeyError, ValueError) as exc:
            logging.warning("Ollama unavailable (%s): %s", selected, type(exc).__name__)
            _failed.add((host, selected))
    _trace.set("Lokal katalog va qoidalar")
    raise ConnectionError("Ollama unavailable")


async def _cloud(provider, model, messages, schema, limit=500):
    key = cfg.key(provider)
    if not key or cfg.OFFLINE:
        raise ValueError("Missing cloud credentials")
    messages = [dict(m) for m in messages]
    if schema:
        messages.append(dict(role="user", content="Output only JSON matching " + db.pack(schema)))
    if provider == "gemini":
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
            if m["role"] != "system"
        ]
        body = {
            "contents": contents,
            "systemInstruction": {"parts": [{"text": messages[0]["content"]}]},
            "generationConfig": {"temperature": 0, "maxOutputTokens": limit},
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        r = await _post(url, body, {"x-goog-api-key": key})
        return r["candidates"][0]["content"]["parts"][0]["text"]
    if provider == "claude":
        body = dict(
            model=model,
            max_tokens=limit,
            system="\n".join(m["content"] for m in messages if m["role"] == "system"),
            messages=[m for m in messages if m["role"] != "system"],
        )
        r = await _post(
            "https://api.anthropic.com/v1/messages",
            body,
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
        )
        return r["content"][0]["text"]
    endpoint = {
        "openai": "https://api.openai.com/v1",
        "deepseek": "https://api.deepseek.com",
        "compatible": os.getenv("OPENAI_COMPATIBLE_URL", ""),
    }[provider]
    r = await _post(
        endpoint.rstrip("/") + "/chat/completions",
        dict(model=model, messages=messages, temperature=0, max_tokens=limit),
        {"Authorization": "Bearer " + key},
    )
    return r["choices"][0]["message"]["content"]


async def _generate(messages: list, schema=None, agent=None):
    global _cloud_ok
    if cfg.NO_LLM:
        return None
    options = [resolve(agent)]
    if options[0][0] != "ollama":
        options.append(("ollama", local_default()))
    short = agent == "sales"
    for provider, model in options:
        if provider != "ollama" and cooling(provider, model):
            continue
        if provider != "ollama" and not cfg.key(provider):
            continue
        for attempt in range(2):
            try:
                if provider == "ollama":
                    if options[0][0] != "ollama":
                        _trace.set("Lokal model · " + model)
                    call = _local(model, messages, schema, limit=(80 if schema else 160) if short else 260)
                else:
                    call = _cloud(provider, model, messages, schema, limit=(80 if schema else 160) if short else 500)
                text = (
                    await call
                    if provider == "ollama"
                    else await asyncio.wait_for(call, timeout=5 if short else 16)
                )
                if not text:
                    raise ValueError("Empty output")
                result = text
                if schema:
                    result = json_repair.loads(text)
                    jsonschema.validate(result, schema)
                if provider != "ollama":
                    _cloud_ok = True
                _backoff.pop((provider, model), None)
                return result
            except Exception as exc:
                logging.warning(
                    "Generation failed (%s, attempt %s): %s", provider, attempt + 1, type(exc).__name__
                )
                if provider != "ollama":
                    _cloud_ok = False
                if isinstance(exc, (httpx.HTTPError, KeyError, OSError, TimeoutError)):
                    _backoff[(provider, model)] = time.monotonic() + (10 if provider == "ollama" else 20)
                    break
    return None


async def chat(messages: list, *, agent=None) -> str | None:
    return await _generate(messages, agent=agent)


async def chat_json(messages: list, schema: dict, *, agent=None) -> dict | None:
    return await _generate(messages, schema, agent)


async def probe():
    """Probe failed endpoints with a real one-token completion before switching back."""
    if cfg.NO_LLM:
        return
    models = {
        local_default(),
        *[v["model"] for v in settings()["agent_models"].values() if v["provider"] == "ollama"],
    }
    servers = {}
    for model in models:
        for host, m in targets(model):
            servers.setdefault(host, set()).add(m)
    for host, choices in servers.items():
        names = await local_models(host)
        for model in choices:
            key = (host, model)
            if model not in names and model + ":latest" not in names:
                _failed.add(key)
            elif key in _failed and not _lock.locked():
                try:
                    limit = REMOTE_TIMEOUT if cfg.has_remote() and host == cfg.OLLAMA else 10
                    await asyncio.wait_for(
                        _single(host, model, [{"role": "user", "content": "OK"}], None, True), limit
                    )
                    _failed.discard(key)
                    logging.info("Ollama recovered: %s", model)
                except Exception as exc:
                    _failed.add(key)
                    logging.warning("Ollama recovery failed: %s", type(exc).__name__)


async def watchdog():
    if cfg.NO_LLM:
        return
    while True:
        try:
            await probe()
        except Exception as exc:
            logging.warning("Ollama watchdog: %s", type(exc).__name__)
        await asyncio.sleep(4)


async def prewarm():
    if cfg.NO_LLM:
        return
    model = local_default()
    for host, selected in targets(model):
        try:
            limit = REMOTE_TIMEOUT if cfg.has_remote() and host == cfg.OLLAMA else 40
            await asyncio.wait_for(_single(host, selected, [], None, True), limit)
        except Exception as e:
            _failed.add((host, selected))
            logging.warning("Warmup skipped (%s): %s", selected, type(e).__name__)
    await embed(["search_query: Klyra"])


async def embed(texts: list[str]) -> list:
    if not cfg.NO_LLM and texts:
        for host, _ in targets(local_default()):
            if cooling("embedding", host):
                continue
            try:
                timeout = REMOTE_TIMEOUT if cfg.has_remote() and host == cfg.OLLAMA else 22
                async with _lock:
                    result = await asyncio.wait_for(
                        _post(
                            host + "/api/embed",
                            dict(model=cfg.EMBED, input=texts, keep_alive="30m"),
                            timeout=timeout,
                        ),
                        timeout,
                    )
                if len(result["embeddings"]) == len(texts):
                    return result["embeddings"]
            except Exception as e:
                _backoff[("embedding", host)] = time.monotonic() + 10
                logging.warning("Embedding provider unavailable: %s", type(e).__name__)
    return [None] * len(texts)
