"""No live provider calls: structured assessment contracts and local NLP."""
import json
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from feedback import FeedbackService, validate_assessment
from nlp import analyze_answer
from fixture_data import IMPROVED


def assessment(answer='I use composition to reuse behavior.'):
    return {'topic':'Object composition', 'confidence':'high',
            'criteria':{name:{'score':3,'reason':'Explains the mechanism but omits a trade-off.',
                              'evidence':answer[:10]} for name in ('correctness','reasoning','coverage')},
            'strengths':['Explains composition.'], 'gaps':['Explain the coupling trade-off.'],
            'recommendations':['Contrast composition and inheritance with an example.'],
            'improved_answer':IMPROVED,
            'follow_up':{'question':'How would you reduce coupling with composition?', 'focus':'composition','evidence':'composition'}}


def test_reasoned_rubric_not_text_similarity():
    answer='I use composition to reuse behavior.'
    result=validate_assessment(assessment(), answer)
    assert result['score']==75 and result['status']=='evaluated'
    assert result['criteria']['reasoning']['evidence'] in answer


@pytest.mark.parametrize('change', ['score','evidence','reason','strengths','confidence'])
def test_reject_invalid_assessment(change):
    value=assessment()
    if change=='score': value['criteria']['correctness']['score']=True
    elif change=='evidence': value['criteria']['coverage']['evidence']='fabricated quote'
    elif change=='reason': value['criteria']['reasoning']['reason']=''
    elif change=='strengths': value['strengths']='not a list'
    else: value['confidence']='certain'
    with pytest.raises(ValueError): validate_assessment(value,'I use composition to reuse behavior.')


def test_low_confidence_has_no_score():
    value=assessment(); value['confidence']='low'
    result=validate_assessment(value,'I use composition to reuse behavior.')
    assert result['score'] is None and result['status']=='needs_review'


def test_disabled_ai_never_calls_transport(monkeypatch):
    service=FeedbackService(enabled=False)
    monkeypatch.setattr(service, '_request', lambda _: pytest.fail('Unexpected API call'))
    result=service.evaluate({'question':'What is composition?'},'Java','Easy','An answer.',None,False)
    assert result['score'] is None and result['status']=='disabled'


def test_local_nlp_is_descriptive_not_grading():
    result=analyze_answer('I use locks. Then I check contention.', 'How do locks work?')
    assert result['word_count']==7 and 'locks' in result['shared_terms']
    assert 'score' not in result and 'correctness' not in result


@pytest.mark.parametrize('url',['https://[','http://127.0.0.1:invalid','https://name:password@example.org/v1'])
def test_invalid_configuration_never_breaks_local_practice(url):
    service=FeedbackService(enabled=True,key='fixture-token',base_url=url,model='test')
    assert service.availability() is not None


def test_public_ai_status_explains_disabled_service_in_english():
    status=FeedbackService(enabled=False).public_status()
    assert status['available'] is False and status['code']=='disabled'
    assert 'disabled' in status['message'] and 'message_ar' not in status


def test_public_ai_status_explains_missing_setup_without_exposing_values():
    status=FeedbackService(enabled=True).public_status()
    assert status['code']=='missing_config'
    assert 'OPENAI_API_KEY' not in status['message']
    assert 'incomplete' in status['message']


@pytest.mark.parametrize('bad',['missing','non_english','invented','short'])
def test_invalid_improved_answer_is_omitted_without_discarding_valid_analysis(bad):
    value=assessment()
    if bad=='missing':value.pop('improved_answer')
    elif bad=='non_english':value['improved_answer']='هذه إجابة ليست إنجليزية.'
    elif bad=='invented':value['improved_answer']=IMPROVED.replace('shared state','shared state at Google',1)
    else:value['improved_answer']='I use a mutex.'
    result=validate_assessment(value,'I use composition to reuse behavior.')
    assert result['improved_answer'] is None and result['score']==75
    assert result['study_notice']


def test_followup_needs_a_real_specific_excerpt():
    value=assessment();value['follow_up']['evidence']='invented point'
    result=validate_assessment(value,'I use composition to reuse behavior.')
    assert result['follow_up'] is None and result['score']==75
