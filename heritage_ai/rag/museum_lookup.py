"""Bounded, cached lookups of related records in The Met's public collection API."""
import asyncio
import logging
import re
from time import monotonic

import httpx

BASE = "https://collectionapi.metmuseum.org/public/collection"
TTL = 3600
cache: dict[str, tuple[float, list[dict]]] = {}
inflight: dict[str, asyncio.Task] = {}
logger = logging.getLogger(__name__)


def _terms(name: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", name.casefold())
    return [word for word in words if word not in {"statue", "colossal", "of", "the", "king",
                                                   "head", "bust", "seated", "standing"}]


def _match(name: str, title: str, department: str) -> str | None:
    if department != "Egyptian Art":
        return None
    terms = _terms(name)
    title_terms = _terms(title)
    if not terms or not all(term in title_terms for term in terms):
        return None
    if set(re.findall(r"\b(?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\b", name.casefold())) != set(
            re.findall(r"\b(?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\b", title.casefold())):
        return None
    return "possible_same_object" if set(_terms(name)) == set(_terms(title)) else "related_record"


async def _fetch(name: str) -> list[dict]:
    try:
        async with asyncio.timeout(3), httpx.AsyncClient(timeout=2) as client:
            search = await client.get(f"{BASE}/v1.1/search", params={
                "q": name, "title": "true", "limit": 8})
            search.raise_for_status()
            ids = [item for item in (search.json().get("objectIDs") or [])[:8]
                   if isinstance(item, int)]

            async def get_record(object_id: int) -> dict | None:
                try:
                    response = await client.get(f"{BASE}/v1/objects/{object_id}")
                    response.raise_for_status()
                    item = response.json()
                    title = item.get("title", "")
                    relation = _match(name, title, item.get("department", ""))
                    url = item.get("objectURL", "")
                    if not relation or not url.startswith(
                            "https://www.metmuseum.org/art/collection/"):
                        return None
                    return {"title": title, "date": item.get("objectDate", ""),
                            "material": item.get("medium", ""),
                            "culture": item.get("culture", ""),
                            "relation": relation, "url": url,
                            "publisher": "The Metropolitan Museum of Art"}
                except (httpx.HTTPError, ValueError, TypeError, KeyError):
                    return None

            records = await asyncio.gather(*(get_record(item) for item in ids))
            return [record for record in records if record is not None][:3]
    except (TimeoutError, httpx.HTTPError, ValueError, TypeError, KeyError) as error:
        logger.warning("Met collection lookup failed: %s", type(error).__name__)
        return []


async def related_records(name: str) -> list[dict]:
    key = name.casefold().strip()
    now = monotonic()
    if key in cache and cache[key][0] > now:
        return cache[key][1]
    task = inflight.get(key)
    if task is None:
        task = asyncio.create_task(_fetch(name))
        inflight[key] = task
        task.add_done_callback(lambda completed: _remember(key, completed))
    result = await asyncio.shield(task)
    if inflight.get(key) is task:
        _remember(key, task)
    return result


def _remember(key: str, task: asyncio.Task) -> None:
    if inflight.get(key) is not task:
        return
    inflight.pop(key, None)
    if task.cancelled():
        return
    try:
        result = task.result()
    except Exception:
        logger.warning("Met collection lookup failed after the guide continued")
        return
    cache[key] = (monotonic() + (TTL if result else 120), result)
    if len(cache) > 128:
        cache.pop(next(iter(cache)))
