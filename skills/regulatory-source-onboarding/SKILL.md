---
name: regulatory-source-onboarding
description: Add, review, or update an official regulatory data source for the virtual-asset monitoring project. Use this skill when implementing a new regulator collector, adding a jurisdiction, registering a source, or deciding how an official regulatory website should be ingested.
---

# Regulatory Source Onboarding

Use this skill whenever a new regulatory, government, or official policy source is added to the project.

The project monitors regulatory and market developments related to virtual assets and digital currencies across multiple jurisdictions.

Data quality, provenance, reliability, and auditability are more important than maximizing the number of sources.

## Core Principle

Prefer authoritative primary sources over secondary reporting.

Recommended source priority:

1. Official regulator or government publication
2. Official legislation or government gazette
3. Official consultation paper or policy document
4. Official regulator announcement, speech, or statement
5. Official market or statistical data
6. Reputable secondary news
7. Other sources only when clearly justified

For regulatory claims, the primary source should be treated as the canonical source whenever available.

## Core Rules

When onboarding a source:

- Do not invent URLs.
- Do not invent APIs.
- Do not assume that an RSS feed exists.
- Do not fabricate publication metadata.
- Do not bypass authentication.
- Do not bypass anti-bot mechanisms.
- Do not use aggressive crawling.
- Do not use search-engine result URLs as canonical sources.
- Do not silently replace primary sources with secondary reporting.
- Do not claim that a source is implemented until the collector and tests actually work.

Unknown information should remain unknown rather than being guessed.

## Workflow

### 1. Inspect the source

Determine:

- official organization name
- jurisdiction
- regulator abbreviation
- official base URL
- relevant publication section
- supported document types
- expected asset coverage
- whether the source provides:
  - HTML pages
  - PDF documents
  - RSS or Atom feeds
  - JSON or API endpoints
  - sitemaps
  - pagination

Do not assume an API or RSS feed exists.

Do not invent endpoints.

If internet access is available, verify the source using the official live website.

If internet access is unavailable:

- do not invent selectors
- do not invent URLs
- do not pretend live scraping was tested
- clearly document the missing verification step

### 2. Determine the collection strategy

Prefer the most stable available mechanism in roughly this order:

1. official structured API
2. official RSS or Atom feed
3. official JSON endpoint
4. stable structured HTML listing
5. official sitemap
6. individual publication page discovery

Prefer structured sources over fragile scraping.

Do not use brittle CSS selectors if more stable semantic selectors are available.

Do not use browser automation unless simpler public access mechanisms are unavailable and browser automation is clearly justified.

### 3. Register the source

Add the source to:

`config/sources.yaml`

A source entry should normally include:

- id
- name
- jurisdiction
- regulator
- source_type
- base_url
- enabled
- collector
- asset_focus
- notes

Use canonical names consistently.

Example structure:

    sources:
      - id: hkma
        name: Hong Kong Monetary Authority
        jurisdiction: Hong Kong
        regulator: HKMA
        source_type: primary_regulator
        base_url: "https://..."
        enabled: true
        collector: hkma
        asset_focus:
          - stablecoin
          - cbdc
        notes: "Official regulatory source"

Do not fabricate values.

If the correct endpoint is not yet verified, keep the source disabled or add an explicit TODO.

Example:

    enabled: false
    notes: "TODO: verify official publication endpoint"

### 4. Implement the source-specific collector

Source-specific collectors should live under:

`src/virtual_asset_agent/collectors/`

Example:

`src/virtual_asset_agent/collectors/hkma.py`

The collector should discover documents and return structured intermediate records.

Keep source-specific collection logic separate from:

- generic parsing
- text cleaning
- normalization
- persistence
- LLM summarization
- RAG
- embeddings
- downstream agent reasoning

### 5. Preserve provenance

Every discovered document must preserve provenance.

At minimum retain:

- canonical source URL
- source name
- source type
- regulator
- jurisdiction
- collection timestamp

When available, also retain:

- publication date
- update date
- document type
- original title

Never replace an original source URL with:

- a Google search URL
- a tracking redirect
- a secondary news URL
- an unofficial mirror

### 6. Handle dates carefully

Distinguish between:

- published_at
- updated_at
- collected_at

Definitions:

published_at:
The date the source officially published the document.

updated_at:
The date the source updated the document, if explicitly available.

collected_at:
The time when the ingestion system retrieved the document.

Never substitute collected_at for published_at.

If the publication date cannot be determined reliably, leave it null.

Do not infer publication dates from unrelated page elements.

### 7. Handle document types

Map source-specific labels into the project's constrained taxonomy where possible.

Recommended values:

- press_release
- consultation_paper
- circular
- guideline
- speech
- legislation
- policy_statement
- enforcement_notice
- market_update
- other

Map conservatively.

If the source explicitly labels a document as a consultation paper, map it to:

`consultation_paper`

If the category is unclear, use:

`other`

Do not guess aggressively.

### 8. Handle asset coverage

The initial project taxonomy may include:

- stablecoin
- cryptocurrency
- tokenized_security
- rwa
- cbdc

A source may declare one or more expected areas of relevance in `sources.yaml`.

Example:

    asset_focus:
      - stablecoin
      - cbdc

This describes likely source coverage.

It does not mean that every document from that source belongs to those asset classes.

Document-level classification should happen separately.

### 9. Follow responsible HTTP behavior

