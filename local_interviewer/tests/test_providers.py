"""Provider payload and quota regression tests; never use a real API key."""
import io
import json
from pathlib import Path
import sys
import urllib.error
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from feedback import FeedbackService


def client(provider='gemini',model='gemini-2.5-flash'):
    return FeedbackService(True,'fixture-credential-not-real',
        'https://generativelanguage.googleapis.com/v1beta/openai/' if provider=='gemini' else 'https://api.groq.com/openai/v1',model,8)


def test_gemini_payload_preserves_config_and_avoids_groq_parameters(monkeypatch):
    service=client();payloads=[]
    monkeypatch.setattr(service,'_request',lambda p:payloads.append(p) or {'question':'A valid question?'})
    value,error=service.complete('Return JSON',{'task':'connection_check'},max_tokens=256)
    assert not error and service.provider=='gemini'
    payload=payloads[0]
    assert payload['model']=='gemini-2.5-flash' and payload['max_completion_tokens']==256
    assert 'max_tokens' not in payload and payload['reasoning_effort']=='none'
    assert service.public_status()['provider_name']=='Gemini'


def test_groq_profile_stays_compatible(monkeypatch):
    service=client('groq','openai/gpt-oss-20b');payloads=[]
    monkeypatch.setattr(service,'_request',lambda p:payloads.append(p) or {})
    service.complete('Return JSON',{})
    assert payloads[0]['reasoning_effort']=='low' and payloads[0]['max_tokens']==2600
    assert 'max_completion_tokens' not in payloads[0]


def fail_with(service,monkeypatch,code,error):
    attempts=[]
    def request(_):
        attempts.append(1)
        raise urllib.error.HTTPError('https://example.invalid',code,'error',{},io.BytesIO(json.dumps(error).encode()))
    monkeypatch.setattr(service,'_request',request)
    service.complete('JSON',{})
    return attempts


def test_gemini_daily_free_tier_limit_stops_all_future_calls(monkeypatch):
    service=client()
    attempts=fail_with(service,monkeypatch,429,{'error':{'status':'RESOURCE_EXHAUSTED','details':[
        {'violations':[{'quotaId':'GenerateRequestsPerDayPerProjectPerModel-FreeTier'}]}]}})
    assert service.stop_reason and service.public_status()['error_code']=='daily_quota'
    service.complete('JSON',{'task':'assessment'})
    assert len(attempts)==1 and service.calls==1


def test_zero_free_tier_quota_does_not_trigger_paid_fallback_or_retries(monkeypatch):
    service=client()
    fail_with(service,monkeypatch,429,{'error':{'message':'Quota exceeded for free_tier_requests, limit: 0'}})
    assert service.stop_reason and service.public_status()['error_code']=='quota_unavailable'
    assert 'free-tier' in service.availability()


def test_temporary_limit_uses_cooldown_without_sending_more_calls(monkeypatch):
    service=client()
    attempts=fail_with(service,monkeypatch,429,{'error':{'status':'RESOURCE_EXHAUSTED','details':[
        {'retryDelay':'31s'},{'violations':[{'quotaId':'GenerateRequestsPerMinutePerProjectPerModel'}]}]}})
    assert not service.stop_reason and service.public_status()['retry_after_seconds']>=30
    service.complete('JSON',{})
    assert len(attempts)==1


def test_unavailable_model_is_a_clear_permanent_error(monkeypatch):
    service=client(model='gemini-model-not-available')
    fail_with(service,monkeypatch,404,{'error':{'status':'NOT_FOUND','message':'Model not found'}})
    assert service.stop_reason and service.public_status()['error_code']=='model_unavailable'
    assert 'model' in service.availability().lower()


def test_gemini_invalid_key_400_is_not_misreported_as_payload_error(monkeypatch,capsys):
    service=client()
    fail_with(service,monkeypatch,400,{'error':{'status':'INVALID_ARGUMENT',
        'message':'API key not valid. Please pass a valid API key.',
        'details':[{'reason':'API_KEY_INVALID'}]}})
    assert service.public_status()['error_code']=='authorization' and service.stop_reason
    assert 'invalid or expired' in service.availability()
    assert 'fixture-credential-not-real' not in capsys.readouterr().out


def test_unsupported_execution_location_is_a_clear_error(monkeypatch):
    service=client()
    fail_with(service,monkeypatch,400,{'error':{'status':'FAILED_PRECONDITION','message':'User location is not supported for the API use.'}})
    assert service.public_status()['error_code']=='region_unavailable' and service.stop_reason


def test_groq_cannot_send_credentials_to_a_leftover_gemini_endpoint():
    service=FeedbackService(True,'fixture-only','https://generativelanguage.googleapis.com/v1beta/openai/',
        'openai/gpt-oss-20b',4,provider='groq')
    assert service.availability() and 'disagree' in service.availability()
    assert service.calls==0


def test_groq_gpt_oss_rejects_leftover_gemini_reasoning_settings():
    service=FeedbackService(True,'fixture-only','https://api.groq.com/openai/v1','openai/gpt-oss-20b',4,
        provider='groq',reasoning='none')
    assert service.availability() and 'reasoning' in service.availability().lower()
    assert service.calls==0


def test_groq_json_generation_400_does_not_permanently_disable_assessment(monkeypatch):
    service=client('groq','openai/gpt-oss-20b')
    attempts=fail_with(service,monkeypatch,400,{'error':{'code':'json_validate_failed',
        'message':'Failed to generate JSON. Please adjust your prompt.'}})
    assert service.public_status()['error_code']=='invalid_completion'
    assert not service.stop_reason and service.availability() is None
    assert len(attempts)==1  # No automatic retry or quota spend.
    assert 'unreadable' in service.user_message()


def test_unknown_bad_request_is_explained_without_guessing_a_bad_key(monkeypatch):
    service=client('groq','openai/gpt-oss-20b')
    fail_with(service,monkeypatch,400,{'error':{'message':'Unsupported parameter'}})
    assert service.stop_reason
    message=service.user_message()
    assert 'settings' in message and 'key' not in message
