"""Extract safe quota diagnostics from Google's structured error response."""
import math
import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime


def retry_seconds(value: str | None) -> int | None:
    seconds = _seconds(value)
    if seconds is not None or not value:
        return seconds
    try:
        when = parsedate_to_datetime(value)
        return max(1, math.ceil((when - datetime.now(UTC)).total_seconds()))
    except (TypeError, ValueError, OverflowError):
        return None


def parse(response) -> dict:
    try:
        error = response.json().get("error", {})
        if not isinstance(error, dict):
            error = {}
    except (ValueError, AttributeError):
        error = {}
    details = error.get("details", [])
    if not isinstance(details, list):
        details = []
    metrics = []
    limits = []
    reasons = []
    metadata = {}
    retry = None
    for item in details:
        if not isinstance(item, dict):
            continue
        kind = item.get("@type", "")
        if kind.endswith("QuotaFailure"):
            for violation in item.get("violations", []):
                if isinstance(violation, dict):
                    metric = violation.get("quotaMetric") or violation.get("subject")
                    if isinstance(metric, str) and re.fullmatch(r"[\w./-]{1,160}", metric):
                        metrics.append(metric)
                    limit = violation.get("quotaId")
                    if isinstance(limit, str) and re.fullmatch(r"[\w./-]{1,160}", limit):
                        reasons.append(limit)
                    value = violation.get("quotaValue")
                    if isinstance(value, (int, float)) and value >= 0:
                        limits.append(value)
        elif kind.endswith("ErrorInfo"):
            reason = item.get("reason")
            if isinstance(reason, str) and re.fullmatch(r"[A-Z_]{1,80}", reason):
                reasons.append(reason)
            raw_metadata = item.get("metadata")
            if not isinstance(raw_metadata, dict):
                raw_metadata = {}
            for name in ("quota_metric", "quota_limit"):
                value = raw_metadata.get(name)
                if isinstance(value, str) and re.fullmatch(r"[\w./-]{1,160}", value):
                    metadata[name] = value
        elif kind.endswith("RetryInfo"):
            retry = _seconds(item.get("retryDelay"))
    header_retry = retry_seconds(response.headers.get("retry-after"))
    retry = header_retry if header_retry is not None else retry
    raw_message = error.get("message", "")
    safe_message = ("You exceeded your current quota" if isinstance(raw_message, str) and
                    raw_message.startswith("You exceeded your current quota") else None)
    return {"code": error.get("code"), "status": error.get("status"),
            "message": safe_message, "metadata": metadata, "limits": limits,
            "reason": reasons[0] if reasons else None,
            "metrics": list(dict.fromkeys(metrics)), "retry_after": retry,
            "has_details": bool(details)}


def _seconds(value) -> int | None:
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"(\d+(?:\.\d+)?)(?:s)?", value.strip())
    if not match:
        return None
    return max(1, min(86400, math.ceil(float(match.group(1)))))


def message(info: dict, model: str, seconds: int) -> str:
    metrics = " ".join(info["metrics"] + ([info["reason"]] if info["reason"] else []))
    lower = metrics.lower()
    if "per_day" in lower or "perday" in lower or "rpd" in lower:
        cause = "daily request quota"
    elif "per_minute" in lower or "perminute" in lower or "rpm" in lower:
        cause = "per-minute request quota"
    elif "token" in lower:
        cause = "token quota"
    elif "search" in lower or "ground" in lower:
        cause = "Search grounding quota"
    else:
        cause = "quota (Google did not identify which limit)"
    return (f"Google's {cause} is exhausted for {model}. "
            f"Try again after {seconds} seconds; check your Free Tier limits in AI Studio.")