Collectors should use responsible network behavior.

Use:

- explicit request timeout
- reasonable retry policy
- clear User-Agent
- conservative request frequency
- standard HTTP error handling

Do not:

- make excessive concurrent requests
- ignore repeated server errors
- bypass CAPTCHA
- bypass authentication
- rotate identities to avoid blocking
- scrape protected areas

If the source blocks automated access, document the limitation.

Do not attempt circumvention.

### 10. Handle HTML sources carefully

For HTML publication pages, prefer stable elements such as:

- semantic headings
- article containers
- publication metadata
- canonical URLs
- structured metadata

Avoid brittle selectors such as:

`div:nth-child(7) > div:nth-child(2)`

when more meaningful selectors exist.

Collector tests should use saved HTML fixtures where practical.

### 11. Handle PDF sources carefully

If a publication links to a PDF, preserve:

- PDF URL
- parent publication URL if applicable
- publication title
- publication date

Pass PDF content to the generic PDF parsing layer.

Do not implement OCR inside the source collector.

If a PDF is image-only and cannot be parsed using the current pipeline:

- log the failure
- preserve metadata
- document the limitation

### 12. Prevent duplicates

The same document must not be inserted repeatedly.

Prefer stable identifiers based on:

1. official publication ID, if available
2. canonical source URL
3. another stable source-specific identifier

Do not deduplicate solely based on title similarity.

Two legitimate documents may have similar titles.

### 13. Handle errors explicitly

The collector should log errors rather than hiding them.

Examples:

- HTTP request failure
- timeout
- invalid response
- missing document body
- metadata parsing failure
- PDF extraction failure
- unexpected page structure

Each error should include enough context to debug the problem.

Prefer logging:

- source
- URL
- processing stage
- error message

Do not silently return empty data when parsing fails.

### 14. Add tests

Every newly onboarded source should include tests where practical.

Tests should cover:

- publication discovery
- URL extraction
- metadata parsing
- date parsing
- document normalization
- duplicate handling
- malformed input

Prefer local fixtures for unit tests.

Example structure:

`tests/fixtures/hkma/listing.html`

`tests/fixtures/hkma/article.html`

Tests should not depend entirely on the live website.

Live-site tests may exist separately as integration tests.

### 15. Update documentation

After onboarding a source, update:

`docs/source_registry.md`

Document:

- source name
- jurisdiction
- source type
- implementation status
- collection method
- supported document types
- known limitations

Example table:

| Source | Jurisdiction | Type | Status | Method |
|---|---|---|---|---|
| HKMA | Hong Kong | Primary regulator | Implemented | HTML |
| MAS | Singapore | Primary regulator | Planned | TBD |

Do not mark a source as Implemented unless it has actually been tested.

## Canonical Metadata Standards

### Jurisdiction

Use canonical jurisdiction names consistently.

Examples:

- Hong Kong
- Singapore
- United States
- United Kingdom
- European Union
- Japan
- Australia
- Mainland China
- India
- United Arab Emirates

Do not mix variants such as:

- US
- USA
- U.S.
- United States of America

inside normalized records.

### Regulator

Use canonical regulator abbreviations where appropriate.

Examples:

- HKMA
- SFC
- MAS
- SEC
- CFTC

Keep the full organization name in the source registry.

### Source Type

Recommended initial values:

- primary_regulator
- government
- legislation
- market_data
- secondary_news

For the current MVP, prioritize:

`primary_regulator`

## Definition of Done

A regulatory source is considered onboarded only when all relevant items below are complete.

- [ ] Official source has been verified
- [ ] Correct jurisdiction is recorded
- [ ] Correct regulator identity is recorded
- [ ] Collection method has been selected
- [ ] Source entry exists in `config/sources.yaml`
- [ ] Source-specific collector exists
- [ ] Collector discovers real documents
- [ ] Canonical URLs are preserved
- [ ] Publication dates are handled correctly
- [ ] Source metadata is normalized
- [ ] Documents can enter the common processing pipeline
- [ ] Duplicate ingestion is prevented
- [ ] Network failures are logged
- [ ] Parsing failures are logged
- [ ] Unit tests exist
- [ ] Local fixtures exist where appropriate
- [ ] `docs/source_registry.md` is updated
- [ ] Known limitations are documented

If one or more important items are incomplete, report the source as partially implemented rather than complete.

## Expected Completion Report

After onboarding a source, provide a concise report with the following sections.

### Source

Include:

- source name
- full organization name
- jurisdiction

### Implementation

Describe:

- collection mechanism
- publication page used
- document types supported
- files created or changed

### Validation

Report:

- tests executed
- number of tests passed
- live smoke-test result if available

### Data Quality

Confirm:

- canonical URLs preserved
- publication dates preserved
- duplicate handling verified

### Known Limitations

List any current limitations.

### Recommended Next Step

Recommend the smallest useful next source or improvement.

## Project-Specific Guidance

For the current project stage, prioritize official sources relevant to:

- Hong Kong
- Singapore
- United States

with initial emphasis on:

- stablecoins

Likely early sources include:

- HKMA
- SFC
- MAS
- SEC
- CFTC

Do not implement all of them simultaneously.

Prefer this sequence:

one source fully working
→ validate architecture
→ second source
→ identify reusable logic
→ refactor only when justified

A single reliable end-to-end source is more valuable than five incomplete collectors.