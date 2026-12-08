"""Exercise the untouched ONNX engine when the isolated model is installed."""
from pathlib import Path
import sys
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'backend'))
from adapter import Adapter, engine


@pytest.fixture(scope='module')
def adapter():
    if not (BASE / 'models/model.onnx').exists():
        pytest.skip('Run setup.ps1 to install the isolated model first')
    app = Adapter()
    app.prepare()
    assert app.state == 'ready'
    return app


def test_adapter_matches_original_search(adapter):
    result = adapter.search('Java inheritance', 'Java', 'Easy', 5)
    original = engine.search(adapter.rows, adapter.vectors, adapter.embedder,
                             'Java inheritance', k=5, subject='Java', difficulty='Easy')
    assert [r['question'] for r in result['results']] == [r['question'] for r in original]
    assert all(r['subject'] == 'Java' and r['difficulty'] == 'Easy' for r in result['results'])
    assert result['confident'] == engine.confident(original)
    assert result['confident']


def test_inference_concurrency_is_bounded(adapter):
    with adapter.lock:
        with pytest.raises(ValueError, match='busy'):
            adapter.search('Java inheritance', 'Java', 'Easy', 5)
