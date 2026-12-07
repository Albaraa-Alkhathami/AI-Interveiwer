"""Conservative practice quarantine; never rewrites or grades the source corpus."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from questions import english_text

def question_key(text):
    return hashlib.sha1(text.encode('utf-8')).hexdigest()

# Manually inspected sample findings. A hold is not a corrected reference.
REVIEW_HOLDS={
    "What is the purpose of the 'finalize()' method in Java?":
        'Outdated finalization guidance; cleanup is not guaranteed and needs a modern resource-management explanation.',
    "Build a decision tree model on the 'Iris' dataset where the dependent variable is 'Species' and all other columns are independent variables, and find the accuracy of the model.":
        'Reference uses invalid complement indexing and does not compute accuracy as requested.',
}
TEMPLATES=(
    'can be understood as a core concept',
    'helps address common challenges in',
    'a good answer should address the requirements',
    'first i would separate what is actually required from what is assumed',
    'the main advantages include improved maintainability, clearer organization',
    'i would begin by clarifying the requirements, expected workload, constraints, and success metrics',
)

def screen_references(rows):
    reviews=json.loads((Path(__file__).resolve().parents[1]/'reviewed_references.json').read_text(encoding='utf-8'))
    holds={r['question_sha1']:r['reason'] for r in reviews if r['disposition']=='hold'}
    keys=[' '.join(row['answer'].split()).casefold() for row in rows]
    frequencies=Counter(keys);excluded={}
    for i,(row,key) in enumerate(zip(rows,keys)):
        reasons=[]
        if not english_text(row['answer']):reasons.append('Reference is not usable English study material.')
        if frequencies[key]>1:reasons.append('Reference reused across different questions; requires individual review.')
        if any(phrase in key for phrase in TEMPLATES):reasons.append('Generic template does not explain the requested mechanism.')
        if row['question'] in REVIEW_HOLDS:reasons.append(REVIEW_HOLDS[row['question']])
        if question_key(row['question']) in holds:reasons.append(holds[question_key(row['question'])])
        if reasons:excluded[i]=reasons
    return excluded
