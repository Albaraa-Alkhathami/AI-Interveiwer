"""Real dataset/API tests. No external providers or original-file writes."""
import http.client
import json
from pathlib import Path
import sys
import threading
import time
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from adapter import Adapter
from server import Server


@pytest.fixture(scope='module')
def server():
    app = Server(0, Adapter())
    threading.Thread(target=app.serve_forever, daemon=True).start()
    yield app
    app.shutdown()
    app.server_close()


class Client:
    def __init__(self, server):
        self.server = server
        self.cookie = self.csrf = ''

    def request(self, path, data=None, headers=None, raw=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        h = {'Origin': f'http://127.0.0.1:{self.server.server_port}', 'Cookie': self.cookie,
             'Content-Type': 'application/json', 'X-CSRF-Token': self.csrf}
        h.update(headers or {})
        conn.request('POST' if data is not None or raw is not None else 'GET', path,
                     body=raw if raw is not None else json.dumps(data) if data is not None else None, headers=h)
        r = conn.getresponse()
        body = r.read()
        if r.getheader('Set-Cookie'):
            self.cookie = r.getheader('Set-Cookie').split(';')[0]
        if 'application/json' in r.getheader('Content-Type', ''):
            body = json.loads(body)
        status, response_headers = r.status, dict(r.getheaders())
        conn.close()
        return status, body, response_headers

    def bootstrap(self):
        status, result, _ = self.request('/api/bootstrap')
        assert status == 200
        self.csrf = result['csrf']
        return result


@pytest.fixture
def client(server):
    server.requests.clear()
    c = Client(server)
    c.bootstrap()
    return c


def test_real_dataset_and_categories(client):
    result = client.bootstrap()
    assert result['rows'] == len(client.server.adapter.rows)
    assert {s['name'] for s in result['subjects']} == {r['subject'] for r in client.server.adapter.rows}


def test_full_practice_flow_and_replay(client):
    status, run, _ = client.request('/api/practice', {'subject':'Java', 'difficulty':'Easy', 'count':2})
    assert status == 200
    corpus = client.server.adapter.rows
    assert all(any(r['question'] == q['question'] and r['subject'] == 'Java' for r in corpus) for q in run['questions'])
    for i in range(2):
        data = {'run_id':run['id'], 'index':i, 'answer':'<script>alert("not executed")</script> I would explain the mechanism.'}
        status, updated, _ = client.request('/api/answer', data)
        assert status == 200
        assert updated['answers'][i]['reference'] == next(r['answer'] for r in corpus if r['question'] == run['questions'][i]['question'])
        assert client.request('/api/answer', data)[0] == 409
    assert len(client.bootstrap()['run']['answers']) == 2
    assert client.request('/api/reset', {})[0] == 200
    assert client.bootstrap()['run'] is None


def test_session_isolation_and_stale_run(client):
    _, run, _ = client.request('/api/practice', {'subject':'Java', 'difficulty':'Easy', 'count':1})
    other = Client(client.server)
    other.bootstrap()
    assert other.request('/api/answer', {'run_id':run['id'], 'index':0, 'answer':'test'})[0] == 409
    assert other.bootstrap()['run'] is None
    assert client.request('/api/answer', {'run_id':'old', 'index':0, 'answer':'test'})[0] == 409


@pytest.mark.parametrize('headers', [{'Origin':'https://evil.example'}, {'Host':'evil.example'}, {'Sec-Fetch-Site':'cross-site'}, {'X-CSRF-Token':'wrong'}, {'Cookie':''}])
def test_browser_boundary(client, headers):
    assert client.request('/api/reset', {}, headers)[0] == 403


@pytest.mark.parametrize('data', [{'subject':'JavaScript-not-real','difficulty':'Easy','count':1}, {'subject':'Java','difficulty':'Expert','count':1}, {'subject':'Java','difficulty':'Easy','count':True}, {'subject':'Java','difficulty':'Easy','count':11}])
def test_invalid_configuration(client, data):
    assert client.request('/api/practice', data)[0] == 400


def test_size_json_content_type_and_files(client):
    assert client.request('/api/reset', raw='{')[0] == 400
    assert client.request('/api/reset', raw='[]')[0] == 400
    assert client.request('/api/reset', {}, {'Content-Type':'text/plain'})[0] == 415
    assert client.request('/api/reset', raw='x'*17000)[0] == 413
    for path in ['/../combined_dataset.csv', '/original-baseline.json', '/api/../../search_app.py', '/.git/config']:
        assert client.request(path)[0] == 404


def test_security_headers_and_loopback(client):
    status, html, headers = client.request('/')
    assert status == 200 and b'Interview Studio' in html
    assert client.server.server_address[0] == '127.0.0.1'
    assert "script-src 'self'" in headers['Content-Security-Policy']
    assert headers['X-Frame-Options'] == 'DENY'
    assert 'Access-Control-Allow-Origin' not in headers
    _, _, headers = client.request('/api/bootstrap')
    assert 'HttpOnly' in headers['Set-Cookie'] and 'SameSite=Strict' in headers['Set-Cookie']


def test_session_expiry(client):
    sid = client.cookie.split('=')[1]
    client.server.sessions[sid]['touched'] = time.monotonic() - 3601
    assert client.request('/api/reset', {})[0] == 403


def test_rate_limit(client):
    client.server.requests.extend([time.monotonic()] * 120)
    assert client.request('/api/bootstrap')[0] == 429


def test_invalid_answer_and_search_not_ready(client):
    _, run, _ = client.request('/api/practice', {'subject':'Java', 'difficulty':'Easy', 'count':1})
    for answer in ['', ' '*20, 'x'*6001, 42]:
        assert client.request('/api/answer', {'run_id':run['id'],'index':0,'answer':answer})[0] == 400
    assert client.request('/api/search', {'subject':'Java','difficulty':'Easy','query':'Java inheritance'})[0] == 409


def test_exact_filter_adapter(client):
    a = client.server.adapter
    assert all(a.rows[i]['subject'] == 'Java' for i in a.pool('jAvA', 'Easy'))


def test_origin_must_match_exact_host(client):
    assert client.request('/api/reset', {}, {'Origin':f'http://localhost:{client.server.server_port}'})[0] == 403
    assert client.request('/api/reset', {}, {'Origin':''})[0] == 403


def test_landing_navigation_does_not_allow_cross_site_api(client):
    headers = {'Origin':'', 'Sec-Fetch-Site':'cross-site', 'Sec-Fetch-Mode':'navigate'}
    assert client.request('/', headers=headers)[0] == 200
    assert client.request('/api/bootstrap', headers=headers)[0] == 403


def test_concurrent_duplicate_submission(client):
    _, run, _ = client.request('/api/practice', {'subject':'Java', 'difficulty':'Easy', 'count':1})
    from concurrent.futures import ThreadPoolExecutor
    data = {'run_id':run['id'], 'index':0, 'answer':'Explain and verify the mechanism.'}
    def submit(_):
        other = Client(client.server)
        other.cookie, other.csrf = client.cookie, client.csrf
        return other.request('/api/answer', data)[0]
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(submit, range(2))) == [200, 409]


