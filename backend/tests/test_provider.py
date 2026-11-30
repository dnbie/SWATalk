import httpx
import pytest
from raaji import analysis


@pytest.mark.parametrize('content, live', [
    ('{"insights":[{"title":"Demand","body":"Test preorders."},{"title":"Costs","body":"Confirm vendor quotes."}]}', True),
    ('{"insights":[{"title":"Demand","body":"Incomplete"}],"claim":"unverified"}', False),
])
def test_provider_schema_and_fallback(monkeypatch, content, live):
    for key, value in {
        'RAAJI_MODE': 'live', 'LLM_API_KEY': 'test-token', 'LLM_MODEL': 'test-model',
        'LLM_BASE_URL': 'https://provider.example/v1',
    }.items():
        monkeypatch.setenv(key, value)

    def post(url, *, headers, timeout, json):
        assert url == 'https://provider.example/v1/chat/completions'
        assert headers['Authorization'] == 'Bearer test-token'
        assert json['model'] == 'test-model'
        assert timeout > 0
        return httpx.Response(200, request=httpx.Request('POST', url),
                              json={'choices': [{'message': {'content': content}}]})

    monkeypatch.setattr(analysis.httpx, 'post', post)
    result = analysis.enrich({'facts': {'Business idea': 'Tea'}})
    assert ('ai_insights' in result) is live
    assert ('unavailable' in result['source']) is not live
