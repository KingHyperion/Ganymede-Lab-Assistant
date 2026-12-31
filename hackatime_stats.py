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
