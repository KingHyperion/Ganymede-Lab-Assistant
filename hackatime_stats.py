import asyncio
import time
from datetime import date, datetime, timedelta
from urllib.parse import quote

from hackatime import api_get, cache_seconds, get_user, make_client

ranges = {"Today": 1, "7 days": 7, "30 days": 30, "All time": None}
history_days = 30

cache = {}


def day_start(day):
    return datetime(day.year, day.month, day.day).astimezone()


def split_by_day(spans, days):
    today = date.today()
    totals = {today - timedelta(days=n): 0 for n in range(days - 1, -1, -1)}
    for span in spans:
        start = float(span["start_time"])
        end = start + float(span["duration"])
        while start < end:
            day = datetime.fromtimestamp(start).date()
            midnight = day_start(day + timedelta(days=1)).timestamp()
            piece_end = min(end, midnight)
            if day in totals:
                totals[day] += piece_end - start
            start = piece_end
    return {day: int(seconds) for day, seconds in totals.items()}


async def fetch_dashboard(api_key, range_name):
    now = datetime.now().astimezone()
    stats_params = {"features": "projects,languages", "end_date": now.isoformat()}
    days = ranges[range_name]
    if days:
        first = date.today() - timedelta(days=days - 1)
        stats_params["start_date"] = day_start(first).isoformat()
    first_history = date.today() - timedelta(days=history_days - 1)
    span_params = {
        "start_date": day_start(first_history).isoformat(),
        "end_date": now.isoformat(),
    }
    async with make_client(api_key) as client:
        who = quote(await get_user(client, api_key), safe="")
        stats, spans = await asyncio.gather(
            api_get(client, f"/api/v1/users/{who}/stats", stats_params),
            api_get(client, f"/api/v1/users/{who}/heartbeats/spans", span_params),
        )
    data = stats.get("data") or {}
    return {
        "total": int(data.get("total_seconds") or 0),
        "streak": int(data.get("streak") or 0),
        "projects": data.get("projects") or [],
        "languages": data.get("languages") or [],
        "daily": split_by_day(spans.get("spans") or [], history_days),
    }


async def get_dashboard(api_key, range_name, force=False):
    key = (api_key, range_name, date.today())
    saved = cache.get(key)
    if saved and not force and time.time() - saved[0] < cache_seconds:
        return saved[1]
    data = await fetch_dashboard(api_key, range_name)
    cache[key] = (time.time(), data)
    return data


streak_seconds = 15 * 60
streak_history_days = 365


def count_streak(daily):
    values = list(daily.values())
    if values and values[-1] < streak_seconds:
        values = values[:-1]
    count = 0
    for seconds in reversed(values):
        if seconds < streak_seconds:
            break
        count += 1
    return count


async def fetch_project(api_key, name, range_name):
    now = datetime.now().astimezone()
    days = ranges[range_name]
    stats_params = {
        "features": "projects,languages",
        "filter_by_project": name,
        "end_date": now.isoformat(),
    }
    if days:
        first = date.today() - timedelta(days=days - 1)
        stats_params["start_date"] = day_start(first).isoformat()
    first_history = date.today() - timedelta(days=streak_history_days - 1)
    span_params = {
        "project": name,
        "start_date": day_start(first_history).isoformat(),
        "end_date": now.isoformat(),
    }
    async with make_client(api_key) as client:
        who = quote(await get_user(client, api_key), safe="")
        path = f"/api/v1/users/{who}/stats"
        requests = [
            api_get(client, path, stats_params),
            api_get(client, f"/api/v1/users/{who}/heartbeats/spans", span_params),
        ]
        if days:
            previous_first = date.today() - timedelta(days=2 * days - 1)
            previous_params = {
                "filter_by_project": name,
                "total_seconds": "true",
                "start_date": day_start(previous_first).isoformat(),
                "end_date": (now - timedelta(days=days)).isoformat(),
            }
            requests.append(api_get(client, path, previous_params))
        results = await asyncio.gather(*requests)
    data = results[0].get("data") or {}
    history = split_by_day(results[1].get("spans") or [], streak_history_days)
    previous = None
    if days:
        previous = int(results[2].get("total_seconds") or 0)
    return {
        "total": int(data.get("total_seconds") or 0),
        "streak": count_streak(history),
        "languages": data.get("languages") or [],
        "daily": dict(list(history.items())[-history_days:]),
        "previous": previous,
    }


def peek_project(api_key, name, range_name):
    saved = cache.get((api_key, name, range_name, date.today()))
    if saved and time.time() - saved[0] < cache_seconds:
        return saved[1]
    return None


async def get_project(api_key, name, range_name, force=False):
    saved = peek_project(api_key, name, range_name)
    if saved and not force:
        return saved
    data = await fetch_project(api_key, name, range_name)
    cache[(api_key, name, range_name, date.today())] = (time.time(), data)
    return data
