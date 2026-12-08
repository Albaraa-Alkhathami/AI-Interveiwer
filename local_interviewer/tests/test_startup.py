"""Real loopback startup conflicts; no processes are killed and no AI is used."""
import errno
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import threading
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from startup import start_or_reuse, workspace_identity
from server import Server, WORKSPACE_ID
from adapter import Adapter


@pytest.fixture(scope='module')
def adapter():return Adapter()


@pytest.fixture
def running(adapter):
    app=Server(0,adapter)
    threading.Thread(target=app.serve_forever,daemon=True).start()
    yield app
    app.shutdown();app.server_close()


def test_same_workspace_reuses_existing_server_without_starting_twice(running):
    messages=[]
    def forbidden(_):pytest.fail('A second server was started')
    server,url=start_or_reuse(running.server_port,forbidden,WORKSPACE_ID,announce=messages.append)
    assert server is None and url==f'http://127.0.0.1:{running.server_port}'
    assert any('already running' in line for line in messages)
    assert any('environment' in line for line in messages)


def test_foreign_service_is_not_stopped_and_another_port_is_selected(adapter):
    class Foreign(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            self.send_response(200);self.end_headers();self.wfile.write(b'{"app_id":"another-program"}')
    foreign=ThreadingHTTPServer(('127.0.0.1',0),Foreign)
    threading.Thread(target=foreign.serve_forever,daemon=True).start()
    chosen=None
    try:
        chosen,url=start_or_reuse(foreign.server_port,lambda p:Server(p,adapter),WORKSPACE_ID,announce=lambda _:None)
        assert chosen.server_port!=foreign.server_port
        assert foreign.fileno()>=0 and chosen.server_address[0]=='127.0.0.1'
    finally:
        if chosen:chosen.server_close()
        foreign.shutdown();foreign.server_close()


def test_different_workspace_is_not_reused(running,adapter):
    running.workspace_id='another-checkout'
    chosen=None
    try:
        chosen,url=start_or_reuse(running.server_port,lambda p:Server(p,adapter),WORKSPACE_ID,announce=lambda _:None)
        assert chosen is not None and chosen.server_port!=running.server_port
    finally:
        if chosen:chosen.server_close()


def test_conflicts_are_bounded_and_explained(monkeypatch):
    import startup
    monkeypatch.setattr(startup,'probe_existing',lambda *_:None)
    calls=[]
    def busy(port):calls.append(port);raise OSError(errno.EADDRINUSE,'busy')
    with pytest.raises(RuntimeError,match='No available loopback port'):
        start_or_reuse(8765,busy,'workspace',attempts=3,announce=lambda _:None)
    assert calls==[8765,8766,8767]


def test_workspace_identity_does_not_expose_a_path(tmp_path):
    value=workspace_identity(tmp_path)
    assert len(value)==64 and str(tmp_path) not in value
    assert value!=workspace_identity(tmp_path/'another')


def test_fresh_instance_does_not_reuse_old_provider_or_credential_settings(running,adapter):
    chosen=None
    try:
        chosen,url=start_or_reuse(running.server_port,lambda p:Server(p,adapter),WORKSPACE_ID,
            reuse_existing=False,announce=lambda _:None)
        assert chosen is not None and chosen.server_port!=running.server_port
        assert running.fileno()>=0
    finally:
        if chosen:chosen.server_close()
