from pathlib import Path
from types import SimpleNamespace
import random
import sys
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from questions import QuestionSelector, similar_question, validate_generated_question


def rows():
    return [dict(subject='Java',difficulty=d,question=q,answer='A repeated generic reference.') for d,q in [
        ('Easy','How does a mutex protect shared state between threads?'),
        ('Easy','HOW does a mutex protect shared state between threads ?'),
        ('Medium','How would you query a database with a prepared statement?'),
        ('Hard','How would you investigate heap allocation and garbage collection under load?'),
        ('Easy','Explain inheritance and interfaces when designing a reusable Java component.'),
        ('Medium','How do you test a component with mocks and dependency injection?'),
        ('Hard','How would you validate authentication tokens and enforce authorization?')]]


def test_balanced_selection_has_distinct_questions_difficulties_and_topics():
    selector=QuestionSelector(SimpleNamespace(rows=rows(),vectors=None),rng=random.Random(7))
    selected=selector.select('Java','Mixed',5)
    assert len(selected)==5
    assert {q['difficulty'] for q in selected}=={'Easy','Medium','Hard'}
    assert len({q['topic'] for q in selected})>=3
    assert not any(similar_question(a['question'],b['question']) for i,a in enumerate(selected) for b in selected[i+1:])
    assert all(q['reference_warning'] and q['reference_shared'] for q in selected)


def test_fixed_difficulty_is_respected():
    selected=QuestionSelector(SimpleNamespace(rows=rows(),vectors=None)).select('Java','Easy',2)
    assert all(q['difficulty']=='Easy' for q in selected)


def test_near_duplicate_normalization_and_rejection():
    assert similar_question(rows()[0]['question'],rows()[1]['question'])
    assert not similar_question(rows()[0]['question'],rows()[2]['question'])


def test_generated_question_rejects_wrong_domain_or_duplicate():
    selector=QuestionSelector(SimpleNamespace(rows=rows(),vectors=None))
    slot=selector.select('Java','Easy',1)[0]
    with pytest.raises(ValueError):
        validate_generated_question({'subject':'Biology','difficulty':slot['difficulty'],'topic':slot['topic'],
            'question':'How does photosynthesis produce glucose in green plants?'},slot,'Java',[],selector)
    with pytest.raises(ValueError):
        validate_generated_question({'subject':'Java','difficulty':slot['difficulty'],'topic':slot['topic'],
            'question':slot['question']},slot,'Java',[slot['question']],selector)


def test_vector_guard_rejects_a_semantic_duplicate_without_shared_words():
    import numpy as np
    data=rows()[:3]
    data[1]['question']='Explain synchronized access when concurrent workers update a shared resource.'
    selector=QuestionSelector(SimpleNamespace(rows=data,vectors=np.array([[1.,0.],[1.,0.],[0.,1.]])))
    assert selector.near(selector.item(0),[selector.item(1)])


def test_no_padding_with_repeated_questions_when_pool_is_small():
    selector=QuestionSelector(SimpleNamespace(rows=rows()[:2],vectors=None))
    with pytest.raises(ValueError,match='sufficiently different'):
        selector.select('Java','Easy',2)


def test_false_in_scope_claim_is_not_enough_for_generated_question():
    selector=QuestionSelector(SimpleNamespace(rows=rows(),vectors=None))
    slot=selector.select('Java','Easy',1)[0]
    with pytest.raises(ValueError,match='grounding'):
        validate_generated_question({'subject':'Java','difficulty':slot['difficulty'],'topic':slot['topic'],
            'question':'How do plants use photosynthesis to produce glucose from sunlight?'},slot,'Java',[],selector)


def test_programming_interview_excludes_mislabelled_generic_management_rows():
    data=rows()+[{'subject':'Java','difficulty':'Medium','answer':'A generic answer.',
        'question':'You are responsible for coordinating external vendors and partners. How would you maintain effective partnerships with stakeholders?'}]
    selector=QuestionSelector(SimpleNamespace(rows=data,vectors=None))
    ids,_=selector.catalog('Java')
    assert len(data)-1 not in ids
    data[-1]['question']='Your Java team is coordinating external vendors and partners. How would you maintain partnerships with stakeholders?'
    prefixed=QuestionSelector(SimpleNamespace(rows=data,vectors=None))
    assert len(data)-1 not in prefixed.catalog('Java')[0]
    assert selector.select('Java','Medium',2)
