"""Read-only presentation review inventory. No API, no source dataset edits."""
from pathlib import Path
import csv
import json
import random
import sys
from collections import Counter

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'backend'))
from adapter import Adapter
from questions import QuestionSelector
from reference_quality import question_key

FEATURED=('Java','Python','JavaScript','SQL & Databases','Machine Learning','Cybersecurity','System Design','Data Science')

def main():
    adapter=Adapter();selector=QuestionSelector(adapter);rng=random.Random(9)
    subjects=[];samples=[]
    for subject,_ in adapter.subjects:
        ids,_=selector.catalog(subject)
        subjects.append({'subject':subject,'eligible':len(ids),
            'levels':dict(Counter(adapter.rows[i]['difficulty'] for i in ids))})
        # These are review candidates, not assertions of factual correctness.
        if subject in FEATURED:
            for difficulty in ('Easy','Medium','Hard'):
                pool=[i for i in ids if adapter.rows[i]['difficulty']==difficulty]
                if pool:
                    i=rng.choice(pool);row=adapter.rows[i]
                    samples.append({'dataset_id':i,'question_sha1':question_key(row['question']),
                        **{k:row[k] for k in ('subject','difficulty','question','answer')},
                        'review_status':'requires human technical review'})
    target=BASE/'reports'/'practice-pool-review.json'
    report={'quarantined_rows':len(adapter.excluded_ids),'source_rows':len(adapter.rows),
        'policy':'Repeated references, obvious generic templates and explicit manual holds are excluded, not repaired. Passing the screen is not correctness certification.',
        'subjects':subjects,'sample':samples}
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    quarantine=BASE/'cache'/'reference-quarantine.csv';quarantine.parent.mkdir(exist_ok=True)
    with quarantine.open('w',newline='',encoding='utf-8') as handle:
        writer=csv.DictWriter(handle,fieldnames=['question_sha1','subject','difficulty','question','reason']);writer.writeheader()
        for i,reasons in adapter.excluded_ids.items():
            row=adapter.rows[i]
            writer.writerow({'question_sha1':question_key(row['question']),**{k:row[k] for k in ('subject','difficulty','question')},'reason':' '.join(reasons)})
    print(json.dumps({'quarantined':len(adapter.excluded_ids),'sample_rows':len(samples),'featured':
        [s for s in subjects if s['subject'] in FEATURED]}))

if __name__=='__main__':main()
