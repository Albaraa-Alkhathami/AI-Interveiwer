"""Explicit live Gemini acceptance server: one small probe, four calls total max.

Not imported by production/pytest. Credentials stay in environment/memory. There
is no model/provider fallback and no retry after a failed probe.
"""
from pathlib import Path
import argparse
import json
import sys
import threading

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'backend'))
from adapter import Adapter
from server import Server
from feedback import FeedbackService
from questions import english_text


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8767)
    args=parser.parse_args()
    service=FeedbackService.from_environment()
    if service.provider!='gemini' or service.availability():
        print('Live Gemini test not started: configure the Gemini endpoint, selected model, environment key and enable flag. No request sent.',flush=True)
        return 2
    service.max_requests=min(service.max_requests,4)
    value,error=service.complete(
        'Return JSON only: {"question":"one short English Java interview question about mutexes"}. Do not include an answer.',
        {'task':'connection_check','subject':'Java','difficulty':'Easy'},max_tokens=256)
    success=not error and isinstance(value,dict) and english_text(value.get('question')) and 15<=len(value['question'])<=700
    if not success and not service.stop_reason:
        service.stop_reason=error or 'The single live probe returned an invalid question; further live calls are stopped for this test.'
    report={'provider':'Gemini','model':service.model,'probe_succeeded':bool(success),
        'probe_requests':service.calls,'maximum_calls_including_browser':service.max_requests,
        'probe_error':error,'error_code':service.last_error['code'] if service.last_error else None,
        'http_status':service.last_error['http_status'] if service.last_error else None,
        'key_displayed_or_saved':False,'automatic_retries':0}
    target=BASE/'reports'/'live-gemini-acceptance.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Live Gemini probe: '+('succeeded' if success else 'failed/stopped')+f'; calls={service.calls}/{service.max_requests}.',flush=True)
    if error:print('Safe diagnostic: '+error,flush=True)
    adapter=Adapter()
    app=Server(args.port,adapter,feedback=service)
    threading.Thread(target=adapter.prepare,daemon=True).start()
    print(f'Bounded live acceptance application: http://127.0.0.1:{args.port}',flush=True)
    try:app.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        app.server_close()
        report['final_calls']=service.calls
        report['final_error_code']=service.last_error['code'] if service.last_error else None
        target.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0


if __name__=='__main__':raise SystemExit(main())
