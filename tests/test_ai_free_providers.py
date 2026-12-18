"""Free-provider migration: no paid fallback, bounded attempts, real HTTP shapes."""
import json

import httpx
import pytest

import ai_core as ai
import storage as st


@pytest.fixture
def free_world(db_path, monkeypatch):
    conn = st.connect(db_path)
    st.init_db(conn)
    conn.execute("DELETE FROM ai_interaction")
    conn.execute("DELETE FROM ai_budget")
    conn.execute("DELETE FROM app_setting WHERE key LIKE 'ai_%'")
    conn.commit()
    st.set_setting(conn, 'ai_provider_policy', 'free')
    st.set_setting(conn, 'ai_mode', 'assistant')
    for provider in ai.FREE_PROVIDERS:
        prefix = 'CSS_' + provider.upper()
        monkeypatch.setenv(prefix + '_API_KEY', 'synthetic-secret-' + provider)
        monkeypatch.setenv(prefix + '_FREE_PLAN', '1')
    monkeypatch.setenv('CSS_CLOUDFLARE_ACCOUNT_ID', 'a' * 32)
    monkeypatch.setenv('CSS_CLOUDFLARE_MODEL', ai.CLOUDFLARE_FREE_MODELS[0])
    monkeypatch.setenv('CSS_OPENROUTER_MODEL', 'example/model:free')
    monkeypatch.setenv('CSS_GROQ_MODEL', 'verified-free-model')
    # Retired paid key must never be reached, even for Gemini-only features/tests.
    monkeypatch.setenv('CSS_GEMINI_API_KEY', 'retired-secret')
    ai._FREE_COOLDOWNS.clear()
    monkeypatch.setattr(ai.rl, 'allow', lambda *args: True)
    def unexpected(*args, **kwargs):
        raise AssertionError('Unexpected outbound AI request')
    monkeypatch.setattr(httpx, 'post', unexpected)
    yield conn, monkeypatch
    ai._FREE_COOLDOWNS.clear()
    conn.close()


def response(text='{"ok": true}', **extra):
    return httpx.Response(200, json={'choices': [{'message': {'content': text}, 'finish_reason': 'stop'}],
                                     'usage': {'prompt_tokens': 4, 'completion_tokens': 3}, **extra})


def ask(conn, **kwargs):
    return ai.ask(conn, None, 'nl_router', 'synthetic input', response_schema={'type': 'object'}, **kwargs)


@pytest.mark.parametrize('provider', ai.FREE_PROVIDERS)
def test_provider_request_contract(free_world, provider):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', provider)
    def post(url, *, json, headers, timeout, follow_redirects):
        assert 'gemini' not in url
        assert follow_redirects is False
        assert headers['Authorization'] == 'Bearer synthetic-secret-' + provider
        assert json['response_format'] == {'type': 'json_object'}
        assert timeout.connect <= 3
        assert 'JSON' in json['messages'][0]['content']
        if provider == 'cloudflare':
            assert url == 'https://api.cloudflare.com/client/v4/accounts/' + 'a' * 32 + '/ai/v1/chat/completions'
        if provider == 'openrouter':
            assert json['model'].endswith(':free')
            assert json['provider'] == {'max_price': {'prompt': 0, 'completion': 0}, 'require_parameters': True}
            assert 'models' not in json
        return response()
    mp.setattr(httpx, 'post', post)
    result, iid = ask(conn)
    assert result['parsed'] == {'ok': True}
    row = conn.execute('SELECT provider,model,prompt_masked,response_masked FROM ai_interaction WHERE id=?', (iid,)).fetchone()
    assert row[0] == provider
    assert row[1] == ai.free_provider_status(provider)['model']
    assert row[2] is None and row[3] is None


