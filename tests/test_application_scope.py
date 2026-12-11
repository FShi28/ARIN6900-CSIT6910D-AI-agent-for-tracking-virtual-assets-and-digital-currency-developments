import json
import sqlite3
from types import SimpleNamespace

import pytest
import app_data
from application_scope import included, filter_corpus


@pytest.mark.parametrize('title', [
    'Crypto exchanges hold $13.9B in Bitcoin outside of cold storage: CryptoQuant',
    "Anthropic tests 14-day speed limit on AI models building successors",
    'Bitcoin, Ethereum appear safe from Anthropic result',
    'Stablecoin and Bitcoin service guidance',
    'Solana treasury purchases', 'Cryptocurrency licensing regulation',
    'Research on Ethereum and tokenized funds',
])
def test_unwanted_subjects_are_excluded(title):
    assert not included({'title': title, 'topic': 'Digital assets'})


@pytest.mark.parametrize('title', [
    'Stablecoin issuer reserve requirements', 'HKMA e-HKD pilot update',
    'CBDC privacy research', 'Tokenised deposits and settlement',
    'RWA fund issuance', 'USDC supply report', 'Project Ensemble update',
])
def test_retained_subjects(title):
    assert included({'title': title})


def test_stale_stablecoin_label_does_not_override_crypto_title():
    assert not included({'title': 'Bitcoin custody guidance', 'topic': 'Stablecoins'})
    assert not included({'title': 'Custody guidance', 'topic': 'Stablecoins',
                         'chunks': [{'text': 'Bitcoin custody and exchange services'}]})


def test_regulatory_documents_and_their_evidence_are_filtered_together():
    documents = [dict(document_id='btc', title='Bitcoin custody', asset_classes=['cryptocurrency']),
                 dict(document_id='cbdc', title='CBDC privacy', asset_classes=['cbdc'])]
    chunks = [dict(text='Evidence', citation={'document_id': d['document_id']}) for d in documents]
    result = filter_corpus(dict(documents=documents, chunks=chunks))
    assert [d['document_id'] for d in result['documents']] == ['cbdc']
    assert [c['citation']['document_id'] for c in result['chunks']] == ['cbdc']


def test_old_database_news_cannot_reenter_chat_search(tmp_path):
    path = tmp_path / 'data/ingestion/financial_news.sqlite'
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE financial_news_search (url, title, publisher, jurisdiction, topic, published, kind)')
        db.executemany('INSERT INTO financial_news_search VALUES (?,?,?,?,?,?,?)', [
            ('https://example.test/btc', 'Bitcoin reserve research', 'Test', 'Global', 'Stablecoins', '2026-12-01', 'Research'),
            ('https://example.test/stable', 'Stablecoin reserve research', 'Test', 'Global', 'Stablecoins', '2026-12-01', 'Research')])
    result = app_data.search_repository_database(tmp_path, 'reserve research')
    assert [r['url'] for r in result] == ['https://example.test/stable']


def test_financial_news_filters_before_persistence(tmp_path, monkeypatch):
    config = tmp_path / 'config'
    config.mkdir()
    (config / 'financial_news_sources.json').write_text(json.dumps([{'url': 'https://example.test/feed'}]))
    titles = ['Bitcoin trading update', 'Anthropic AI models', 'Stablecoin issuer update', 'Tokenised bond issuance']
    feed = '<rss><channel>' + ''.join(f'<item><title>{title}</title><link>https://example.test/{i}</link><pubDate>2026-12-01</pubDate></item>' for i, title in enumerate(titles)) + '</channel></rss>'
    monkeypatch.setattr(app_data.requests, 'Session', lambda: SimpleNamespace(
        get=lambda *a, **k: SimpleNamespace(content=feed.encode(), raise_for_status=lambda: None)))
    result = app_data.load_financial_news(tmp_path)
    assert [r['title'] for r in result] == titles[2:]
    with sqlite3.connect(tmp_path / 'data/ingestion/financial_news.sqlite') as db:
        assert db.execute('SELECT count(*) FROM financial_news_search').fetchone()[0] == 2


def test_briefing_does_not_reuse_crypto_evidence(tmp_path):
    result = app_data.generate_daily_brief(tmp_path, [dict(title='Bitcoin trading',
        date=app_data.datetime.now(app_data.timezone.utc).strftime('%Y-%m-%d'), topic='Digital assets')])
    assert result['status'] == 'no-news'
    assert 'Bitcoin' not in result['summary']
