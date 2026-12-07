"""Explicit opt-in: ONE real assessment, no probe, retries or credential output."""
from pathlib import Path
import json
import os
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'backend'))
from feedback import FeedbackService

def main():
    service=FeedbackService(True,os.environ.get('OPENAI_API_KEY',''),
        os.environ.get('OPENAI_BASE_URL','https://api.groq.com/openai/v1'),
        os.environ.get('OPENAI_MODEL','openai/gpt-oss-20b'),max_requests=1,provider='groq')
    if service.provider!='groq' or service.availability():
        print('No request sent: '+str(service.availability()));return 2
    result=service.evaluate({'question':'How does a mutex protect a shared invariant, and what are its trade-offs?'},
        'Java','Medium','I hold the same mutex across the complete read-modify-write operation so only one thread changes the shared invariant at a time. I release the lock in finally, use a consistent lock order to avoid deadlock, and measure contention because waiting reduces concurrency.',None,False)
    report={'provider':'Groq','calls':service.calls,'max_requests':1,'status':result['status'],
        'score':result['score'],'message':result['message'],
        'error_code':service.last_error['code'] if service.last_error else None,
        'automatic_retries':0,'credential_displayed_or_saved':False}
    (BASE/'reports'/'live-groq-recovery.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report));return 0 if result['status']=='evaluated' else 1

if __name__=='__main__':raise SystemExit(main())
