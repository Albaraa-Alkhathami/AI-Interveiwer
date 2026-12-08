"""TEST ONLY browser harness: actual application with a loopback scripted provider."""
from pathlib import Path
import sys
import threading
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from adapter import Adapter
from server import Server
from feedback import FeedbackService
from fake_provider import Provider

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--provider',choices=['gemini','groq'],default='gemini')
    parser.add_argument('--port',type=int,default=8766)
    parser.add_argument('--scenario',choices=['default','delivery'],default='default')
    args=parser.parse_args()
    provider=Provider(8877)
    if args.scenario=='delivery':provider.assessment_scores=[4,2,0]
    threading.Thread(target=provider.serve_forever,daemon=True).start()
    feedback=FeedbackService(True,'fixture-token-not-a-credential','http://127.0.0.1:8877/v1',
        'gemini-2.5-flash' if args.provider=='gemini' else 'openai/gpt-oss-20b',12,provider=args.provider)
    adapter=Adapter()
    threading.Thread(target=adapter.prepare,daemon=True).start()
    app=Server(args.port,adapter,feedback)
    app.test_mode=True
    print(f'TEST ONLY application http://127.0.0.1:{args.port} with scripted localhost {args.provider} profile; no real AI calls.',flush=True)
    try:app.serve_forever()
    finally:app.server_close();provider.shutdown();provider.server_close()
