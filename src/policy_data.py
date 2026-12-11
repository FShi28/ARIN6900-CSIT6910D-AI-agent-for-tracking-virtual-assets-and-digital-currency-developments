"""Document-type labels for official policy evidence, not legal-effect findings."""
import re


def policy_labels(title, kind=''):
    text = f'{title or ""} {kind or ""}'.casefold()
    if re.search(r'consultation conclusions?|conclusion of discussion|conclusion to.*discussion', text):
        return 'Policy', 'Consultation conclusions'
    if 'policy statement' in text:
        return 'Policy', 'Policy statement / announcement'
    if re.search(r'consultation|discussion paper|legislative proposal', text):
        return 'Policy', 'Consultation / proposal'
    if re.search(r'\blcq\d+|legislative council reply', text):
        return 'Policy', 'Legislative Council reply'
    if re.search(r'speech|remarks|regulator commentary', text):
        return 'Policy', 'Policy speech / commentary'
    if 'sandbox' in text:
        return 'Policy', 'Policy initiative / sandbox'
    if re.search(r'circular|guideline|ordinance|gazettal|\bbill\b|licensing guidance|transitional guidance', text):
        return 'Regulation', kind if kind and kind.lower() not in ('government announcement', 'regulatory publication') else 'Regulatory publication / announcement'
    return 'Official update', kind or 'Official announcement'
