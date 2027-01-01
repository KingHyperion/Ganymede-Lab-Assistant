import asyncio
import time
from datetime import datetime, timezone
from urllib.parse import quote

import httpx

from store import read_settings_file, write_settings_file

base_url = "https://hackatime.hackclub.com"
cache_seconds = 300

user_cache = {"key": None, "who": None}
stats_cache = {"key": None, "names": None, "fetched_at": 0, "data": {}}


class HackatimeError(Exception):
    pass


def load_key():
    return str(read_settings_file().get("hackatime_api_key", ""))


def clear_cache():
    user_cache["key"] = None
    user_cache["who"] = None
    stats_cache["key"] = None
    stats_cache["names"] = None
    stats_cache["fetched_at"] = 0
    stats_cache["data"] = {}


def save_key(api_key):
    data = read_settings_file()
    data["hackatime_api_key"] = api_key
    write_settings_file(data)
    clear_cache()


def make_client(api_key):
    return httpx.AsyncClient(
        base_url=base_url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=10,
    )


async def api_get(client, path, params=None):
    try:
        response = await client.get(path, params=params)
    except httpx.HTTPError:
        raise HackatimeError("Can't reach Hackatime.")
    if response.status_code == 401:
        raise HackatimeError("Hackatime rejected the API key.")
    if response.status_code != 200:
        raise HackatimeError(f"Hackatime returned an error ({response.status_code}).")
    try:
        return response.json()
    except ValueError:
        raise HackatimeError("Hackatime sent a reply this app can't read.")


async def get_user(client, api_key):
    if user_cache["key"] == api_key and user_cache["who"]:
        return user_cache["who"]
    data = await api_get(client, "/api/hackatime/v1/users/current")
    user = data.get("data") or {}
    who = user.get("username") or user.get("id")
    if not who:
        raise HackatimeError("Couldn't work out your Hackatime username.")
    user_cache["key"] = api_key
    user_cache["who"] = str(who)
    return user_cache["who"]


async def test_connection(api_key):
    async with make_client(api_key) as client:
        return await get_user(client, api_key)


async def fetch_project_names(api_key):
    async with make_client(api_key) as client:
        who = quote(await get_user(client, api_key), safe="")
        data = await api_get(client, f"/api/v1/users/{who}/projects")
        return sorted(data.get("projects", []))


async def fetch_project_stats(api_key, names):
    if not names:
        return {}
    now = datetime.now().astimezone()
    midnight = datetime(now.year, now.month, now.day).astimezone()
    async with make_client(api_key) as client:
        who = quote(await get_user(client, api_key), safe="")
        details = await api_get(
            client,
            f"/api/v1/users/{who}/projects/details",
            {"projects": ",".join(names)},
        )
        by_name = {}
        for item in details.get("projects", []):
            by_name[item.get("name")] = item

        async def get_today(name):
            data = await api_get(
                client,
                f"/api/v1/users/{who}/heartbeats/spans",
                {
                    "project": name,
                    "start_date": midnight.isoformat(),
                    "end_date": now.isoformat(),
                },
            )
            spans = data.get("spans") or []
            return name, int(sum(float(span["duration"]) for span in spans))

        today_results = await asyncio.gather(*(get_today(name) for name in names))

    today_by_name = dict(today_results)
    stats = {}
    for name in names:
        item = by_name.get(name)
        stats[name] = {
            "found": item is not None,
            "total_seconds": int(item.get("total_seconds", 0)) if item else 0,
            "last_active": (
                item.get("most_recent_heartbeat") or item.get("last_heartbeat")
                if item
                else None
            ),
            "today_seconds": today_by_name.get(name, 0),
        }
    return stats


def peek_cached_stats(api_key, project_names):
    names = sorted(set(project_names))
    if stats_cache["key"] == api_key and stats_cache["names"] == names:
        return stats_cache["data"]
    return None


async def get_project_stats(api_key, project_names, force=False):
    names = sorted(set(project_names))
    is_fresh = (
        stats_cache["key"] == api_key
        and stats_cache["names"] == names
        and time.time() - stats_cache["fetched_at"] < cache_seconds
    )
    if is_fresh and not force:
        return stats_cache["data"]
    data = await fetch_project_stats(api_key, names)
    stats_cache["key"] = api_key
    stats_cache["names"] = names
    stats_cache["fetched_at"] = time.time()
    stats_cache["data"] = data
    return data


def format_duration(seconds):
    seconds = int(seconds or 0)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes}m {seconds}s"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


def format_ago(iso_text):
    if not iso_text:
        return "never"
    try:
        when = datetime.fromisoformat(str(iso_text).replace("Z", "+00:00"))
    except ValueError:
        return "unknown"
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    seconds = int((datetime.now(timezone.utc) - when).total_seconds())
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{seconds // 86400}d ago"


def describe_project_stats(name, stats):
    entry = stats.get(name)
    if entry is None or not entry["found"]:
        return f"Hackatime: no activity found for '{name}' yet"
    return [
        [
            ("Hackatime: ", False),
            (format_duration(entry["total_seconds"]), True),
            (" total", False),
        ],
        [
            ("Today: ", False),
            (format_duration(entry["today_seconds"]), True),
            (" | Last active: ", False),
            (format_ago(entry["last_active"]), False),
        ],
    ]
