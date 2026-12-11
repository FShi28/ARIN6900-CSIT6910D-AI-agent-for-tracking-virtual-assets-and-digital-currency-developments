import json
from types import SimpleNamespace

import pytest

from stablecoin_scope import in_scope, merge_official_publications
from virtual_asset_agent.collectors.hk_official import official_listing, news_metadata
from research_publications import save_publication, snapshot_path


def test_bitcoin_news_excluded_but_mixed_stablecoin_policy_retained():
    assert not in_scope({'title': 'Bitcoin price rises', 'topic': 'Digital assets'})
    assert in_scope({'title': 'Stablecoin reserve requirements'})
    assert in_scope({'title': 'Stablecoin and Bitcoin service guidance'})
    assert not in_scope({'publisher': 'SFC', 'title': 'Virtual asset custody', 'topic': 'Stablecoins',
                         'chunks': [{'text': 'Bitcoin custody rules'}]})


def test_official_library_evidence_reaches_monitor_without_duplicates():
    pub = dict(url='https://example.test/stablecoin', title='Stablecoin circular',
               topic='Stablecoins', publisher='SFC', jurisdiction='Hong Kong',
               authority='primary', published='2026-05-27',
               chunks=[dict(chunk_id='e1', text='Reserve requirements', page_start=None)])
    data = merge_official_publications({'documents': [], 'chunks': []}, [pub, pub])
    assert len(data['documents']) == len(data['chunks']) == 1
    assert data['chunks'][0]['citation']['document_id'] == data['documents'][0]['document_id']
    secondary = dict(pub, authority='secondary')
    assert not merge_official_publications({'documents': [], 'chunks': []}, [secondary])['documents']


def test_sfc_news_json_preserves_original_and_extracts_evidence(tmp_path):
    payload = dict(newsRefNo='26PR1', lang='EN', title='Stablecoin announcement',
                   issueDate='2026-11-30T16:00:00.57', html='<p>' + 'Stablecoin issuer requirements. ' * 30 + '</p>')
    raw = json.dumps(payload).encode()
    metadata = news_metadata(raw)
    source = dict(metadata, url='https://apps.sfc.hk/edistributionWeb/api/news/content?lang=EN&refNo=26PR1', publisher='SFC')
    download = SimpleNamespace(content=raw, collected_at='2026-11-30T09:00:00Z', downloaded_url=source['url'])
    assert save_publication(tmp_path, source, download) == 'created'
    saved = json.loads(snapshot_path(tmp_path, source['url']).read_text())
    assert (tmp_path / saved['raw_path']).read_bytes() == raw
    assert saved['published'] == '2026-11-30' and saved['chunks'][0]['page_start'] is None
    assert save_publication(tmp_path, source, download) == 'reused'


def test_sfc_news_listing_uses_news_reference_and_rejects_changed_schema():
    channel = dict(id='sfc_news')
    data = dict(total=1, items=[dict(newsRefNo='26PR1', title='Stablecoin guidance', lang='EN')])
    rows, total = official_listing(json.dumps(data).encode(), channel, 'https://apps.sfc.hk/edistributionWeb/api/news/search')
    assert rows[0]['url'].endswith('/news/content?lang=EN&refNo=26PR1') and total == 1
    with pytest.raises(ValueError):
        official_listing(b'{"error":"unavailable"}', channel, 'https://apps.sfc.hk/')


def test_hkma_rss_filters_scope_and_checks_host():
    channel = dict(id='hkma_news')
    def feed(url):
        return ('<rss><channel><title>HKMA: Press Releases</title><item><title>Stablecoin announcement</title>'
                f'<link>{url}</link></item></channel></rss>').encode()
    url = 'https://www.hkma.gov.hk/eng/news-and-media/press-releases/2026/11/20261130-1/'
    assert official_listing(feed(url), channel, url)[0][0]['url'] == url
    with pytest.raises(ValueError):
        official_listing(feed('https://example.test/a'), channel, url)
