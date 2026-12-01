import json
from pathlib import Path

import pytest

from policy_data import policy_labels
from virtual_asset_agent.collectors.hk_policy import policy_listing, policy_documents, policy_pdf_metadata, policy_news_listing
from virtual_asset_agent.collectors.hk_official import official_listing, official_metadata
from virtual_asset_agent.collectors.hk_channels import OutsideScope

ROOT = Path(__file__).resolve().parents[1]
LISTING = 'https://www.fstb.gov.hk/fsb/en/publication/consult/consult-policy.html'


@pytest.mark.parametrize('title,kind,expected', [
    ('Policy Statement 2.0 on Digital Assets', 'Government announcement', ('Policy', 'Policy statement / announcement')),
    ('Consultation conclusions on draft stablecoin guideline', 'Official announcement', ('Policy', 'Consultation conclusions')),
    ('Legislative proposal for stablecoin issuers', '', ('Policy', 'Consultation / proposal')),
    ('LCQ5: Promoting stablecoins', '', ('Policy', 'Legislative Council reply')),
    ('Stablecoin issuer sandbox', '', ('Policy', 'Policy initiative / sandbox')),
    ('Stablecoin circular', 'Circular', ('Regulation', 'Circular')),
    ('Stablecoin licensee register', 'Register', ('Official update', 'Register')),
])
def test_document_labels_do_not_turn_proposals_into_rules(title, kind, expected):
    assert policy_labels(title, kind) == expected


def test_fstb_listing_and_document_links_reject_other_hosts_and_topics():
    content = b'''<h1>Consultation / Policy Papers</h1>
    <a href="consult_stablecoin.html">Stablecoin consultation</a>
    <a href="consult_VAdealing.html">Virtual asset dealing</a>
    <a href="other.html">Tax consultation</a>
    <a href="https://evil.test/x.pdf">Stablecoins</a>'''
    rows = policy_listing(content, LISTING)
    assert len(rows) == 2
    wrapper = b'''<h1>Public consultation on stablecoin issuers</h1>
    <a href="doc/paper.pdf">Consultation Paper</a>
    <a href="doc/conclusions.pdf">Consultation Conclusions</a>
    <a href="https://evil.test/x.pdf">Consultation Paper</a>'''
    docs = policy_documents(wrapper, rows[0]['url'], LISTING)
    assert len(docs) == 2 and docs[1]['kind'] == 'Consultation conclusions'
    assert all(d['url'].startswith('https://www.fstb.gov.hk/fsb/en/publication/consult/doc/') for d in docs)
    assert all(d['publication_page'] == rows[0]['url'] for d in docs)
    with pytest.raises(ValueError):
        policy_listing(b'<h1>Server error</h1>', LISTING)
    with pytest.raises(ValueError):
        policy_documents(b'<h1>Stablecoins</h1>', LISTING, LISTING)


def test_policy_pdf_uses_cover_evidence_and_source_date_precision():
    content = (ROOT / 'tests/fixtures/hkma/consultation_conclusions.pdf').read_bytes()
    result = policy_pdf_metadata(content, {'title': 'Stablecoin consultation conclusions', 'kind': 'Consultation conclusions'})
    from research_publications import publication_pages
    assert publication_pages(content, result)
    assert result['published_precision'] in ('month', 'unknown', 'day')
    assert result['kind'] == 'Consultation conclusions'


def test_broad_policy_headline_is_discovered_but_body_still_requires_stablecoins():
    url = 'https://www.info.gov.hk/gia/general/202506/26/P2025062600269.htm'
    rss = f'<rss><channel><title>HKSAR Government Press Releases</title><item><title>Digital asset policy statement</title><link>{url}</link></item></channel></rss>'.encode()
    assert official_listing(rss, {'id': 'hksar'}, url)[0][0]['url'] == url
    with pytest.raises(OutsideScope):
        official_metadata(b'<span id="PRHeadlineSpan">Digital asset policy</span><div id="pressrelease">Only unrelated NFTs.</div>', {'id': 'hksar'})


def test_policy_sources_are_in_scheduled_catalogue_and_have_provenance():
    from research_publications import sources
    configured = json.loads((ROOT / 'config/hk_policy_sources.json').read_text())
    urls = {s['url'] for s in sources(ROOT)}
    assert len(configured) == 7 and all(s['url'] in urls for s in configured)
    for source in configured:
        assert source['authority'] == 'primary' and source['legal_status'] == 'not_assessed'
        if source['format'] == 'pdf':
            assert source['publication_date_source'] == source['related_announcement']


def test_policy_archive_accepts_only_official_articles_and_canonicalizes_print_urls():
    content = b'''<h1>Press Releases</h1><a href="https://www.info.gov.hk/gia/general/202611/04/P2026110400341p.htm">LCQ1: Policy on digital assets</a>'''
    rows = policy_news_listing(content, 'https://www.fstb.gov.hk/fsb/en/news/press/pressindex.php?year=2026')
    assert len(rows) == 1 and rows[0]['url'].endswith('P2026110400341.htm')
    with pytest.raises(ValueError):
        policy_news_listing(content.replace(b'www.info.gov.hk', b'evil.test'), LISTING)


def test_policy_filter_displays_only_policy_evidence(monkeypatch, offline_briefing):
    import app_data
    from stablecoin_scope import merge_official_publications
    from streamlit.testing.v1 import AppTest
    publications = []
    for index, (title, kind) in enumerate([('Stablecoin policy statement', 'Policy statement'), ('Stablecoin circular', 'Circular')]):
        publications.append(dict(url=f'https://example.test/{index}', title=title, kind=kind,
            publisher='FSTB', jurisdiction='Hong Kong', authority='primary', topic='Stablecoins',
            chunks=[dict(chunk_id=f'c{index}', text='Stablecoin evidence', page_start=1)]))
    frames = app_data.regulatory_frames(merge_official_publications({'documents': [], 'chunks': []}, publications))
    monkeypatch.setattr(app_data, 'load_app_data', lambda root: (*frames, app_data.market_frame([]), []))
    app = AppTest.from_file(str(ROOT / 'src/app.py'), default_timeout=20).run()
    app.sidebar.radio[0].set_value('Regulatory Monitor').run()
    next(r for r in app.radio if r.label == 'Development area').set_value('Policy').run()
    assert not app.exception and len(app.dataframe[0].value) == 1
    assert app.dataframe[0].value['Document type'].tolist() == ['Policy statement / announcement']
    assert any('Open source' in m.value for m in app.markdown)
