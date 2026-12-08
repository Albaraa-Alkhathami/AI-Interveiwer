"""TEST ONLY: loopback HTTP fixture, never imported by production code.

Scores are intentionally scripted, not evidence of real AI grading quality.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from fixture_data import IMPROVED


class Provider(ThreadingHTTPServer):
    daemon_threads=True

    def __init__(self, port=0):
        super().__init__(('127.0.0.1',port), Handler)
        self.mode='valid'
        self.calls=0
        self.payloads=[]
        self.assessment_scores=[]


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        self.server.calls+=1
        size=int(self.headers.get('Content-Length','0'))
        payload=json.loads(self.rfile.read(size))
        if self.server.mode=='daily':
            self.send_response(429); self.end_headers(); self.wfile.write(b'tokens per day exhausted'); return
        if self.server.mode=='auth':
            self.send_response(401); self.end_headers(); return
        user=json.loads(payload['messages'][1]['content'])
        self.server.payloads.append(user)
        if user.get('task')=='question_generation':
            words=user['topic_keywords'][:3]
            templates=[
                'Explain how {terms} affect a Java component and describe a concrete debugging approach when its behavior changes under load.',
                'You are reviewing Java code that uses {terms}. Which implementation trade-offs would you examine before accepting the design?',
                'Design a small Java example to investigate {terms}. What would you observe to determine whether the implementation is correct?',
                'Compare alternative Java approaches involving {terms}, and explain how you would verify their behavior without relying on assumptions.',
                'A Java service has an intermittent issue related to {terms}. Describe the evidence you would collect and the next debugging step.'
            ]
            number=sum(p.get('task')=='question_generation' for p in self.server.payloads)-1
            text=templates[number%len(templates)].format(terms=', '.join(words))
            if self.server.mode=='offtopic':text='How do plants carry out photosynthesis and absorb sunlight in a forest?'
            if self.server.mode=='duplicate':text=user['used_questions'][0]
            result={'subject':user['subject'],'difficulty':user['difficulty'],'topic':user['required_topic'],'question':text}
            raw=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps(result)}}]}).encode()
            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw);return
        answer=user['answer']
        result={'topic':'Test topic: reasoning', 'confidence':'high',
            'criteria':{name:{'score':3,'reason':'TEST FIXTURE: partial explanation; not real model assessment.',
                             'evidence':answer[:20]} for name in ('correctness','reasoning','coverage')},
            'strengths':['TEST FIXTURE: described a mechanism.'],
            'gaps':['TEST FIXTURE: explain a trade-off.'],
            'recommendations':['TEST FIXTURE: compare two approaches with an example.'],
            'improved_answer':IMPROVED,
            'follow_up':{'question':'How would you detect a deadlock when using a mutex to protect shared state?', 'focus':'mutex','evidence':'mutex to protect shared state'} if user['allow_follow_up'] else None}
        if self.server.assessment_scores:
            score=self.server.assessment_scores.pop(0)
            for criterion in result['criteria'].values():criterion['score']=score
            explanation={4:'TEST FIXTURE: technically correct and sufficiently explained.',
                         2:'TEST FIXTURE: partial answer; the mechanism needs explanation.',
                         0:'TEST FIXTURE: incorrect claim about the mechanism.'}.get(score,'TEST FIXTURE: review the reasoning.')
            for criterion in result['criteria'].values():criterion['reason']=explanation
            result['strengths']=['TEST FIXTURE: identifies the synchronization mechanism.'] if score else []
            result['gaps']=[] if score==4 else ['TEST FIXTURE: explain mutual exclusion and the shared invariant.']
            result['recommendations']=[] if score==4 else ['TEST FIXTURE: trace two threads entering a critical section with and without the same mutex.']
            result['follow_up']=None
        if self.server.mode=='low': result['confidence']='low'
        if self.server.mode=='invalid': result['criteria']['coverage']['evidence']='invented evidence NOT IN ANSWER'
        content='' if self.server.mode=='empty' else json.dumps(result)
        response={'choices':[{'finish_reason':'stop','message':{'content':content}}]}
        raw=json.dumps(response).encode()
        self.send_response(200); self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)


if __name__=='__main__':
    server=Provider(8877)
    print('TEST ONLY provider on http://127.0.0.1:8877/v1',flush=True)
    server.serve_forever()
