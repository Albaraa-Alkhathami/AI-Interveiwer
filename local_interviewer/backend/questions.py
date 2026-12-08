"""Read-only, diversity-aware corpus selection and generated-question guards."""
from collections import Counter
from difflib import SequenceMatcher
import random
import re
import unicodedata

STOP=set('a an the i we you it is are be to of and or in on for with how what do does would explain describe difference between why when can use using java python javascript question'.split())
STOP.update('purpose different following working work works handle requires approach concept concepts method methods provide discuss example examples code component application service problem implementation implement'.split())
STOP.update('from by that this these those which who whose where there their its into as at than then should could have has had was were been being not also about such through during before after over under will must may might more most less least many much two one all any each another other same type types main important meaning'.split())
STOP.update('mechanism solution alternatives behavior issue ensure think first start clarify choose choosing consider considering'.split())
TOPICS={
    'Concurrency':{'thread','threads','mutex','lock','locks','concurrent','concurrency','deadlock','atomic','synchronization','threadlocalrandom','executor','executors','volatile','asynchronous','completablefuture'},
    'Memory and performance':{'memory','heap','garbage','allocation','performance','latency','cache','profiling'},
    'Collections and algorithms':{'array','arrays','list','hashmap','hashset','collection','collections','sorting','algorithm','tree','complexity','generics'},
    'Object-oriented design':{'inheritance','interface','interfaces','polymorphism','composition','encapsulation','abstraction'},
    'Data access':{'database','query','sql','transaction','transactions','index','jdbc','statement'},
    'Testing':{'test','testing','tests','mock','mocks','assertion','coverage','debugging'},
    'Security':{'authentication','authorization','tokens','token','security','encryption','password','vulnerability','certificate'},
    'Error handling':{'exception','exceptions','error','errors','retry','failure'},
    'Networking and APIs':{'network','http','api','apis','protocol','tcp','request','rest'},
    'Models and learning':{'model','training','learning','gradient','inference','neural','loss','embedding'},
    'Language fundamentals':{'class','classes','super','static','final','constructor','constructors','keyword','overloading','overriding','syntax','scope'},
}
PROGRAMMING_SUBJECTS={name.casefold() for name in (
    'Java','JavaScript','Python','C++','PHP','CUDA','Angular','React','Vue.js',
    'Front-end Development','Back-end Development','General Computer Science',
    'Object-Oriented Programming','Data Structures & Algorithms','Software Testing','System Design')}
TECHNICAL_WORDS=set().union(*TOPICS.values())|set('''
    jvm jdk jre compiler compilation runtime bytecode classloader classloading
    type types primitive primitives subclass superclass constructor constructors
    generic generics annotation annotations serialization deserialize deserialize
    cohesion coupling orthogonality delegation polymorphic diamond interfaces
    function functions variable variables closure closures lambda lambdas iterator
    iterable generator generators coroutine coroutines async await callback callbacks
    promise promises future futures servlet stream streams file files io nio
    randomaccessfile forkjoinpool striped64 semaphore concurrenthashmap synchronization
    arraylist linkedlist hashmap linkedhashmap hashset linkedhashset vector stack queue
    recursion pointer pointers reference references binary graph graphs traversal
    sql jdbc prepared database databases transaction http https websocket sockets tcp
    api apis rest microservices dependency dependencies framework frameworks component
    rendering render dom css html javascript python java php template templates
    debugging debug bug bugs implementation algorithm architecture scalability
    dtype tensor matrix gpu kernel kernels training neural loss gradient
'''.split())


def technical_programming_question(text):
    terms=set(tokens(text))
    if terms&(TECHNICAL_WORDS-{'java','python','javascript','php'}):return True
    # Code identifiers quoted in the original question also provide a concrete
    # programming anchor; generic business narratives contain neither.
    return bool(re.search(r"[`'](?:[A-Za-z_][A-Za-z0-9_+.<>]*(?:\(\))?)[`']",text))


def tokens(text):
    return re.findall(r'[a-z][a-z0-9+#]*',unicodedata.normalize('NFKC',text).casefold())


def normalized(text):
    return ' '.join(tokens(text))


def reference_key(text):
    return ' '.join(text.split()).casefold()


def english_text(text):
    return isinstance(text,str) and bool(re.search('[A-Za-z]',text)) and not re.search(r'[\u0600-\u06ff\u4e00-\u9fff\u0400-\u04ff]',text)


def similar_question(a,b):
    na,nb=normalized(a),normalized(b)
    if na==nb:return True
    if SequenceMatcher(None,na,nb).ratio()>=0.87:return True
    sa,sb=set(tokens(a))-STOP,set(tokens(b))-STOP
    return bool(sa and sb) and len(sa&sb)/len(sa|sb)>=0.72


