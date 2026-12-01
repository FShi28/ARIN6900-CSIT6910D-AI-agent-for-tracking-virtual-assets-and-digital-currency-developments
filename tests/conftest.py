import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


import pytest


@pytest.fixture
def offline_briefing(monkeypatch):
    """Keep UI navigation tests independent of live feeds and model services."""
    import app_data
    monkeypatch.setattr(app_data, 'research_library', lambda root: [])
    monkeypatch.setattr(app_data, 'load_financial_news', lambda root: [])
    monkeypatch.setattr(app_data, 'generate_daily_brief', lambda *args: dict(
        summary='Synthetic daily briefing', generated_at='2026-12-01',
        status='test', model_name='test'))
