"""Small OpenAI-compatible provider policies; no credentials or automatic retries."""
import json
import math
import re
from urllib.parse import urlsplit

NAMES={'gemini':'Gemini','groq':'Groq','openai':'OpenAI-compatible AI'}


def provider_for(base_url,explicit='auto'):
    if explicit!='auto':
        if explicit not in NAMES:raise ValueError('OPENAI_PROVIDER must be auto, gemini, groq or openai.')
        return explicit
    try:host=urlsplit(base_url).hostname
    except ValueError:host=None
    return 'gemini' if host=='generativelanguage.googleapis.com' else 'groq' if host=='api.groq.com' else 'openai'


def payload_options(provider,model,limit,reasoning=None):
    result={'max_completion_tokens' if provider=='gemini' else 'max_tokens':limit}
    effort=reasoning
    name=model.casefold()
    if effort is None:
        if provider=='gemini':
            if name.startswith('gemini-2.5-flash'):effort='none'
            elif name.startswith(('gemini-3','gemini-4')):effort='minimal' if name.startswith('gemini-3') and 'flash' in name else 'low'
            elif name.startswith('gemini-2.5-pro'):effort='low'
        elif 'gpt-oss' in name:effort='low'
    if effort is not None:result['reasoning_effort']=effort
    return result


def provider_error(http_status,raw,retry_after=None):
    """Only fixed safe templates escape this function, never the provider body."""
    text=raw.decode('utf-8','ignore').casefold()
    delay=None
    try:
        if retry_after is not None:delay=float(retry_after)
    except (ValueError,TypeError):pass
    hints=re.findall(r'(?:retrydelay["\s:]+|try again in |retry in )([0-9.]+)\s*s',text)
    if hints:
        try:delay=max(float(hints[0]),delay or 0)
        except ValueError:pass
    if delay is None or not math.isfinite(delay):delay=60
    delay=max(1,min(math.ceil(delay),3600))
    def result(code,message,stop=False,cooldown=0):
        return {'code':code,'message':message,'stop':stop,'cooldown':cooldown,'http_status':http_status}
    if http_status==400 and any(x in text for x in ('api_key_invalid','api_key_not_found','api key not found','api key not valid','invalid api key','api key expired','api_key_expired')):
        return result('authorization','The provider rejected the environment API key as invalid or expired (HTTP 400). Enter a valid key for this provider in the server terminal. Further AI calls are stopped.',True)
    if http_status==400 and any(x in text for x in ('location is not supported','unsupported location','not available in your country','unsupported country')):
        return result('region_unavailable','The provider does not support this execution location/API plan. No billing change, retry or further AI call will be made automatically.',True)
    if http_status==400 and any(x in text for x in ('json_validate_failed','failed to generate json','failed to validate json')):
        return result('invalid_completion','The provider could not produce a valid structured assessment. The answer is saved without a score. A manual retry may be made within the remaining allowance; no automatic retry was sent.')
    if http_status==429:
        zero=bool(re.search(r'limit\s*:\s*0\b|"quotavalue"\s*:\s*"?0(?:"|\s|[,}])',text))
        if zero:
            return result('quota_unavailable','No free-tier/project quota is available for the configured model. Check the selected model and plan. No automatic paid fallback or further AI calls will be made.',True)
        if any(x in text for x in ('per day','per_day','perday','requestsperday','tokensperday','rpd','tpd','tokens per d')):
            return result('daily_quota','Daily AI quota exhausted. STOP: no retries or further AI calls in this server process.',True)
        return result('rate_limit',f'The provider rate limit/quota was reached. AI calls are paused for {delay} seconds; no automatic retry will be made.',cooldown=delay)
    if http_status in (401,403):
        return result('authorization',f'AI authentication/authorization failed (HTTP {http_status}). Check the environment credential, API/project permissions and selected model. Further AI calls are stopped.',True)
    if http_status==404 or (http_status==400 and any(x in text for x in ('model is not','model not','model unavailable','model is unavailable'))):
        return result('model_unavailable','The configured model or OpenAI-compatible endpoint is unavailable for this API/project. Verify OPENAI_MODEL and OPENAI_BASE_URL. Further AI calls are stopped.',True)
    if http_status==402:
        return result('quota_unavailable','The provider requires billing/available credit. No plan change, paid fallback or further AI call will be made automatically.',True)
    if http_status==400:
        return result('invalid_request','The provider rejected the configured model/request parameters (HTTP 400). Check endpoint, model and compatibility settings. Further calls are stopped; no retry was made.',True)
    return result('provider_unavailable',f'The AI provider is temporarily unavailable (HTTP {http_status}). No automatic retry was made.',cooldown=delay)