@pytest.mark.parametrize('code', [400, 401, 402, 403, 404, 410, 429, 500, 503])
def test_failover_logs_safe_cause_and_counts_each_attempt(free_world, code):
    conn, mp = free_world
    calls = []
    def post(url, **kwargs):
        calls.append(url)
        return httpx.Response(code, text='synthetic-secret-cloudflare PRIVATE SOURCE') if len(calls) == 1 else response()
    mp.setattr(httpx, 'post', post)
    result, _ = ask(conn)
    assert result['model'] == 'example/model:free'
    assert len(calls) == 2
    assert conn.execute('SELECT SUM(calls) FROM ai_budget').fetchone()[0] == 2
    rows = conn.execute('SELECT provider,outcome,error,model FROM ai_interaction ORDER BY id').fetchall()
    assert [(r[0], r[1]) for r in rows] == [('cloudflare', 'fallback_error'), ('openrouter', 'ok')]
    assert f'HTTP {code}' in rows[0][2]
    assert 'PRIVATE SOURCE' not in str([tuple(r) for r in rows])
    assert 'synthetic-secret' not in str([tuple(r) for r in rows])


def test_budget_exhaustion_never_tries_next_provider(free_world):
    conn, mp = free_world
    st.set_setting(conn, 'ai_daily_cap', '1')
    calls = []
    mp.setattr(httpx, 'post', lambda url, **kw: calls.append(url) or httpx.Response(503))
    with pytest.raises(ai.AIBudgetExceeded):
        ask(conn)
    assert len(calls) == 1
    assert conn.execute('SELECT SUM(calls) FROM ai_budget').fetchone()[0] == 1


@pytest.mark.parametrize('setting,value', [('ai_mode', 'off'), ('ai_feature_nl_router', '0'),
    ('ai_provider_order', 'gemini'), ('ai_provider_order', 'groq,groq'), ('ai_provider_order', ''),
    ('ai_provider_policy', 'typo')])
def test_policy_and_feature_gates_never_touch_network(free_world, setting, value):
    conn, _ = free_world
    st.set_setting(conn, setting, value)
    with pytest.raises(ai.AIUnavailable):
        ask(conn)
    assert conn.execute('SELECT COUNT(*) FROM ai_budget').fetchone()[0] == 0


@pytest.mark.parametrize('feature,images', [('harmonize', None), ('travel_scan', None),
    ('intake_read', None), ('intake_attach', None), ('nl_router', [('image/png', b'private')])])
def test_restricted_features_remain_local(free_world, feature, images):
    conn, _ = free_world
    st.set_setting(conn, 'ai_feature_' + feature, '1')
    with pytest.raises(ai.AIUnavailable):
        ai.ask(conn, None, feature, 'private', images=images)
    if feature != 'nl_router':
        assert not ai.ai_available(conn, feature)


@pytest.mark.parametrize('provider,env,value', [
    ('openrouter', 'CSS_OPENROUTER_MODEL', 'example/paid'),
    ('openrouter', 'CSS_OPENROUTER_MODEL', 'openrouter/free'),
    ('cloudflare', 'CSS_CLOUDFLARE_MODEL', '@cf/paid/model'),
    ('cloudflare', 'CSS_CLOUDFLARE_MODEL', '@cf/meta/llama-3.1-8b-instruct'),
    ('cloudflare', 'CSS_CLOUDFLARE_ACCOUNT_ID', '../other-account'),
    ('cloudflare', 'CSS_CLOUDFLARE_FREE_PLAN', '0'),
    ('groq', 'CSS_GROQ_FREE_PLAN', '0'), ('groq', 'CSS_GROQ_MODEL', ''),
])
def test_unverified_or_paid_configuration_is_blocked(free_world, provider, env, value):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', provider)
    mp.setenv(env, value)
    assert not ai.ai_available(conn)
    with pytest.raises(ai.AIUnavailable):
        ask(conn)


