"""Read-only boundary to the original dataset and semantic-search engine."""
from pathlib import Path
from collections import Counter
import importlib.util
import sys
import threading
from functools import partial
from questions import english_text
from reference_quality import screen_references

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("original_search", ROOT / "search_app.py")
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)
# Redirect only the imported module's in-memory cache location. Never write originals.
engine.CACHE_DIR = BASE / "cache"
engine.Embedder = partial(engine.Embedder, model_dir=BASE / "models", threads=4)


class Adapter:
    def __init__(self):
        self.rows, self.report = engine.load_dataset()
        self.excluded_ids=screen_references(self.rows)
        self.subjects = sorted(Counter(r["subject"] for r in self.rows).items())
        cells = Counter((r['subject'], r['difficulty']) for r in self.rows)
        self.subject_difficulties = {name:{d:cells[name,d] for d in engine.DIFFICULTIES}
                                     for name, _ in self.subjects}
        self.lock = threading.Lock()
        self.vectors = self.embedder = None
        self.state = "loading"

    def prepare(self):
        try:
            self.vectors = engine.build_index(self.rows)
            self.embedder = engine.Embedder()
            self.state = "ready"
        except (Exception, SystemExit):
            self.state = "unavailable"

    def search(self, query, subject, difficulty, k):
        if self.state != "ready":
            raise ValueError("Semantic search is warming up or unavailable. Practice remains available.")
        if not self.lock.acquire(blocking=False):
            raise ValueError("Search is busy. Please try again shortly.")
        try:
            results = engine.search(self.rows, self.vectors, self.embedder, query,
                                    k=k, subject=subject or None, difficulty=difficulty or None)
            results=[row for row in results if english_text(row['question'])]
            return {"results": [{**{key: row[key] for key in
                    ("question", "subject", "difficulty", "score")},
                    "answer":row['answer'] if english_text(row['answer']) else 'Non-English reference omitted. Request an English assessment or arrange human review.'} for row in results],
                    "confident": engine.confident(results)}
        finally:
            self.lock.release()

    def pool(self, subject, difficulty):
        return [i for i, r in enumerate(self.rows)
                if r["subject"].casefold() == subject.casefold()
                and r["difficulty"] == difficulty]
