"""Shared display/evidence scope: stablecoins, CBDCs and tokenised real assets."""
import html
import re

SCOPE_VERSION = 'non-cryptocurrency-v1'
ALLOWED = re.compile(
    r'\bstable[ -]?coins?\b|\b(?:USDC|USDT|DAI|USD1)\b|稳定币|穩定幣|'
    r'\bCBDCs?\b|central bank digital currenc|\be[ -]?(?:HKD|CNY)\b|'
    r'\b(?:mBridge|Aurum|Ensemble)\b|digital (?:yuan|renminbi|euro)|'
    r'\bRWA\b|real[ -]world assets?|\btokeni[sz](?:ation|ed|ing)\b', re.I)
CRYPTOCURRENCY = re.compile(
    r'\bcrypto(?:currenc(?:y|ies)|[ -]?assets?)?\b|\b(?:Bitcoin|BTC|Ethereum|Ether|ETH|'
    r'Solana|SOL|XRP|Dogecoin|DOGE|Litecoin|LTC|Cardano|ADA|BNB|TRON|TRX|'
    r'altcoins?|meme[ -]?coins?|NFTs?)\b|non[ -]fungible tokens?|加密货币|加密貨幣|比特币|比特幣|以太坊', re.I)


def text_value(value):
    if isinstance(value, (list, tuple, set)):
        value = ' '.join(str(v) for v in value)
    return html.unescape(str(value or '')).replace('_', ' ')


def included(record):
    """Reject cryptocurrency subjects even when stale metadata says Stablecoins.

    A stablecoin/CBDC/RWA document may mention other assets as background; its
    primary title and asset labels determine scope before body-only matches.
    Generic digital-asset labels never admit unrelated financial/AI headlines.
    """
    title = text_value(record.get('title'))
    labels = ' '.join(text_value(record.get(k)) for k in ('topic', 'asset_classes', 'asset_class'))
    if CRYPTOCURRENCY.search(title + ' ' + labels):
        return False
    if ALLOWED.search(title):
        return True
    body = ' '.join(text_value(record.get(k)) for k in ('text', 'note', 'summary', 'description'))
    body += ' ' + ' '.join(text_value(c.get('text')) for c in record.get('chunks', []) if isinstance(c, dict))
    if body.strip():
        return bool(ALLOWED.search(body)) and not CRYPTOCURRENCY.search(body)
    return bool(ALLOWED.search(labels))


def filter_corpus(data):
    by_document = {}
    for chunk in data['chunks']:
        doc_id = chunk.get('citation', {}).get('document_id') or chunk.get('document_id')
        by_document.setdefault(doc_id, []).append(chunk)
    documents = [d for d in data['documents']
                 if included(dict(d, chunks=by_document.get(d['document_id'], [])))]
    ids = {d['document_id'] for d in documents}
    return dict(documents=documents, chunks=[c for c in data['chunks']
                if (c.get('citation', {}).get('document_id') or c.get('document_id')) in ids])
