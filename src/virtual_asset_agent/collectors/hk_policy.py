"""FSTB policy listings and stablecoin-relevant consultation PDFs."""
import io
import re
from datetime import datetime
from urllib.parse import urljoin, urlsplit, urldefrag

from bs4 import BeautifulSoup
from pypdf import PdfReader

from .hk_channels import STABLE, OutsideScope

SUBJECT = re.compile(r'stablecoins?|virtual assets?|digital assets?', re.I)


def policy_link(base, href):
    url = urldefrag(urljoin(base, href))[0]
    parts = urlsplit(url)
    if (parts.scheme != 'https' or parts.hostname != 'www.fstb.gov.hk'
            or not parts.path.startswith('/fsb/en/publication/consult/')):
        return None
    return url


def policy_listing(content, page_url):
    soup = BeautifulSoup(content, 'html.parser')
    heading = soup.select_one('h1')
    if not heading or heading.get_text(' ', strip=True) != 'Consultation / Policy Papers':
        raise ValueError('FSTB policy listing layout changed')
    found = {}
    for a in soup.select('a[href]'):
        title = a.get_text(' ', strip=True)
        url = policy_link(page_url, a['href'])
        if url and SUBJECT.search(title):
            found[url] = dict(url=url, title=title, listing_url=page_url)
    if not found or len(found) > 50:
        raise ValueError('Unexpected FSTB policy candidate count')
    return list(found.values())


def policy_news_listing(content, page_url):
    soup = BeautifulSoup(content, 'html.parser')
    heading = soup.select_one('h1')
    if not heading or heading.get_text(' ', strip=True) != 'Press Releases':
        raise ValueError('FSTB press archive layout changed')
    found = {}
    for a in soup.select('a[href]'):
        title = a.get_text(' ', strip=True)
        if not SUBJECT.search(title):
            continue
        url = urldefrag(urljoin(page_url, a['href']))[0]
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.hostname != 'www.info.gov.hk'
                or not re.fullmatch(r'/gia/general/\d{6}/\d{2}/P\d+(?:p)?\.htm', parsed.path)):
            raise ValueError('Unexpected official policy announcement URL')
        url = re.sub(r'p\.htm$', '.htm', url)
        found[url] = dict(url=url, title=title, listing_url=page_url)
    if len(found) > 100:
        raise ValueError('FSTB policy announcement count exceeds bound')
    return list(found.values())


def policy_documents(content, page_url, listing_url):
    soup = BeautifulSoup(content, 'html.parser')
    heading = soup.select_one('h1')
    if not heading or not SUBJECT.search(heading.get_text(' ', strip=True)):
        raise ValueError('FSTB consultation page heading changed')
    title = heading.get_text(' ', strip=True)
    found = {}
    for a in soup.select('a[href]'):
        url = policy_link(page_url, a['href'])
        label = a.get_text(' ', strip=True)
        if url and urlsplit(url).path.lower().endswith('.pdf') and 'consultation' in label.lower():
            found[url] = dict(url=url, title=f'{label}: {title}', listing_url=listing_url,
                              publication_page=page_url,
                              kind='Consultation conclusions' if 'conclusion' in label.lower() else 'Consultation paper')
    if not found or len(found) > 10:
        raise ValueError('FSTB consultation PDF links missing or exceed bound')
    return list(found.values())


def policy_pdf_metadata(content, candidate):
    pdf = PdfReader(io.BytesIO(content))
    if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 300:
        raise ValueError('Unsupported policy PDF')
    pages = [page.extract_text() or '' for page in pdf.pages]
    if not STABLE.search('\n'.join(pages)):
        raise OutsideScope('No stablecoin relevance in policy PDF body')
    lines = [line.strip() for line in pages[0].splitlines() if line.strip()]
    anchor = next((line for line in lines if SUBJECT.search(line)), None)
    if not anchor:
        raise ValueError('Policy subject missing from PDF cover')
    result = dict(title=candidate['title'], title_evidence=anchor, title_origin='publisher listing',
                  format='pdf', published='', published_precision='unknown',
                  kind=candidate.get('kind', 'Consultation paper'))
    pattern = r'(?:\d{1,2}\s+)?(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+20\d{2}'
    dates = list(dict.fromkeys(line for line in lines[:16] if re.fullmatch(pattern, line)))
    if len(dates) == 1:
        raw = dates[0]
        day = raw[0].isdigit()
        value = datetime.strptime(raw, '%d %B %Y' if day else '%B %Y')
        result.update(published=value.strftime('%Y-%m-%d' if day else '%Y-%m'),
                      published_precision='day' if day else 'month', date_evidence=raw)
    return result
