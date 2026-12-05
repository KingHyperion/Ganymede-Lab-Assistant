import json
import os
import uuid
import httpx
from datetime import datetime

try:
    from ollama import AsyncClient

    ollama_installed = True
except ImportError:
    ollama_installed = False

base_dir = os.path.dirname(os.path.abspath(__file__))
settings_file = os.path.join(base_dir, "settings.json")
chats_dir = os.path.join(base_dir, "chats")

default_settings = {
    "provider": "ollama",
    "ollama_model": "",
    "api_base_url": "",
    "api_key": "",
    "api_model": "",
    "use_workshop_context": True,
}


def load_settings():
    settings = dict(default_settings)
    if os.path.exists(settings_file):
        try:
            with open(settings_file, "r", encoding="utf-8") as f:
                settings.update(json.load(f))
        except (json.JSONDecodeError, OSError):
            pass
    return settings


def save_settings(settings):
    temp_path = settings_file + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
    os.replace(temp_path, settings_file)


def is_configured(settings):
    if settings["provider"] == "ollama":
        return bool(settings["ollama_model"])
    return bool(settings["api_base_url"] and settings["api_model"])


def describe_model(settings):
    if not is_configured(settings):
        return "AI: not set up"
    if settings["provider"] == "ollama":
        return f"Model: {settings['ollama_model']}"
    return f"Model: {settings['api_model']}"


async def list_ollama_models():
    if not ollama_installed:
        raise RuntimeError("The ollama Python package is not installed.")
    response = await AsyncClient().list()
    names = []
    for m in response["models"]:
        name = getattr(m, "model", None)
        if name is None and isinstance(m, dict):
            name = m.get("model") or m.get("name")
        if name:
            names.append(name)
    return names


async def stream_ollama(model, messages):
    if not ollama_installed:
        raise RuntimeError("The ollama Python package is not installed.")
    client = AsyncClient()
    async for part in await client.chat(model=model, messages=messages, stream=True):
        piece = part["message"]["content"]
        if piece:
            yield piece


async def stream_openai_compatible(base_url, api_key, model, messages):
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    body = {"model": model, "messages": messages, "stream": True}
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream("POST", url, json=body, headers=headers) as response:
            if response.status_code != 200:
                text = (await response.aread()).decode(errors="replace")
                raise RuntimeError(f"{response.status_code}: {text[:200]}")
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                chunk = json.loads(data)
                choices = chunk.get("choices") or []
                if choices:
                    piece = choices[0].get("delta", {}).get("content")
                    if piece:
                        yield piece


async def stream_chat(settings, messages):
    if settings["provider"] == "ollama":
        async for piece in stream_ollama(settings["ollama_model"], messages):
            yield piece
    else:
        async for piece in stream_openai_compatible(
            settings["api_base_url"],
            settings["api_key"],
            settings["api_model"],
            messages,
        ):
            yield piece


def chat_path(chat_id):
    return os.path.join(chats_dir, f"{chat_id}.json")


def is_valid_chat_id(chat_id):
    return bool(chat_id) and chat_id.isalnum()


def list_chats():
    chats = []
    if not os.path.isdir(chats_dir):
        return chats
    for name in os.listdir(chats_dir):
        if not name.endswith(".json"):
            continue
        chat_id = name[:-5]
        if not is_valid_chat_id(chat_id):
            continue
        try:
            with open(os.path.join(chats_dir, name), "r", encoding="utf-8") as f:
                data = json.load(f)
            chats.append(
                {
                    "id": chat_id,
                    "title": data.get("title", "Untitled"),
                    "updated": data.get("updated", ""),
                }
            )
        except (json.JSONDecodeError, OSError):
            continue
    chats.sort(key=lambda c: c["updated"], reverse=True)
    return chats


def load_chat(chat_id):
    if not is_valid_chat_id(chat_id) or not os.path.exists(chat_path(chat_id)):
        return None
    try:
        with open(chat_path(chat_id), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    data["id"] = chat_id
    data.setdefault("title", "Untitled")
    data.setdefault("messages", [])
    return data


def save_chat(chat_id, title, messages):
    os.makedirs(chats_dir, exist_ok=True)
    now = datetime.now().isoformat(timespec="seconds")
    created = now
    if chat_id is None:
        chat_id = uuid.uuid4.hex[:8]
    else:
        existing = load_chat(chat_id)
        if existing:
            created = existing.get("created", now)
    data = {
        "id": chat_id,
        "title": title,
        "created": created,
        "updated": now,
        "messages": list(messages),
    }
    path = chat_path(chat_id)
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(temp_path, path)
    return chat_id


def delete_chat(chat_id):
    if is_valid_chat_id(chat_id) and os.path.exists(chat_path(chat_id)):
        os.remove(chat_path(chat_id))
