"""Regressions for repeat sessions and recoverable, complete reports; no live quota."""
import random
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from types import SimpleNamespace
from questions import QuestionSelector
from interview import InterviewService
from test_selection import rows
from test_interview_flow import flow, adapter, start, answer


def test_mixed_single_question_does_not_always_mean_easy():
    selector=QuestionSelector(SimpleNamespace(rows=rows(),vectors=None),random.Random(4))
    levels={selector.select('Java','Mixed',1)[0]['difficulty'] for _ in range(18)}
    assert levels=={'Easy','Medium','Hard'}


def test_new_session_prefers_unseen_questions_from_full_pool():
    service=InterviewService(); session={}; corpus=SimpleNamespace(rows=rows(),vectors=None)
    corpus.selector=QuestionSelector(corpus,random.Random(5))
    runs=[]
    for _ in range(2):
        corpus.selector.rng.seed(5)  # Force the same random stream: history must break repeats.
        runs.append(service.create(session,corpus,'Java','Mixed',3))
    assert set(q['dataset_id'] for q in runs[0]['questions']).isdisjoint(q['dataset_id'] for q in runs[1]['questions'])


def test_twelve_real_corpus_interviews_are_varied_balanced_and_unique(adapter):
    from collections import Counter
    from questions import similar_question
    service=InterviewService();session={};sequences=[];seen=set()
    for _ in range(12):
        run=service.create(session,adapter,'Java','Mixed',5)
        selected=run['questions'];ids=tuple(q['dataset_id'] for q in selected)
        assert len(set(ids))==5
        # Scarce levels may reuse older questions to preserve the difficulty mix.
        # Never repeat an entire interview; abundant levels should use unseen rows.
        counts=Counter(q['difficulty'] for q in selected)
        available={adapter.rows[i]['difficulty'] for i in adapter.selector.catalog('Java')[0]}
        assert set(counts)==available and max(counts.values())-min(counts.values())<=1
        assert all(adapter.rows[i]['subject']=='Java' for i in ids)
        assert not any(similar_question(a['question'],b['question']) for i,a in enumerate(selected) for b in selected[i+1:])
        sequences.append(ids);seen.update(ids)
    assert len(set(sequences))==12 and len(seen)>30


def test_daily_stop_cannot_be_bypassed_by_retry_button(flow):
    client,provider,feedback=flow;provider.mode='daily'
    run=answer(client,start(client),0)
    assert feedback.stop_reason
    assert client.request('/api/retry-assessment',{'run_id':run['id'],'index':0})[0]==409
    assert provider.calls==1


def test_failed_assessment_can_be_retried_after_finish_without_losing_answer(flow):
    client,provider,_=flow; provider.mode='empty'
    run=answer(client,start(client),0)
    original=run['answers'][0]['answer']
    _,run,_=client.request('/api/finish',{'run_id':run['id']})
    assert run['report']['score'] is None
    provider.mode='valid';provider.assessment_scores=[4]
    status,run,_=client.request('/api/retry-assessment',{'run_id':run['id'],'index':0})
    assert status==200
    assert run['answers'][0]['answer']==original and len(run['questions'])==1
    assert run['report']['status']=='complete' and run['report']['score']==100
    assert provider.calls==2
    assert client.request('/api/retry-assessment',{'run_id':run['id'],'index':0})[0]==409
    assert provider.calls==2


def test_partial_report_has_no_overall_grade(flow):
    client,provider,_=flow;provider.assessment_scores=[4]
    _,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Mixed','count':2,'ai':True})
    run=answer(client,run,0);provider.mode='invalid';run=answer(client,run,1)
    _,run,_=client.request('/api/finish',{'run_id':run['id']})
    assert run['report']['score'] is None and run['report']['status']=='partial'


def test_three_answers_preserve_different_judgments_and_all_sections(flow):
    client,provider,_=flow;provider.assessment_scores=[4,2,0]
    _,run,_=client.request('/api/practice',{'subject':'Java','difficulty':'Mixed','count':3,'ai':True})
    texts=['I protect the complete shared invariant with a mutex and release it in finally.',
           'I use a lock.', 'A mutex makes every thread run simultaneously in the critical section.']
    for index,text in enumerate(texts):
        status,run,_=client.request('/api/answer',{'run_id':run['id'],'index':index,'answer':text})
        assert status==200
    _,run,_=client.request('/api/finish',{'run_id':run['id']})
    assert [a['evaluation']['score'] for a in run['answers']]==[100,50,0]
    assert 'technically correct' in run['answers'][0]['evaluation']['criteria']['correctness']['reason']
    assert 'partial answer' in run['answers'][1]['evaluation']['criteria']['correctness']['reason']
    assert 'incorrect claim' in run['answers'][2]['evaluation']['criteria']['correctness']['reason']
    assert run['report']['score']==50
    for field in ('strengths','gaps','recommendations','review_topics','method'):
        assert run['report'][field]