def test_429_honors_retry_after_and_skips_without_spending_budget(free_world):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', 'groq')
    calls = []
    mp.setattr(httpx, 'post', lambda *a, **k: calls.append(1) or httpx.Response(429, headers={'Retry-After': '120'}))
    with pytest.raises(ai.AIUnavailable):
        ask(conn)
    assert 118 <= ai.free_provider_status('groq')['cooldown'] <= 120
    with pytest.raises(ai.AIUnavailable):
        ask(conn)
    assert len(calls) == 1
    assert conn.execute('SELECT SUM(calls) FROM ai_budget').fetchone()[0] == 1


@pytest.mark.parametrize('payload', [None, [], {}, {'choices': []}, {'choices': [None]},
    {'choices': [{'message': {'content': '[]'}}]}, {'choices': [{'message': {'content': 'not JSON'}}]},
    {'choices': [{'message': {'content': '{}'}, 'finish_reason': 'length'}]}])
def test_invalid_responses_stay_inside_ai_error_contract(free_world, payload):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', 'groq')
    mp.setattr(httpx, 'post', lambda *a, **k: httpx.Response(200, content=json.dumps(payload)))
    with pytest.raises(ai.AIBadResponse):
        ask(conn)


def test_timeout_can_fail_over_without_retrying_same_provider(free_world):
    conn, mp = free_world
    calls = []
    def post(url, **kw):
        calls.append(url)
        if len(calls) == 1:
            raise httpx.ReadTimeout('secret provider detail')
        return response()
    mp.setattr(httpx, 'post', post)
    ask(conn)
    assert len(calls) == 2 and calls[0] != calls[1]
    assert conn.execute('SELECT outcome FROM ai_interaction ORDER BY id').fetchone()[0] == 'fallback_timeout'


def test_old_diagnostic_routes_cannot_reach_gemini_or_unverified_groq(free_world):
    conn, _ = free_world
    for fn in (ai.test_connection, ai.test_groq_connection):
        with pytest.raises(ai.AIUnavailable):
            fn(conn)


@pytest.mark.parametrize('reply', ['{"wrong": true}', '{"ok": 1}'])
def test_json_diagnostic_checks_semantics_even_with_ai_off(free_world, reply):
    conn, mp = free_world
    st.set_setting(conn, 'ai_mode', 'off')
    mp.setattr(httpx, 'post', lambda *a, **k: response(reply))
    with pytest.raises(ai.AIBadResponse):
        ai.test_free_connection(conn, 'groq')
    assert conn.execute('SELECT outcome FROM ai_interaction ORDER BY id DESC').fetchone()[0] == 'fallback_error'


def test_admin_policy_validation_and_old_form_preservation(free_world, admin):
    conn, _ = free_world
    assert admin.post('/admin/ai/settings', data={'ai_provider_policy': 'free',
                      'ai_provider_order': 'openrouter,groq'}, follow_redirects=False).status_code == 303
    assert ai.free_provider_order(conn) == ('openrouter', 'groq')
    admin.post('/admin/ai/settings', data={'ai_provider_policy': 'legacy', 'ai_provider_order': 'gemini'})
    assert ai.provider_policy(conn) == 'free'
    admin.post('/admin/ai/settings', data={'ai_mode': 'router'})
    assert ai.provider_policy(conn) == 'free'
    body = admin.get('/admin/ai').text
    assert 'Gemini is excluded' in body
    assert 'Test groq JSON response' in body
    assert 'synthetic-secret' not in body


def test_admin_json_test_and_rbac(free_world, admin, viewer):
    conn, mp = free_world
    mp.setattr(httpx, 'post', lambda *a, **k: response())
    assert viewer.post('/admin/ai/test-free/groq').status_code == 403
    assert admin.post('/admin/ai/test-free/unknown').status_code == 404
    result = admin.post('/admin/ai/test-free/groq', follow_redirects=False)
    assert result.status_code == 303 and 'passed' in result.headers['location']
    row = conn.execute('SELECT provider,outcome FROM ai_interaction ORDER BY id DESC').fetchone()
    assert tuple(row) == ('groq', 'ok')


