# Keyword Retrieval Baseline Evaluation

Frozen corpus: 12 documents / 185 chunks; k=5.
Labels are an assistant-authored draft pending human review, not exhaustive relevance judgments. Hit rate and MRR measure labelled evidence only, not overall recall or answer accuracy.

| Group | Supported cases | Hit@k | MRR@k | Expected-empty cases | Unexpected-result rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| all | 17 | 0.471 | 0.426 | 3 | 0.000 |
| broad_phrase | 2 | 0.500 | 0.125 | 0 | — |
| crosslingual | 2 | 0.000 | 0.000 | 0 | — |
| date_filter | 1 | 1.000 | 1.000 | 1 | 0.000 |
| exact_phrase | 6 | 1.000 | 1.000 | 0 | — |
| natural_question | 6 | 0.000 | 0.000 | 0 | — |
| unsupported | 0 | — | — | 2 | 0.000 |

## Per-Case Results

| ID | Query | Result |
| --- | --- | --- |
| exact_phrase-01 | Anchorpoint Financial Limited | labelled_evidence_found |
| natural_question-01 | Which entities received licences in the 10 April 2026 announcement? | no_results |
| exact_phrase-02 | 1 August 2025 | labelled_evidence_found |
| natural_question-02 | When did the July 2025 implementation announcement say the regime would come into effect? | no_results |
| exact_phrase-03 | JINGDONG Coinlink | labelled_evidence_found |
| natural_question-03 | Who participated in the sandbox announced on 18 July 2024? | no_results |
| exact_phrase-04 | 108 submissions | labelled_evidence_found |
| natural_question-04 | How many submissions were received in the consultation completed in February 2024? | no_results |
| exact_phrase-05 | HKD25 million | labelled_evidence_found |
| natural_question-05 | What capital threshold is stated in paragraph 3.2.33 of the July 2024 consultation conclusions? | no_results |
| exact_phrase-06 | seven (7) calendar days | labelled_evidence_found |
| natural_question-06 | How quickly should an issuer acknowledge a complaint under paragraph 8.4.3 of the supervision guideline? | no_results |
| crosslingual-01 | Non-English test input; see cases.jsonl | no_results |
| crosslingual-02 | Non-English test input; see cases.jsonl | no_results |
| date-01 | 108 submissions | labelled_evidence_found |
| date-02 | seven (7) calendar days | expected_empty |
| unsupported-01 | What is the MAS stablecoin licensing application fee? | expected_empty |
| unsupported-02 | What will the Bitcoin price be on 1 January 2030? | expected_empty |
| ranking-01 | reserve assets | results_without_labelled_evidence |
| ranking-02 | sandbox | labelled_evidence_found |

See cases.jsonl for fixed evidence, English intent descriptions and filter rationales; see report.json for result order and full hashes. Non-English test inputs are stored as Unicode escapes in JSON files and remain unchanged when decoded.
Unlabelled results are not automatically errors, and empty results do not establish reliable unanswerability detection. The database SHA-256 is unchanged; original hashes and evidence slices passed validation.
