import json
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

from collection_service import save_json
from daily_updates import freshness, collect_daily
from hk_discovery import discover_hk
from research_publications import snapshot_path


def test_freshness_does_not_confuse_attempts_with_success():
    now = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
    recent = dict(status='success', last_success_at='2026-11-30T10:00:00Z')
    assert freshness(recent, now) == 'Checked recently'
    assert freshness(recent, now + timedelta(days=2)) == 'Overdue'
    assert freshness(dict(recent, status='failed'), now) == 'Needs attention'
    assert freshness(dict(status='success', checked_at='2026-11-30T10:00:00Z'), now) == 'Not verified'


def test_daily_runner_uses_discovery_without_historical_bulk_refresh(tmp_path, monkeypatch):
    import hk_discovery
    calls = []
    def discover(root, **kwargs):
        calls.append(kwargs)
        save_json(root / 'data/ingestion/hk_stablecoins/discovery_report.json',
                  {'channels': [{'status': 'success', 'pending_beyond_batch': 0}]})
        return []
    monkeypatch.setattr(hk_discovery, 'discover_hk', discover)
    assert collect_daily(tmp_path)['status'] == 'success'
    assert calls == [{'daily': True}]


def test_daily_discovers_new_articles_refreshes_known_and_keeps_success_on_failure(tmp_path, monkeypatch):
    import hk_discovery
    url = 'https://www.info.gov.hk/gia/general/202611/30/P2026113000001.htm'
    second = url.replace('00001', '00002')
    feed_url = 'https://www.info.gov.hk/gia/rss/general_en.xml'
    save_json(tmp_path / 'config/hk_discovery.json', [dict(id='hksar', publisher='HKSAR Government',
              url=feed_url, max_pages=1, batch_size=5, daily_refresh_limit=1)])
    state = dict(urls=[url], version='original', fail=False)
    calls = []
    class Fetcher:
        options = {}
        def get(self, target, mime):
            calls.append(target)
            if state['fail']:
                raise ValueError('Synthetic outage')
            if target == feed_url:
                content = '<rss><channel><title>HKSAR Government Press Releases</title>' + ''.join(
                    f'<item><title>Stablecoin announcement</title><link>{u}</link></item>' for u in state['urls']) + '</channel></rss>'
            else:
                content = '<span id="PRHeadlineSpan">Stablecoin announcement</span><div id="pressrelease">' + (f'Stablecoin {state["version"]} policy evidence. ' * 20) + '</div>Ends/Monday, November 30, 2026'
            return SimpleNamespace(content=content.encode(), collected_at='2026-11-30T12:00:00Z', downloaded_url=target)
        def close(self):
            pass
    monkeypatch.setattr(hk_discovery, 'publication_fetcher', lambda *args: Fetcher())
    assert discover_hk(tmp_path, daily=True)[0]['status'] == 'created'
    first_hash = json.loads(snapshot_path(tmp_path, url).read_text())['content_sha256']
    state.update(urls=[second, url], version='updated')
    results = discover_hk(tmp_path, daily=True)
    assert results[0]['source_url'] == second  # New publication precedes refresh.
    assert len(results) == 2
    assert json.loads(snapshot_path(tmp_path, url).read_text())['content_sha256'] != first_hash
    report_path = tmp_path / 'data/ingestion/hk_stablecoins/discovery_report.json'
    success = json.loads(report_path.read_text())['channels'][0]['last_success_at']
    state['fail'] = True
    assert discover_hk(tmp_path, daily=True)[0]['status'] == 'failed'
    failed = json.loads(report_path.read_text())['channels'][0]
    assert failed['last_success_at'] == success and failed['status'] == 'failed'
    assert snapshot_path(tmp_path, second).exists()


def test_newer_refreshed_publication_replaces_sqlite_display_evidence():
    from stablecoin_scope import merge_official_publications
    doc = dict(document_id='old', source_url='https://example.test/a', title='Stablecoin policy',
               jurisdiction='Hong Kong', asset_classes=['stablecoin'], evidence_last_collected_at='2026-11-29T00:00:00Z')
    pub = dict(url=doc['source_url'], title=doc['title'], jurisdiction='Hong Kong', publisher='HKMA',
               authority='primary', topic='Stablecoins', collected_at='2026-11-30T00:00:00Z',
               chunks=[dict(chunk_id='new', text='Updated policy text', page_start=None)])
    result = merge_official_publications(dict(documents=[doc], chunks=[dict(citation={'document_id': 'old'})]), [pub])
    assert len(result['documents']) == 1
    assert result['chunks'][0]['chunk_id'] == 'new'


def test_batch_limit_does_not_claim_a_complete_success(tmp_path, monkeypatch):
    import hk_discovery
    feed = 'https://www.info.gov.hk/gia/rss/general_en.xml'
    save_json(tmp_path / 'config/hk_discovery.json', [dict(id='hksar', publisher='HKSAR Government',
              url=feed, max_pages=1, batch_size=1)])
    class Fetcher:
        def get(self, url, mime):
            return SimpleNamespace(content=b'fixture', collected_at='2026-11-30T12:00:00Z', downloaded_url=url)
        def close(self):
            pass
    monkeypatch.setattr(hk_discovery, 'publication_fetcher', lambda *a: Fetcher())
    monkeypatch.setattr(hk_discovery, 'official_listing', lambda *a: ([
        dict(url=f'https://www.info.gov.hk/{n}', title='Stablecoin', listing_url=feed)
        for n in range(2)], None))
    monkeypatch.setattr(hk_discovery, 'official_metadata', lambda *a: dict(title='Stablecoin', format='html'))
    monkeypatch.setattr(hk_discovery, 'save_publication', lambda *a: 'created')
    result = collect_daily(tmp_path)
    assert result['status'] == 'partial_failure' and result['remaining'] == 1
    report = json.loads((tmp_path / 'data/ingestion/hk_stablecoins/discovery_report.json').read_text())
    assert report['channels'][0]['status'] == 'incomplete'
    assert report['channels'][0]['last_success_at'] is None


def test_failed_daily_run_retries_in_one_hour_then_returns_to_daily_schedule(tmp_path):
    from collection_service import CollectionService
    clock = [100000.0]
    state = ['partial_failure']
    worker = CollectionService(tmp_path, runner=lambda *a: {'status': state[0]}, clock=lambda: clock[0])
    assert worker.tick()
    clock[0] += 3599
    assert not worker.tick()
    clock[0] += 1
    state[0] = 'success'
    assert worker.tick()
    clock[0] += 3600
    assert not worker.tick()
    clock[0] += 23 * 3600
    assert worker.tick()