class QuestionSelector:
    def __init__(self,adapter,rng=None):
        self.adapter=adapter
        self.rng=rng or random.SystemRandom()
        self.references=Counter(reference_key(r['answer']) for r in adapter.rows)
        self.cache={}
        self.text_vectors={}

    def catalog(self,subject):
        if subject not in self.cache:
            ids=[i for i,r in enumerate(self.adapter.rows) if r['subject'].casefold()==subject.casefold()
                 and i not in getattr(self.adapter,'excluded_ids',{})
                 and english_text(r['question']) and set(tokens(r['question']))-STOP
                 and (subject.casefold() not in PROGRAMMING_SUBJECTS or technical_programming_question(r['question']))]
            frequencies=Counter(w for i in ids for w in set(tokens(self.adapter.rows[i]['question']))-STOP)
            self.cache[subject]=(ids,frequencies)
        return self.cache[subject]

    def topic(self,text,subject):
        terms=set(tokens(text))-STOP
        label,score=max(((name,len(terms&words)) for name,words in TOPICS.items()),key=lambda x:x[1])
        if score:return label
        return 'General '+subject

    def item(self,i):
        row=self.adapter.rows[i]
        shared=self.references[reference_key(row['answer'])]>1
        generic=len(set(tokens(row['question']))&set(tokens(row['answer']))-STOP)<2
        return {'question':row['question'],'kind':'main','topic':self.topic(row['question'],row['subject']),
            'difficulty':row['difficulty'],'source':'dataset','dataset_id':i,
            'reference':row['answer'] if english_text(row['answer']) else None,'reference_shared':shared,
            'reference_warning':'Unverified dataset reference; may be incomplete or incorrect.'+
                (' This answer is shared by multiple questions.' if shared else '')+
                (' Limited question-specific wording was detected; review it critically.' if generic else '')+
                (' A non-English reference has been omitted.' if not english_text(row['answer']) else ''),
            'generation_status':'not_requested'}

    def near(self,candidate,selected):
        for other in selected:
            if similar_question(candidate['question'],other['question']):return True
            vectors=getattr(self.adapter,'vectors',None)
            i,j=candidate.get('dataset_id'),other.get('dataset_id')
            if vectors is not None and i is not None and j is not None:
                if float(vectors[i]@vectors[j])>=0.92:return True
        return False

    def select(self,subject,difficulty,count,recent=()):
        ids,_=self.catalog(subject)
        ids=[i for i in ids if difficulty=='Mixed' or self.adapter.rows[i]['difficulty']==difficulty]
        self.rng.shuffle(ids)
        remaining=[self.item(i) for i in ids]
        selected=[];topics=Counter()
        levels=[d for d in ('Easy','Medium','Hard') if any(q['difficulty']==d for q in remaining)]
        self.rng.shuffle(levels)
        last_seen={i:position for position,i in enumerate(recent)}
        for turn in range(count):
            target=levels[turn%len(levels)] if levels else None
            ordered=sorted(remaining,key=lambda q:(q['difficulty']!=target,last_seen.get(q['dataset_id'],-1),topics[q['topic']]))
            candidate=next((q for q in ordered if not self.near(q,selected)),None)
            if candidate is None:
                raise ValueError(f'Only {len(selected)} sufficiently different questions are available for this plan. Choose fewer questions or a different difficulty.')
            selected.append(candidate);topics[candidate['topic']]+=1;remaining.remove(candidate)
        self.rng.shuffle(selected)
        return selected

    def keywords(self,slot,subject):
        _,frequencies=self.catalog(subject)
        words=set(tokens(slot['question']))-STOP
        quoted=set()
        for phrase in re.findall(r"['`\"]([A-Za-z][A-Za-z0-9_+#. ]{0,50})['`\"]",slot['question']):
            quoted.update(set(tokens(phrase))-STOP)
        technical=words&TECHNICAL_WORDS
        anchors=quoted|technical
        return sorted(anchors or words,key=lambda w:(w not in TOPICS.get(slot['topic'],set()),frequencies[w],-len(w),w))[:12]

    def semantic_similar(self,text,subject,used):
        """Optional local BGE guard; never downloads a model or calls a provider."""
        embedder=getattr(self.adapter,'embedder',None)
        lock=getattr(self.adapter,'lock',None)
        if embedder is None or lock is None or not lock.acquire(blocking=False):return False
        try:
            ids,_=self.catalog(subject)
            by_text={normalized(self.adapter.rows[i]['question']):i for i in ids}
            def vector(question):
                key=(subject,question)
                i=by_text.get(normalized(question))
                vectors=getattr(self.adapter,'vectors',None)
                if i is not None and vectors is not None:return vectors[i]
                if key not in self.text_vectors:self.text_vectors[key]=embedder.encode_one(subject+'. '+question)
                return self.text_vectors[key]
            candidate=vector(text)
            return any(float(candidate@vector(question))>=0.92 for question in used)
        finally:lock.release()


def validate_generated_question(value,slot,subject,used,selector):
    if not isinstance(value,dict) or value.get('subject')!=subject or value.get('difficulty')!=slot['difficulty'] or value.get('topic')!=slot['topic']:
        raise ValueError('Generated question does not match the selected subject, difficulty or topic.')
    question=value.get('question')
    if not english_text(question) or not 35<=len(question.strip())<=700 or len(tokens(question))<7:
        raise ValueError('Generated question is empty, unclear or not English.')
    words=set(tokens(question))-STOP
    anchors=set(selector.keywords(slot,subject))
    if not words&anchors:
        raise ValueError('Generated question lacks grounding in the selected technical topic.')
    _,vocabulary=selector.catalog(subject)
    if len(words&set(vocabulary))<2:
        raise ValueError('Generated question is outside the selected specialty vocabulary.')
    if any(similar_question(question,q) for q in used):
        raise ValueError('Generated question repeats or closely resembles a question in this session.')
    if selector.semantic_similar(question,subject,used):
        raise ValueError('Generated question is semantically too close to another session question.')
    return question.strip()
