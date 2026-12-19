"""Short-lived text generation deduplication; keys contain hashes, not visitor text."""
import asyncio
import hashlib
import json
from collections import OrderedDict
from copy import deepcopy
from time import monotonic

from heritage_ai.common.provider_key import current_key

cache = OrderedDict()
inflight = {}
TTL = 120


async def generate_once(generate, model, parts, instruction, generation, *,
                        validate=None, trace=None, reuse_completed=True):
    serialized = json.dumps([current_key(), model, parts,
                             instruction, generation], sort_keys=True)
    digest = hashlib.sha256(serialized.encode()).hexdigest()
    # Include the callable so tests/provider replacements cannot reuse another provider's result.
    key = (generate, digest, reuse_completed)
    for old in list(cache):
        if cache[old][0] <= monotonic():
            del cache[old]
    if reuse_completed and key in cache:
        if trace is not None:
            trace["provider_status"] = "cached"
        cache.move_to_end(key)
        return deepcopy(cache[key][1])
    pending_key = (asyncio.get_running_loop(), key)
    task = inflight.get(pending_key)
    if trace is not None:
        trace["provider_status"] = "requested" if task is None else "shared"
    if task is None:
        async def run():
            content = await generate(model, parts, instruction, generation)
            return validate(content) if validate else content

        task = asyncio.create_task(run())
        inflight[pending_key] = task

        def finished(completed):
            inflight.pop(pending_key, None)
            if completed.cancelled() or completed.exception() is not None:
                return
            if not reuse_completed:
                return
            cache[key] = (monotonic() + TTL, deepcopy(completed.result()))
            while len(cache) > 64:
                cache.popitem(last=False)

        task.add_done_callback(finished)
    return deepcopy(await asyncio.shield(task))
