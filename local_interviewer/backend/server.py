"""Loopback-only, same-origin API. No user answers are stored on disk."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from collections import deque
import json
import secrets
import threading
import time
import argparse
import socket
from adapter import Adapter
from interview import InterviewService
from questions import QuestionSelector
from startup import APP_ID, workspace_identity, start_or_reuse

BASE = Path(__file__).resolve().parents[1]
WORKSPACE_ID=workspace_identity(BASE.parent)
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/i18n.js": ("i18n.js", "text/javascript; charset=utf-8"),
          "/styles.css": ("styles.css", "text/css; charset=utf-8")}


class HTTPError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

    def __init__(self, port, adapter, feedback=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.workspace_id=WORKSPACE_ID
        self.adapter = adapter if adapter is not None else Adapter()
        self.interviews = InterviewService(feedback)
        self.sessions = {}
        self.lock = threading.Lock()
        self.requests = deque()
        self.slots = threading.BoundedSemaphore(12)

    def process_request(self, request, address):
        if not self.slots.acquire(False):
            request.close()
            return
        super().process_request(request, address)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    server_version = "LocalPractice"

    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def log_message(self, *args):
        pass  # No user content or tokens in logs.

    def reply(self, status, data, kind="application/json; charset=utf-8", cookie=None):
        raw = json.dumps(data, ensure_ascii=False).encode() if isinstance(data, (dict, list)) else data
        self.send_response(status)
        for name, value in {
            "Content-Type": kind, "Content-Length": str(len(raw)), "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        }.items():
            self.send_header(name, value)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(raw)

    def guard(self, mutation=False):
        port = self.server.server_port
        hosts = {f"localhost:{port}", f"127.0.0.1:{port}"}
        if self.headers.get("Host") not in hosts:
            raise HTTPError(403, "Unrecognized host.")
        origin = self.headers.get("Origin")
        if (origin and origin != f"http://{self.headers.get('Host')}") or (mutation and not origin):
            raise HTTPError(403, "Same-origin requests only.")
        landing_navigation = (self.command == 'GET' and self.path == '/' and
                              self.headers.get('Sec-Fetch-Mode') == 'navigate')
        if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none") and not landing_navigation:
            raise HTTPError(403, "Cross-site requests are blocked.")
        now = time.monotonic()
        with self.server.lock:
            q = self.server.requests
            while q and q[0] < now - 60:
                q.popleft()
            if len(q) >= 120:
                raise HTTPError(429, "Too many requests. Wait a minute and try again.")
            q.append(now)

    def session(self):
        cookie = self.headers.get("Cookie", "")
        prefix=f'interview_sid_{self.server.server_port}='
        sid = next((part.strip()[len(prefix):] for part in cookie.split(";") if part.strip().startswith(prefix)), "")
        now = time.monotonic()
        with self.server.lock:
            self.server.sessions = {k: v for k, v in self.server.sessions.items() if now - v["touched"] < 3600}
            session = self.server.sessions.get(sid)
            if session:
                session["touched"] = now
            return sid, session

    def do_GET(self):
        try:
            self.guard()
            if self.path=='/api/health':
                return self.reply(200,{'app_id':APP_ID,'workspace_id':self.server.workspace_id,
                    'port':self.server.server_port,'protocol_version':1})
            if self.path in STATIC:
                name, kind = STATIC[self.path]
                return self.reply(200, (BASE / "web" / name).read_bytes(), kind)
            if self.path == "/api/bootstrap":
                sid, session = self.session()
                with self.server.lock:
                    if not session:
                        if len(self.server.sessions) >= 100:
                            raise HTTPError(503, "Session capacity reached. Try again later.")
                        sid = secrets.token_urlsafe(32)
                        session = {"csrf": secrets.token_urlsafe(32), "touched": time.monotonic(), "run": None}
                        self.server.sessions[sid] = session
                a = self.server.adapter
                if not getattr(a,'selector',None):a.selector=QuestionSelector(a)
                for name,_ in a.subjects:a.selector.catalog(name)
                return self.reply(200, {"app_id":'ai-interviewer-local',
                    'test_mode':getattr(self.server,'test_mode',False),
                    "dataset":'combined_dataset.csv', "csrf": session["csrf"], "rows": len(a.rows),
                    "subjects": [{"name": n, "count": c, "difficulties":a.subject_difficulties[n],
                        "eligible_difficulties":{d:sum(a.rows[i]['difficulty']==d for i in a.selector.catalog(n)[0])
                            for d in ('Easy','Medium','Hard')}} for n, c in a.subjects],
                    "search": a.state, "run": session["run"],
                    "ai": self.server.interviews.feedback.public_status()},
                    cookie=f"interview_sid_{self.server.server_port}={sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600")
            raise HTTPError(404, "Not found.")
        except HTTPError as e:
            self.reply(e.status, {"error": e.message})

    def body(self):
        if self.headers.get("Transfer-Encoding"):
            raise HTTPError(400, "Transfer encoding not supported.")
        if self.headers.get("Content-Type") != "application/json":
            raise HTTPError(415, "JSON required.")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                raise HTTPError(413, "Request size must be between 1 and 16384 bytes.")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
            return data
        except (ValueError, UnicodeError):
            raise HTTPError(400, "Invalid JSON request.")

    def do_POST(self):
        try:
            self.guard(True)
            sid, session = self.session()
            if not session or not secrets.compare_digest(self.headers.get("X-CSRF-Token", ""), session["csrf"]):
                raise HTTPError(403, "Session expired. Reload the page.")
            data = self.body()
            if self.path == '/api/practice':
                with self.server.lock:
                    run=self.dispatch(session,data)
                result=self.prepare_question(session,{'run_id':run['id'],'index':0})
            elif self.path == '/api/question':
                result=self.prepare_question(session,data)
            elif self.path in ('/api/answer','/api/retry-assessment'):
                result = self.submit_answer(session, data)
            elif self.path == '/api/search':
                # Inference and network calls must never hold the global session lock.
                result = self.dispatch(session, data)
            else:
                with self.server.lock:
                    result = self.dispatch(session, data)
            if isinstance(result,dict) and 'questions' in result:
                result['ai_status']=self.server.interviews.feedback.public_status()
            self.reply(200, result)
        except HTTPError as e:
            self.reply(e.status, {"error": e.message})
        except ValueError as e:
            self.reply(409, {"error": str(e)})
        except TypeError as e:
            self.reply(400, {"error": str(e)})
        except (Exception, SystemExit):
            self.reply(500, {"error": "Unable to complete the request. Please retry."})

    def dispatch(self, session, data):
        a = self.server.adapter
        if self.path in ("/api/practice", "/api/search"):
            subject = data.get("subject", "")
            difficulty = data.get("difficulty", "")
            if not isinstance(subject, str) or subject not in dict(a.subjects):
                raise HTTPError(400, "Choose a valid subject.")
            allowed_difficulties=('Easy','Medium','Hard') if self.path=='/api/search' else ('Easy','Medium','Hard','Mixed')
            if difficulty not in allowed_difficulties:
                raise HTTPError(400, "Choose a valid difficulty.")
            if self.path == "/api/search":
                query = data.get("query")
                if not isinstance(query, str) or not 3 <= len(query.strip()) <= 600:
                    raise HTTPError(400, "Enter a search between 3 and 600 characters.")
                return a.search(query.strip(), subject, difficulty, 5)
            count = data.get("count")
            if type(count) is not int or not 1 <= count <= 10:
                raise HTTPError(400, "Choose between 1 and 10 questions.")
            if session.get('pending'):
                raise HTTPError(409, 'Wait for the submitted answer to finish processing.')
            ai = data.get('ai', False)
            if type(ai) is not bool:
                raise HTTPError(400, 'AI option must be true or false.')
            if ai and self.server.interviews.feedback.availability():
                raise HTTPError(400, self.server.interviews.feedback.public_status()['message'])
            source=data.get('source','dataset')
            if source not in ('dataset','ai'):
                raise HTTPError(400,'Choose Questions from dataset or AI generated questions.')
            if difficulty!='Mixed' and len(a.pool(subject, difficulty)) < count:
                raise HTTPError(400,'Not enough matching questions. Reduce the count or choose Mixed difficulty.')
            return self.server.interviews.create(session,a,subject,difficulty,count,ai,source)
        if self.path == '/api/skip':
            run,_,_=self.server.interviews.save_answer(session,data,skip=True)
            return run
        if self.path == '/api/finish':
            return self.server.interviews.finish(session, data.get('run_id'))
        if self.path == "/api/reset":
            if session.get('pending'):
                raise HTTPError(409, 'Wait for answer processing before clearing the session.')
            session["run"] = None
            session.pop("ids", None)
            session.pop('references', None)
            return {"ok": True}
        raise HTTPError(404, "Not found.")

    def submit_answer(self, session, data):
        retry=self.path=='/api/retry-assessment'
        with self.server.lock:
            run, index, reference = (self.server.interviews.retry_assessment(session,data) if retry
                                     else self.server.interviews.save_answer(session, data))
        try:
            evaluation = self.server.interviews.evaluate(run, index, reference,retry=retry)
        except Exception:
            evaluation = {'status':'error','score':None,'message':'Assessment failed. Your answer is saved; no score was produced.'}
        with self.server.lock:
            result=self.server.interviews.complete_answer(session, run, index, evaluation)
            if retry and run['finished']:
                run['report']=None
                result=self.server.interviews.finish(session,run['id'])
            return result

    def prepare_question(self,session,data):
        with self.server.lock:
            run=session['run'];index=data.get('index')
            if (not run or data.get('run_id')!=run['id'] or type(index) is not int or
                    not 0<=index<len(run['questions']) or index>len(run['answers'])):
                raise HTTPError(409,'The requested question is not current. Reload the session.')
            if session.get('pending'):
                raise HTTPError(409,'A question or answer is already processing. Please wait.')
            slot=run['questions'][index]
            if slot.get('generation_status')!='awaiting_generation':return run
            if run['finished'] or index!=len(run['answers']):
                raise HTTPError(409,'Only the current unanswered question can be generated.')
            session['pending']=True
        try:
            question,reference=self.server.interviews.generate(session,run,index)
        except Exception:
            question={**slot,'source':'dataset_fallback','generation_status':'fallback',
                'source_message':'AI question generation failed. A relevant dataset question is shown instead.'}
            reference=session['references'][index]
        with self.server.lock:
            if session['run'] is not run:raise HTTPError(409,'The session changed while generating a question.')
            run['questions'][index]=question;session['references'][index]=reference;session['pending']=False
            return run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument('--new-instance',action='store_true',help='Use a fresh server process/settings on a free loopback port; never reuse or stop an existing instance.')
    parser.add_argument('--check-ai',action='store_true',help='Check environment and make at most one small AI request if fully configured; never start a server.')
    args = parser.parse_args()
    if not 1<=args.port<=65535:parser.error('--port must be between 1 and 65535')
    if args.check_ai:
        from ai_diagnostics import check_ai
        from feedback import FeedbackService
        return check_ai(FeedbackService.from_environment())
    try:
        server,_=start_or_reuse(args.port,lambda port:Server(port,None),WORKSPACE_ID,
                               announce=lambda message:print(message,flush=True),reuse_existing=not args.new_instance)
    except (OSError,RuntimeError) as error:
        print(f'Cannot start Interview Studio: {error}',flush=True)
        return 1
    if server is None:return 0
    threading.Thread(target=server.adapter.prepare, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
