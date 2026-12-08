"""One explicitly requested small completion; no key display or credential files."""
from questions import english_text


def check_ai(service,announce=print):
    announce(f'Provider profile: {service.provider_name}')
    flags={'OPENAI_API_KEY':bool(service.key),'OPENAI_BASE_URL':bool(service.base_url),
           'OPENAI_MODEL':bool(service.model),'INTERVIEW_AI_ENABLED':service.enabled}
    for name,present in flags.items():announce(f'{name}: '+('present/enabled' if present else 'missing/disabled'))
    error=service.availability()
    if error:
        announce('No provider request was sent. '+error)
        announce('Set all three OPENAI_* variables and INTERVIEW_AI_ENABLED=1 in the same terminal that starts the server.')
        return 2
    service.max_requests=min(service.max_requests,1)
    value,error=service.complete(
        'Return only JSON with one field question containing one concise English Java technical interview question about thread synchronization. Do not include an answer.',
        {'task':'connection_check','subject':'Java','difficulty':'Easy'},max_tokens=256)
    if error:
        announce(f'{service.provider_name} check failed: '+error+' No retry was made.')
        return 1
    if not isinstance(value,dict) or not english_text(value.get('question')) or not 15<=len(value['question'])<=700:
        announce(f'{service.provider_name} check failed: the response did not contain a valid English question. No retry was made.')
        return 1
    announce(f'{service.provider_name} check passed: one small completion returned a valid question. No key or provider response was printed.')
    announce('This confirms this completion only, not remaining daily quota, sustained headroom or grading quality.')
    return 0
