"""Daily discovery and channel freshness; historical backfill remains separate."""
import json
from datetime import datetime, timezone


def freshness(channel, now=None, max_age_hours=30):
    now = now or datetime.now(timezone.utc)
    if channel.get('status') in ('failed', 'partial_failure', 'incomplete'):
        return 'Needs attention'
    value = channel.get('last_success_at')
    if not value:
        return 'Not verified'
    try:
        checked = datetime.fromisoformat(value.replace('Z', '+00:00'))
        age = (now - checked).total_seconds()
    except (ValueError, TypeError):
        return 'Not verified'
    return 'Checked recently' if 0 <= age <= max_age_hours * 3600 else 'Overdue'


def collect_daily(root, db_path=None):
    from hk_discovery import discover_hk
    results = discover_hk(root, daily=True)
    report = json.loads((root / 'data/ingestion/hk_stablecoins/discovery_report.json').read_text(encoding='utf-8'))
    channels = report.get('channels', [])
    counts = {key: sum(r.get('status') == key for r in results) for key in ('created', 'reused', 'failed')}
    incomplete = any(c.get('status') != 'success' for c in channels)
    return dict(status='partial_failure' if incomplete or counts['failed'] else 'success',
                mode='daily', counts=counts, results=results,
                remaining=sum(c.get('pending_beyond_batch', 0) for c in channels))
