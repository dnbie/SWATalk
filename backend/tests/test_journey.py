import pytest
from fastapi.testclient import TestClient
from raaji.interview import GREETING, amount
from raaji.main import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv('RAAJI_DB_PATH', str(tmp_path / 'test.sqlite3'))
    monkeypatch.setenv('RAAJI_MODE', 'demo')
    return TestClient(app)


def test_complete_interview_revision_history_download(client):
    state = client.post('/api/assessments', json={}).json()
    id = state['id']
    assert state['messages'][0]['text'] == GREETING

    def say(text, **options):
        nonlocal state
        response = client.post(f'/api/assessments/{id}/turn',
                               json={'text': text, 'version': state['version'], **options})
        assert response.status_code == 200, response.text
        state = response.json()

    say('idea: சிறுதானிய உணவு, location: Coimbatore')
    assert state['active_field'] == 'budget'
    say('50 or 60 thousand')
    assert state['active_field'] == 'budget'
    say('ஒரு லட்சம்', confidence=.45)
    assert state['pending']['budget'][1] == 100000
    say('ஆம்', confidence=.92)
    assert state['active_field'] == 'skills'

    for text in ['ஆறு வருடங்கள் சமையல்', 'Office commuters', 'Tea shops', 'Home kitchen',
                 '45,000', '₹120', '55', '8.5k', '240', '30 regular customers', 'குறைந்த ஆபத்து']:
        say(text)
    assert state['complete']
    assert state['report']['recommendation']['code'] == 'pilot'
    assert state['report']['finance']['scenarios'][1]['net_profit'] == 7100

    say('விலை 150', revision=True, confidence=.91)
    assert state['report']['finance']['scenarios'][1]['net_profit'] == 14300
    assert client.get(f'/api/assessments/{id}').json() == state
    assert client.get('/api/assessments').json()[0]['idea'] == 'சிறுதானிய உணவு'
    download = client.get(f'/api/assessments/{id}/report')
    assert download.headers['content-disposition'].startswith('attachment')
    assert '14300' in download.text
    assert client.post(f'/api/assessments/{id}/turn', json={'text': '120', 'version': 0}).status_code == 409


@pytest.mark.parametrize('sample', ['snacks', 'tailoring'])
def test_samples(client, sample):
    result = client.post('/api/assessments', json={'sample': sample}).json()
    assert result['complete']
    assert result['report']['finance']['scenarios'][1]['revenue'] > 0
    assert 'Demo' in result['report']['source']


@pytest.mark.parametrize(('text','expected'), [('fifty thousand', 50000), ('ஐந்து ஆயிரம்', 5000),
                                              ('௧௫௦', 150), ('1.5 lakh', 150000), ('20 30', None)])
def test_spoken_amounts(text, expected):
    assert amount(text, 'budget') == expected


def test_retry_preserves_single_turn(client):
    from uuid import uuid4

    state = client.post('/api/assessments', json={}).json()
    body = {'text': 'Tea stall', 'version': 0, 'request_id': str(uuid4())}
    path = f"/api/assessments/{state['id']}/turn"
    first = client.post(path, json=body)
    retry = client.post(path, json=body)
    assert first.status_code == retry.status_code == 200
    assert first.json() == retry.json()
    assert first.json()['step'] == 1
    assert len(first.json()['messages']) == 3
