"""Stablecoin application scope and official publication adapters."""
import re
from virtual_asset_agent.common import identity
from policy_data import policy_labels
from application_scope import included, filter_corpus

STABLE = re.compile(r'\bstable[ -]?coins?\b|\b(?:USDC|USDT|DAI)\b|稳定币|穩定幣', re.I)


def in_scope(record):
    if record.get('publisher') == 'SFC' and record.get('chunks'):
        # Older catalogues classified generic virtual-asset custody as Stablecoins.
        return bool(STABLE.search(record.get('title', '') + ' ' +
                                 ' '.join(c.get('text', '') for c in record['chunks'])))
    return bool(STABLE.search(' '.join(str(record.get(k, '')) for k in
                                      ('title', 'topic', 'asset_classes'))))


def merge_official_publications(data, publications):
    documents = [dict(d) for d in data['documents']]
    ids = {d['document_id'] for d in documents}
    chunks = [c for c in data['chunks'] if c['citation']['document_id'] in ids]
    urls = {d['source_url'] for d in documents}
    for pub in publications:
        if (not included(pub) or pub.get('authority') != 'primary' or not pub.get('chunks')
                or pub.get('format') == 'source_note'):
            continue
        previous = next((d for d in documents if d['source_url'] == pub['url']), None)
        if previous:
            if (pub.get('collected_at') or '') <= (previous.get('evidence_last_collected_at') or ''):
                continue
            documents = [d for d in documents if d['document_id'] != previous['document_id']]
            chunks = [c for c in chunks if c['citation']['document_id'] != previous['document_id']]
        doc_id = identity(pub['url'])
        documents.append(dict(document_id=doc_id, state='ready', title=pub['title'],
            jurisdiction=pub.get('jurisdiction', 'unknown'), regulator=pub['publisher'], source_name=pub['publisher'],
            source_url=pub['url'], asset_classes=pub.get('asset_classes') or (['stablecoin'] if in_scope(pub) else [pub.get('topic', 'unknown')]), lifecycle_stage='unknown',
            document_type=pub.get('kind', 'Official announcement'), published_at=pub.get('published', ''),
            evidence_last_collected_at=pub.get('collected_at'), chunk_count=len(pub['chunks'])))
        for chunk in pub['chunks']:
            chunks.append(dict(chunk, citation=dict(document_id=doc_id, title=pub['title'],
                source_name=pub['publisher'], source_url=pub['url'])))
        urls.add(pub['url'])
    for document in documents:
        document['development_area'], document['publication_type'] = policy_labels(
            document.get('title'), document.get('document_type'))
    documents.sort(key=lambda d: d.get('published_at') or '', reverse=True)
    return filter_corpus(dict(documents=documents, chunks=chunks))