def test_failover_stops_when_time_window_is_spent(free_world):
    conn, mp = free_world
    clock = [100.0]
    mp.setattr(ai.time, 'monotonic', lambda: clock[0])
    calls = []
    def post(url, **kwargs):
        calls.append(url)
        clock[0] += 9
        raise httpx.ReadTimeout('private')
    mp.setattr(httpx, 'post', post)
    with pytest.raises(ai.AITimeout):
        ask(conn, timeout=8)
    assert len(calls) == 1


@pytest.mark.parametrize('destination,expected', [('pulse', 'navigate'), ('private-unknown', 'fallback')])
def test_free_provider_through_assistant_route_preserves_validation(free_world, admin, destination, expected):
    _, mp = free_world
    text = json.dumps({'kind': 'navigate', 'destination': destination, 'confidence': .9, 'reason': 'Open dashboard'})
    mp.setattr(httpx, 'post', lambda *a, **k: response(text))
    result = admin.post('/api/ai/route', data={'q': 'Find my dashboard'})
    assert result.status_code == 200
    assert result.json()['kind'] == expected
    if expected == 'navigate':
        assert result.json()['url'] == '/dashboard'


def test_legacy_groq_does_not_advertise_gemini_only_intake(free_world):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_policy', 'legacy')
    st.set_setting(conn, 'ai_fallback_enabled', '1')
    mp.delenv('CSS_GEMINI_API_KEY')
    assert ai.ai_available(conn, 'intake_label')
    assert not ai.ai_available(conn, 'intake_read')
    assert not ai.ai_available(conn, 'intake_attach')


def test_invalid_token_metadata_is_provider_failure(free_world):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', 'groq')
    mp.setattr(httpx, 'post', lambda *a, **k: response(usage={'prompt_tokens': ['private']}))
    with pytest.raises(ai.AIBadResponse):
        ask(conn)


def test_default_cloudflare_model_and_diagnostic_timeout(free_world):
    conn, mp = free_world
    mp.delenv('CSS_CLOUDFLARE_MODEL')
    seen = []
    def post(url, **kwargs):
        seen.append(kwargs)
        return response()
    mp.setattr(httpx, 'post', post)
    ai.test_free_connection(conn, 'cloudflare')
    assert seen[0]['json']['model'] == '@cf/meta/llama-3.3-70b-instruct-fp8-fast'
    assert 19 <= seen[0]['timeout'].read <= 20
    assert seen[0]['timeout'].connect <= 3
    ask(conn)
    assert seen[1]['timeout'].read <= 8


def test_retired_model_error_explains_next_step_without_echoing_body(free_world):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', 'cloudflare')
    mp.setattr(httpx, 'post', lambda *a, **k: httpx.Response(410, text='private source'))
    with pytest.raises(ai.AIBadResponse, match='model or endpoint retired'):
        ai.test_free_connection(conn, 'cloudflare')
    row = conn.execute('SELECT error FROM ai_interaction ORDER BY id DESC').fetchone()
    assert 'update provider configuration' in row[0]
    assert 'private source' not in row[0]


@pytest.mark.parametrize('error,expected', [
    ({'message': 'Rate limit exceeded: free-models-per-day', 'code': 429}, 'daily request limit'),
    ({'message': 'Daily request quota exceeded'}, 'daily request limit'),
    ({'message': 'Rate limit exceeded: free-models-per-min'}, 'per-minute request limit'),
    ({'message': 'This model is temporarily rate-limited upstream'}, 'upstream model-provider limit'),
    ({'message': 'Provider returned error', 'metadata': {'provider_name': 'private name', 'raw': 'secret'}}, 'upstream model-provider limit'),
    ({'message': 'Unknown failure'}, 'quota source not identified'),
    ({'message': ['daily'], 'metadata': []}, 'quota source not identified'),
    (None, 'quota source not identified'),
])
def test_openrouter_rate_limit_reports_only_safe_categories(free_world, error, expected):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', 'openrouter')
    payload = {'error': error, 'secret': 'never echo this'}
    mp.setattr(httpx, 'post', lambda *a, **k: httpx.Response(429, json=payload))
    with pytest.raises(ai.AIUnavailable, match=expected):
        ai.test_free_connection(conn, 'openrouter')
    logged = conn.execute('SELECT error FROM ai_interaction ORDER BY id DESC').fetchone()[0]
    assert expected in logged
    assert 'private name' not in logged and 'secret' not in logged and 'never echo' not in logged
    assert ai.free_provider_status('openrouter')['cooldown'] > 0


