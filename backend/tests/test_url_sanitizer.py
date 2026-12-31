import sys, pytest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.harness import sanitize_url

def test_sanitize_url():
    assert sanitize_url("https://example.com/a") == "https://example.com/a"
    assert sanitize_url("/api/health") == "/api/health"
    assert sanitize_url("") == ""
    with pytest.raises(ValueError):
        sanitize_url("javascript:alert(1)")
    with pytest.raises(ValueError):
        sanitize_url("//evil.com/x")
