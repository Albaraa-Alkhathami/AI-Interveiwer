"""End-to-end real HTTP app -> local scripted provider -> final report.

These prove wiring/failure semantics, NOT real model grading accuracy.
"""
from pathlib import Path
import sys
import threading
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from adapter import Adapter
from feedback import FeedbackService
from server import Server
from fake_provider import Provider
from test_api import Client


@pytest.fixture(scope='module')
def adapter():
    return Adapter()


@pytest.fixture(params=['openai','gemini','groq'])
def flow(adapter,request):
    provider=Provider()
    threading.Thread(target=provider.serve_forever,daemon=True).start()
    feedback=FeedbackService(enabled=True,key='fixture-token-not-a-credential',
        base_url=f'http://127.0.0.1:{provider.server_port}/v1',
        model={'gemini':'gemini-2.5-flash','groq':'openai/gpt-oss-20b','openai':'test-provider'}[request.param],
        max_requests=8,provider=request.param)
    app=Server(0,adapter,feedback=feedback)
    threading.Thread(target=app.serve_forever,daemon=True).start()
    client=Client(app);client.bootstrap()
    yield client,provider,feedback
    app.shutdown();app.server_close();provider.shutdown();provider.server_close()


def start(client,ai=True):
    status,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':1,'ai':ai})
    assert status==200
    return run


def answer(client,run,index):
    status,updated,_=client.request('/api/answer',{'run_id':run['id'],'index':index,
        'answer':'I use a mutex to protect shared state between threads and check lock contention before choosing synchronization.'})
    assert status==200
    return updated


def test_full_ai_interview_with_followup_and_report(flow):
    client,provider,_=flow
    run=start(client)
    assert client.request('/api/finish',{'run_id':run['id']})[0]==409
    run=answer(client,run,0)
    assert run['answers'][0]['nlp']['word_count']>0
    assert run['answers'][0]['evaluation']['score']==75
    assert len(run['questions'])==2 and run['questions'][1]['kind']=='follow_up'
    assert client.request('/api/finish',{'run_id':run['id']})[0]==409
    run=answer(client,run,1)
    assert len(run['questions'])==2  # Follow-ups never recurse.
    assert run['answers'][1]['reference'] is None
    status,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert status==200 and finished['finished']
    report=finished['report']
    assert report['score']==75 and report['coverage']=='2/2'
    assert report['provider_name']==client.server.interviews.feedback.provider_name
    assert report['recommendations'] and report['strengths'] and report['gaps']
    assert report['topics'][0]['evaluated']==2
    assert provider.calls==2
    assert client.request('/api/finish',{'run_id':run['id']})[1]['report']==report
    assert provider.calls==2  # Finishing/reloading cannot trigger extra provider calls.


@pytest.mark.parametrize('mode',['daily','auth','empty','invalid'])
def test_provider_failure_preserves_answer_and_never_fakes_score(flow,mode):
    client,provider,_=flow;provider.mode=mode
    run=answer(client,start(client),0)
    evaluation=run['answers'][0]['evaluation']
    assert evaluation['status']=='error' and evaluation['score'] is None and evaluation['message']
    status,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert status==200 and finished['report']['score'] is None
    assert finished['report']['coverage']=='0/1' and provider.calls==1


def test_daily_limit_stops_subsequent_requests(flow):
    client,provider,feedback=flow;provider.mode='daily'
    run=answer(client,start(client),0)
    assert feedback.stop_reason and provider.calls==1
    result=feedback.evaluate({'question':'q'},'Java','Easy','an answer',None,False)
    assert result['score'] is None and provider.calls==1
    assert client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':1,'ai':True})[0]==400


def test_no_key_local_flow_has_nlp_and_honest_ungraded_report(flow):
    client,provider,_=flow
    run=answer(client,start(client,ai=False),0)
    _,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert finished['report']['status']=='ungraded' and finished['report']['score'] is None
    assert finished['answers'][0]['nlp']['word_count']>0 and provider.calls==0


def test_partial_report_discloses_denominator(flow):
    client,provider,_=flow
    run=answer(client,start(client),0)
    provider.mode='empty'
    run=answer(client,run,1)
    _,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert finished['report']['status']=='partial'
    assert finished['report']['coverage']=='1/2' and finished['report']['score'] is None
    assert finished['answers'][0]['evaluation']['score']==75