@pytest.mark.parametrize('body', [b'not JSON', b'[]', b'x' * 65537])
def test_unclassified_openrouter_limit_does_not_invent_cause(body):
    hint = ai._free_rate_limit_hint('openrouter', httpx.Response(429, content=body))
    assert hint == 'HTTP 429: OpenRouter request limit; quota source not identified'


@pytest.mark.parametrize('setting,value,hint', [
    ('ai_mode', 'off', 'AI mode is Off'),
    ('ai_feature_nl_router', '0', 'This AI feature is disabled'),
    ('ai_provider_order', '', 'No eligible provider'),
])
def test_disabled_free_routing_logs_specific_gate_without_calling_provider(free_world, setting, value, hint):
    conn, mp = free_world
    st.set_setting(conn, setting, value)
    with pytest.raises(ai.AIUnavailable, match=hint):
        ask(conn)
    row = conn.execute('SELECT provider, outcome, error FROM ai_interaction ORDER BY id DESC').fetchone()
    assert row[0:2] == ('none', 'no_config')
    assert hint in row[2]


@pytest.mark.parametrize('error_type,phase', [
    (httpx.ConnectTimeout, 'connection setup'),
    (httpx.ReadTimeout, 'waiting for response data'),
    (httpx.WriteTimeout, 'sending request data'),
    (httpx.PoolTimeout, 'waiting for a local connection'),
    (httpx.TimeoutException, 'unknown phase'),
])
def test_timeout_phase_and_elapsed_are_safe_in_diagnostic_and_log(free_world, error_type, phase):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', 'cloudflare')
    clock = [100.0]
    mp.setattr(ai.time, 'monotonic', lambda: clock[0])
    def post(*args, **kwargs):
        clock[0] += 2.5
        raise error_type('SECRET key, prompt and private URL')
    mp.setattr(httpx, 'post', post)
    with pytest.raises(ai.AITimeout) as caught:
        ai.test_free_connection(conn, 'cloudflare')
    expected = f'Provider request timed out during {phase} (elapsed 2500 ms)'
    assert str(caught.value) == expected
    row = conn.execute('SELECT provider,outcome,error,latency_ms,prompt_masked,response_masked FROM ai_interaction ORDER BY id DESC').fetchone()
    assert tuple(row) == ('cloudflare', 'fallback_timeout', expected, 2500, None, None)


def test_failed_attempt_latency_is_separate_from_successful_fallback(free_world):
    conn, mp = free_world
    st.set_setting(conn, 'ai_provider_order', 'cloudflare,openrouter')
    clock = [100.0]
    mp.setattr(ai.time, 'monotonic', lambda: clock[0])
    calls = []
    def post(url, **kwargs):
        calls.append(url)
        if len(calls) == 1:
            clock[0] += 2
            raise httpx.ReadTimeout('private detail')
        clock[0] += 0.5
        return response()
    mp.setattr(httpx, 'post', post)
    ask(conn)
    rows = conn.execute('SELECT provider,outcome,latency_ms FROM ai_interaction ORDER BY id').fetchall()
    assert [tuple(row) for row in rows] == [('cloudflare', 'fallback_timeout', 2000), ('openrouter', 'ok', 500)]
    assert len(calls) == 2
