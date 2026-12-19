from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx

from heritage_ai.common import quota_detail


def test_http_date_retry_after():
    later = datetime.now(UTC) + timedelta(seconds=45)
    seconds = quota_detail.retry_seconds(format_datetime(later, usegmt=True))
    assert 43 <= seconds <= 45
    assert quota_detail.retry_seconds("unknown") is None


def test_google_quota_details_and_retry_delay():
    metric = "generativelanguage.googleapis.com/generate_content_free_tier_requests"
    response = httpx.Response(429, json={"error": {"code": 429,
        "status": "RESOURCE_EXHAUSTED", "details": [{
            "@type": "type.googleapis.com/google.rpc.QuotaFailure",
            "violations": [{"quotaMetric": metric,
                            "quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}, {
            "@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "42.5s"}]}})
    info = quota_detail.parse(response)
    assert info["retry_after"] == 43
    assert info["metrics"] == [metric]
    assert "daily request quota" in quota_detail.message(info, "gemini-test", 43)


def test_actual_interactions_shape_does_not_invent_metric():
    response = httpx.Response(429, headers={"retry-after": "30"}, json={"error": {
        "code": "too_many_requests", "message": "You exceeded your current quota"}})
    info = quota_detail.parse(response)
    assert info["retry_after"] == 30 and info["metrics"] == []
    assert "did not identify which limit" in quota_detail.message(info, "gemini-test", 30)
