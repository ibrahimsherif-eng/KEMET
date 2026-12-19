"""Bounded, short-lived generated speech cache. No microphone recordings are cached."""
from collections import OrderedDict
from time import monotonic

cache: OrderedDict[str, tuple[float, bytes]] = OrderedDict()
MAX_BYTES = 32 * 1024 * 1024
TTL = 900


def get(key: str) -> bytes | None:
    for old in list(cache):
        if cache[old][0] <= monotonic():
            del cache[old]
    if key not in cache:
        return None
    cache.move_to_end(key)
    return cache[key][1]


def put(key: str, audio: bytes) -> bytes:
    cache[key] = (monotonic() + TTL, audio)
    cache.move_to_end(key)
    while len(cache) > 24 or sum(len(v[1]) for v in cache.values()) > MAX_BYTES:
        cache.popitem(last=False)
    return audio
