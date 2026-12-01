"""Original UI contract with real-schema evidence and unassessed analysis fields."""

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

import app_data
from dashboard_data import load_corpus
from test_reader import dataset

ROOT = Path(__file__).resolve().parents[1]


def test_original_contract_without_invented_assessments(dataset):
    documents, developments, chunks = app_data.regulatory_frames(load_corpus(dataset['path']))
    assert len(documents) == len(developments) == len(chunks) == 2
    assert developments.risk_rating.tolist() == ['unknown', 'unknown']
    assert developments.confidence.isna().all()
    assert set(developments.review_status) == {'not_reviewed'}
    assert all(x.startswith('Publication: ') for x in developments.obligation_summary)
    assert all(set(ids) <= set(chunks.chunk_id) for ids in developments.evidence_chunk_ids)
    assert all(c.url.startswith('https://example.invalid/') for c in chunks.citation)
    assert app_data.assessment(None) == app_data.assessment(float('nan')) == 'Not assessed'


def test_original_pages_filter_unknown_and_display_citations(dataset, monkeypatch, offline_briefing):
    frames = app_data.regulatory_frames(load_corpus(dataset['path']))
    monkeypatch.setattr(app_data, 'load_app_data', lambda root: (*frames, app_data.market_frame([]), []))
    app = AppTest.from_file(str(ROOT / 'src/app.py'), default_timeout=20).run()
    assert not app.exception
    assert app.sidebar.radio[0].value == 'Daily Briefing'
    app.sidebar.radio[0].set_value('Regulatory Monitor').run()
    assert not app.exception
    assert 'unknown' in app.multiselect[2].value
    assert len(app.dataframe[0].value) == 2
    assert set(app.dataframe[0].value.confidence) == {'Not assessed'}
    assert any('Open source' in m.value for m in app.markdown)
    app.multiselect[2].set_value(['low']).run()
    assert not app.exception and app.dataframe[0].value.empty


def test_market_contract_keeps_stablecoins_and_rwa_without_cryptocurrency():
    frame = app_data.market_frame([
        {'source_id': 'defillama_stablecoins', 'status': 'stale', 'rows': [
            {'instrument': 'USDC', 'metric': 'circulating_amount', 'value': 10}]},
        {'source_id': 'defillama_rwa', 'status': 'available', 'rows': [
            {'instrument': 'RWA A', 'metric': 'protocol_tvl', 'value': 20},
            {'instrument': 'RWA B', 'metric': 'protocol_tvl', 'value': 5}]},
        {'source_id': 'coingecko_bitcoin', 'status': 'available', 'rows': [
            {'instrument': 'BTC', 'metric': 'market_cap', 'value': 100}]}])
    assert frame.instrument.tolist() == ['USDC', 'RWA A']
    assert frame.asset_class.tolist() == ['stablecoin', 'rwa']
    assert frame.value.tolist() == [10, 20]
    assert frame.iloc[0].data_quality == 'stale'
    assert app_data.market_frame([]).value.isna().all()


def test_monitor_handles_empty_corpus(monkeypatch, offline_briefing):
    frames = app_data.regulatory_frames({'documents': [], 'chunks': []})
    monkeypatch.setattr(app_data, 'load_app_data', lambda root: (*frames, app_data.market_frame([]), []))
    app = AppTest.from_file(str(ROOT / 'src/app.py'), default_timeout=20).run()
    assert not app.exception
    app.sidebar.radio[0].set_value('Regulatory Monitor').run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    assert app.selectbox[0].value == 'No matching records'


def test_individual_asset_filter_matches_multi_class_publication(dataset, monkeypatch, offline_briefing):
    corpus = load_corpus(dataset['path'])
    corpus['documents'][0]['asset_classes'] = ['tokenized_security', 'tokenized_deposit']
    frames = app_data.regulatory_frames(corpus)
    monkeypatch.setattr(app_data, 'load_app_data', lambda root: (*frames, app_data.market_frame([]), []))
    app = AppTest.from_file(str(ROOT / 'src/app.py'), default_timeout=20).run()
    app.sidebar.radio[0].set_value('Regulatory Monitor').run()
    assert not app.exception
    assert 'tokenized_deposit' in app.multiselect[1].options
    assert 'tokenized_security, tokenized_deposit' not in app.multiselect[1].options
    app.multiselect[1].set_value(['tokenized_deposit']).run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 1
    app.multiselect[1].set_value(['tokenized_deposit', 'tokenized_security']).run()
    assert len(app.dataframe[0].value) == 1


def test_research_library_sorts_dates_and_excludes_cryptocurrency(tmp_path, monkeypatch):
    records = [dict(title='Undated', published='', topic='Bitcoin'),
               dict(title='Month', published='2026-11', topic='CBDC'),
               dict(title='Old', published='2024-05-10', topic='RWA'),
               dict(title='Newest', published='2026-12-01', topic='Stablecoins'),
               dict(title='Invalid', published='unknown', topic='Digital assets')]
    monkeypatch.setattr(app_data, 'load_publications', lambda root: records)
    result = app_data.research_library.__wrapped__(tmp_path)
    assert [r['title'] for r in result] == ['Newest', 'Month', 'Old']


def test_load_frames_excludes_cryptocurrency_and_refreshes_ai(tmp_path, monkeypatch):
    from stablecoin_scope import merge_official_publications
    corpus = dict(documents=[dict(document_id='foreign', jurisdiction='Singapore',
        asset_classes=['cryptocurrency'], title='Bitcoin custody', source_url='https://example.test/btc')],
        chunks=[dict(citation={'document_id': 'foreign'}, text='Evidence')])
    result = merge_official_publications(corpus, [])
    assert result == {'documents': [], 'chunks': []}
    calls = []
    monkeypatch.setattr(app_data, 'load_publications', lambda root: [])
    monkeypatch.setattr(app_data, 'refresh_document_assessments', lambda root, data: calls.append(data) or {})
    monkeypatch.setattr(app_data, 'market_snapshot', lambda root: [])
    app_data.load_frames.__wrapped__(tmp_path)
    assert len(calls) == 1


def test_research_library_renders_continuous_date_order(monkeypatch, offline_briefing):
    publications = [dict(title=title, published=date, topic='CBDC', publisher='Test',
                         kind='Research', jurisdiction='International', url=f'https://example.test/{i}')
                    for i, (title, date) in enumerate([('Newest', '2026-12-01'),
                                                       ('Second', '2026-11-30'), ('Third', '2026-11-01')])]
    frames = app_data.regulatory_frames({'documents': [], 'chunks': []})
    monkeypatch.setattr(app_data, 'load_app_data', lambda root: (*frames, app_data.market_frame([]), []))
    monkeypatch.setattr(app_data, 'research_library', lambda root: publications)
    app = AppTest.from_file(str(ROOT / 'src/app.py'), default_timeout=20).run()
    app.sidebar.radio[0].set_value('Research Library').run()
    assert not app.exception
    cards = [m.value for m in app.markdown if '<div class="source-card">' in m.value]
    assert len(cards) == 3
    assert all(title in card for title, card in zip(['Newest', 'Second', 'Third'], cards))