def test_budget_is_counted_even_when_provider_fails(flow):
    client,provider,feedback=flow;feedback.max_requests=1;provider.mode='empty'
    answer(client,start(client),0)
    assert feedback.calls==1 and provider.calls==1
    assert feedback.availability() is not None


def test_low_confidence_neither_scored_nor_used_for_followup(flow):
    client,provider,_=flow;provider.mode='low'
    run=answer(client,start(client),0)
    assert len(run['questions'])==1
    assert run['answers'][0]['evaluation']['status']=='needs_review'
    assert run['answers'][0]['evaluation']['score'] is None


def test_ai_question_generation_is_real_http_and_idempotent(flow):
    client,provider,_=flow
    status,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Mixed','count':1,'ai':True,'source':'ai'})
    assert status==200 and provider.calls==1
    assert run['questions'][0]['source']=='ai'
    request=provider.payloads[0]
    assert request['subject']=='Java' and request['used_questions'] and request['difficulty'] in ('Easy','Medium','Hard')
    assert client.request('/api/question',{'run_id':run['id'],'index':0})[0]==200 and provider.calls==1
    run=answer(client,run,0)
    assert run['answers'][0]['evaluation']['improved_answer']
    assert run['questions'][1]['evidence'] in run['answers'][0]['answer']
    assert client.request('/api/skip',{'run_id':run['id'],'index':1})[0]==200
    _,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert finished['report']['skipped']==1 and finished['report']['coverage']=='1/1'
    assert provider.calls==2


@pytest.mark.parametrize('mode',['offtopic','duplicate'])
def test_invalid_generated_question_has_explicit_dataset_fallback(flow,mode):
    client,provider,_=flow;provider.mode=mode
    status,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':1,'source':'ai'})
    assert status==200 and provider.calls==1
    assert run['questions'][0]['source']=='dataset_fallback'
    assert 'failed' in run['questions'][0]['source_message']


def test_at_most_one_followup_and_skip_cannot_skip_main_question(flow):
    client,provider,_=flow
    _,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Mixed','count':2,'ai':True})
    assert client.request('/api/skip',{'run_id':run['id'],'index':0})[0]==400
    run=answer(client,run,0)
    run=answer(client,run,1)
    run=answer(client,run,2)
    assert run['follow_up_count']==1 and len(run['questions'])==3
    assert provider.calls==3
    assert provider.payloads[1]['parent_context']['answer']==run['answers'][0]['answer']
    assert provider.payloads[2]['allow_follow_up'] is False


def test_daily_stop_is_shared_by_generation_and_assessment(flow):
    client,provider,feedback=flow;provider.mode='daily'
    _,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':1,'source':'ai'})
    assert provider.calls==1 and run['questions'][0]['source']=='dataset_fallback'
    assert feedback.stop_reason
    value,error=feedback.complete('test',{'task':'question_generation'})
    assert value is None and error and provider.calls==1


def test_whole_ai_interview_finishes_locally_after_daily_quota(flow):
    client,provider,_=flow
    provider.mode='daily'
    status,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':2,'source':'ai','ai':True})
    assert status==200 and run['questions'][0]['source']=='dataset_fallback'
    run=answer(client,run,0)
    status,run,_=client.request('/api/question',{'run_id':run['id'],'index':1})
    assert status==200 and run['questions'][1]['source']=='dataset_fallback'
    run=answer(client,run,1)
    status,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert status==200 and finished['report']['answered']==2
    assert finished['report']['score'] is None and finished['report']['coverage']=='0/2'
    assert provider.calls==1


def test_provider_concept_judgment_is_not_replaced_by_word_overlap(flow):
    """Preserve two deliberately different provider judgments on near-identical wording.

    This proves application wiring, not the real model's semantic accuracy.
    """
    client,provider,_=flow
    provider.assessment_scores=[4,0]
    _,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Easy','count':2,'ai':True})
    answers=['A mutex protects shared state between threads.', 'A mutex does not protect shared state between threads.']
    for index,text in enumerate(answers):
        status,run,_=client.request('/api/answer',{'run_id':run['id'],'index':index,'answer':text})
        assert status==200
    _,finished,_=client.request('/api/finish',{'run_id':run['id']})
    assert [a['evaluation']['score'] for a in finished['answers']]==[100,0]
    assert finished['report']['score']==50 and finished['report']['coverage']=='2/2'
    assert provider.calls==2