def test_bootstrap_identifies_correct_app_dataset_and_ai_state(client):
    data=client.bootstrap()
    assert data['app_id']=='ai-interviewer-local'
    assert data['dataset']=='combined_dataset.csv'
    java=next(s for s in data['subjects'] if s['name']=='Java')
    assert java['difficulties']['Easy']==len(client.server.adapter.pool('Java','Easy'))
    assert sum(java['difficulties'].values())==java['count']
    assert data['ai']['available'] is False and 'disabled' in data['ai']['message']


def test_missing_ai_cannot_silently_start_a_billable_interview(client):
    status,result,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':5,'ai':True})
    assert status==400 and 'disabled' in result['error']
    assert client.bootstrap()['run'] is None


def test_five_question_session_reads_real_csv_and_finishes(client):
    from adapter import engine, ROOT
    assert engine.CSV_PATH==ROOT/'combined_dataset.csv'
    status,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':5,'ai':False})
    assert status==200 and len(run['questions'])==5
    assert len({q['question'] for q in run['questions']})==5
    corpus={row['question']:row for row in client.server.adapter.rows}
    for i,question in enumerate(run['questions']):
        assert corpus[question['question']]['subject']=='Java'
        status,updated,_=client.request('/api/answer',{'run_id':run['id'],'index':i,'answer':'I explain the mechanism and verify a small example.'})
        assert status==200
        assert updated['answers'][i]['reference']==corpus[question['question']]['answer']
    status,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert status==200 and finished['finished']
    assert finished['report']['coverage']=='0/5' and finished['report']['score'] is None


def test_port_cannot_be_shared_with_a_second_application(server):
    with pytest.raises(OSError):
        Server(server.server_port,server.adapter)


def test_health_is_session_free_and_contains_no_secrets(client):
    from server import WORKSPACE_ID
    before=len(client.server.sessions)
    status,data,headers=client.request('/api/health')
    assert status==200 and data['workspace_id']==WORKSPACE_ID
    assert data['port']==client.server.server_port
    assert set(data)=={'app_id','workspace_id','port','protocol_version'}
    assert 'Set-Cookie' not in headers and len(client.server.sessions)==before


def test_references_are_not_revealed_before_an_answer(client):
    _,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':3,'ai':False})
    assert run['answers']==[]
    assert all('reference' not in question and 'answer' not in question for question in run['questions'])
    saved=client.bootstrap()['run']
    assert all('reference' not in question for question in saved['questions'])
    _,after,_=client.request('/api/answer',{'run_id':run['id'],'index':0,'answer':'I explain and verify the relevant mechanism.'})
    assert after['answers'][0]['reference']
    assert len(after['answers'])==1


def test_parallel_provider_ports_do_not_overwrite_each_others_browser_cookie(client):
    _,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':1,'ai':False})
    app=Server(0,client.server.adapter)
    threading.Thread(target=app.serve_forever,daemon=True).start()
    try:
        other=Client(app);other.bootstrap()
        assert client.cookie.split('=')[0]!=other.cookie.split('=')[0]
        merged=client.cookie+'; '+other.cookie
        client.cookie=merged
        assert client.bootstrap()['run']['id']==run['id']
    finally:
        app.shutdown();app.server_close()
