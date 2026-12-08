"""Delivery regressions: unreliable references never enter a practice plan."""
from types import SimpleNamespace
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import pytest
from adapter import Adapter
from questions import QuestionSelector
from feedback import validate_assessment
from test_feedback import assessment
from test_interview_flow import flow, adapter, start, answer


def test_obvious_reference_templates_are_excluded_from_interviews():
    adapter=Adapter();selector=QuestionSelector(adapter)
    bad=next(i for i,r in enumerate(adapter.rows) if r['question']=='What is Function binding ?')
    assert bad not in selector.catalog('JavaScript')[0]


def test_every_selected_reference_is_from_the_exact_same_row():
    adapter=Adapter();selector=QuestionSelector(adapter)
    for subject in ('Java','Python','SQL & Databases','Machine Learning','Data Science'):
        for item in selector.select(subject,'Mixed',3):
            row=adapter.rows[item['dataset_id']]
            assert (item['question'],item['reference'],item['difficulty'])==(row['question'],row['answer'],row['difficulty'])


@pytest.mark.parametrize('extra',['improved_answer','follow_up'])
def test_bad_optional_study_material_does_not_discard_valid_core_assessment(extra):
    value=assessment()
    value[extra]='invalid optional value'
    value['follow_up']=None if extra=='improved_answer' else value['follow_up']
    result=validate_assessment(value,'I use composition to reuse behavior.')
    assert result['status']=='evaluated' and result['score']==75
    assert result[extra] is None
    assert result['study_notice']


def test_authorization_error_is_readable_and_does_not_expose_server_details(flow):
    client,provider,_=flow;provider.mode='auth'
    run=answer(client,start(client),0)
    message=run['answers'][0]['evaluation']['message']
    assert 'verify access' in message
    assert not any(term in message for term in ('HTTP','OPENAI_','Traceback','api.groq.com'))
    assert run['ai_status']['available'] is False


def test_review_holds_and_no_valid_pool_are_reported_honestly():
    adapter=Adapter();selector=QuestionSelector(adapter)
    assert selector.catalog('System Design')[0]==[]
    assert not any(adapter.rows[i]['difficulty']=='Hard' for i in selector.catalog('Java')[0])
    with pytest.raises(ValueError,match='Choose fewer'):
        selector.select('System Design','Mixed',3)


def test_partial_assessment_must_include_gaps_and_specific_learning_actions():
    value=assessment();value['recommendations']=[]
    with pytest.raises(ValueError):validate_assessment(value,'I use composition to reuse behavior.')
