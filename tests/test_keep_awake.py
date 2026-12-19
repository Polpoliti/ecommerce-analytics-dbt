import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "keep_awake.py"


def _load():
    spec = importlib.util.spec_from_file_location("keep_awake", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class UnreachablePage:
    def goto(self, url, **kwargs):
        raise TimeoutError(f"navigation to {url} timed out")


def test_a_page_that_fails_to_open_counts_as_not_loaded():
    assert _load().visit(UnreachablePage(), "https://example.invalid/") is False
