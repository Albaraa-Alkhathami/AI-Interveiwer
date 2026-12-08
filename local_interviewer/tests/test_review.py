"""Regression cases found during the final practical review; never call live AI."""
import pytest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from feedback import FeedbackService
from test_interview_flow import flow, adapter, start, answer


def test_configured_service_does_not_claim_a_verified_connection():
    service=FeedbackService(True,'fixture-not-a-key','https://api.groq.com/openai/v1','openai/gpt-oss-20b',3)
    status=service.public_status()
    assert 'configured' in status['message'].casefold()
    assert 'available' not in status['message'].casefold()


@pytest.mark.parametrize('code,phrase',[('connection_error','connect'),('output_limit','incomplete'),('invalid_assessment','verified')])
def test_service_failure_reason_is_clear_without_raw_diagnostics(code,phrase):
    service=FeedbackService(True,'fixture-not-a-key','https://api.groq.com/openai/v1','openai/gpt-oss-20b',3)
    service.last_error={'code':code,'http_status':None}
    assert phrase in service.user_message().casefold()


def test_bootstrap_restores_finished_real_http_session_without_an_extra_call(flow):
    client,provider,_=flow;provider.assessment_scores=[4]
    run=answer(client,start(client),0)
    _,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert client.bootstrap()['run']['report']==finished['report']
    assert client.bootstrap()['run']['answers']==finished['answers']
    assert provider.calls==1


def test_successful_request_clears_a_previous_transient_error(monkeypatch):
    service=FeedbackService(True,'fixture-not-a-key','https://api.groq.com/openai/v1','openai/gpt-oss-20b',3)
    service.last_error={'code':'connection_error','http_status':None}
    monkeypatch.setattr(service,'_request',lambda _: {'completed':True})
    assert service.complete('test',{})==({'completed':True},None)
    assert service.public_status()['error_code'] is None


def test_accidental_outer_whitespace_in_environment_credential_is_not_transmitted():
    service=FeedbackService(True,'  fixture-not-a-key\r\n','https://api.groq.com/openai/v1','openai/gpt-oss-20b',3)
    assert service.key=='fixture-not-a-key'
