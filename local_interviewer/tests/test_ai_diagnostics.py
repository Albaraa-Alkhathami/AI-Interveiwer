from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from ai_diagnostics import check_ai
from feedback import FeedbackService


def test_missing_settings_are_reported_without_a_provider_call(monkeypatch):
    service=FeedbackService(True,key='fixture-credential-not-real')
    monkeypatch.setattr(service,'_request',lambda _:pytest.fail('Missing settings must not trigger a request'))
    messages=[]
    assert check_ai(service,messages.append)==2
    text=' '.join(messages)
    assert 'OPENAI_API_KEY: present' in text and 'OPENAI_BASE_URL: missing' in text
    assert service.key not in text and service.calls==0


def test_small_probe_is_one_capped_request_and_never_prints_credentials(monkeypatch):
    service=FeedbackService(True,'fixture-credential-not-real','https://api.groq.com/openai/v1','openai/gpt-oss-20b',20)
    payloads=[]
    def request(payload):
        payloads.append(payload)
        return {'question':'How does a mutex prevent concurrent updates to shared state in Java?'}
    monkeypatch.setattr(service,'_request',request)
    messages=[]
    assert check_ai(service,messages.append)==0
    assert service.calls==1 and service.max_requests==1 and len(payloads)==1
    assert payloads[0]['max_tokens']==256 and payloads[0]['reasoning_effort']=='low'
    assert service.key not in ' '.join(messages)
    assert 'not remaining daily quota' in ' '.join(messages)


def test_invalid_completion_does_not_get_retried(monkeypatch):
    service=FeedbackService(True,'fixture-credential-not-real','https://api.groq.com/openai/v1','test',3)
    monkeypatch.setattr(service,'_request',lambda _: {'question':''})
    messages=[]
    assert check_ai(service,messages.append)==1 and service.calls==1


def test_environment_configuration_is_used_without_defaulting_a_model(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','fixture-credential-not-real')
    monkeypatch.setenv('OPENAI_BASE_URL','https://api.groq.com/openai/v1')
    monkeypatch.setenv('OPENAI_MODEL','openai/gpt-oss-20b')
    monkeypatch.setenv('INTERVIEW_AI_ENABLED','1')
    service=FeedbackService.from_environment()
    assert service.enabled and service.key=='fixture-credential-not-real'
    assert service.base_url=='https://api.groq.com/openai/v1' and service.model=='openai/gpt-oss-20b'
