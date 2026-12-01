---
name: regulatory-data-pipeline
description: Implement, modify, or review the regulatory ingestion pipeline for this virtual-asset project. Use this when working on collectors, parsers, text cleaning, normalization, SQLite persistence, CLI ingestion, or end-to-end data flow.
---

# Regulatory Data Pipeline

Use this skill for work on the project's ingestion and preprocessing pipeline.

The current priority is a small, reliable functional POC.

Do not expand the architecture unnecessarily.

## Intended Pipeline

Official Source
    ↓
Collector
    ↓
Raw Document
    ↓
Parser
    ↓
Cleaning
    ↓
Normalization
    ↓
Validation
    ↓
SQLite

Future components such as RAG, embeddings, agents, and dashboards are downstream and should not be mixed into this pipeline unless explicitly requested.

## Engineering Rules

### Separation of concerns

Keep these responsibilities separate:

- source configuration
- network fetching
- document discovery
- content parsing
- text cleaning
- metadata normalization
- validation
- persistence

Avoid large classes that perform all stages.

### Deterministic first

Use deterministic extraction for:

- title
- URL
- dates
- regulator
- jurisdiction
- document type where explicitly labelled
- source metadata

Do not call an LLM to extract information that can be obtained reliably from page structure or source configuration.

### Raw vs processed data

Preserve enough information to debug ingestion.

Raw source material should not be destructively overwritten by normalized content.

Prefer a conceptual distinction between:

data/raw/
and
data/processed/

The exact implementation may differ if storage architecture changes.

### Idempotency

Running the same collection command multiple times must not create duplicate database rows.

Use a stable deterministic document identity.

A canonical URL-based hash is acceptable if the URL is stable.

If the source provides a stable publication identifier, consider using it.

### Failure isolation

Failure in one document should not terminate all source ingestion unless continuing would corrupt data.

Failure in one source should not terminate collection of unrelated sources.

Log:

- source
- URL
- stage
- error type
- useful diagnostic information

Do not silently swallow errors.

### HTTP behavior

Use:

- reasonable timeout
- clear User-Agent
- limited retries
- conservative request frequency

Do not implement aggressive crawling.

Do not bypass rate limits or bot protections.

### HTML parsing

Generic HTML processing should:

- remove scripts
- remove styles
- normalize whitespace
- retain meaningful paragraph order
- avoid deleting substantive regulatory text

Do not overfit generic parsers to one regulator.

### PDF parsing

For v0.1:

- support text-based PDFs
- do not implement OCR unless explicitly requested
- warn clearly when no extractable text exists

### Text cleaning

Preserve:

- legal references
- dates
- numbered sections
- important headings
- monetary values
- named entities

Avoid aggressive rewriting.

The cleaner should normalize rather than summarize.

### Persistence

For the current POC, SQLite is preferred.

Keep storage APIs abstract enough that PostgreSQL migration is possible later.

Do not add PostgreSQL or pgvector merely for future-proofing.

## Required Validation

After modifying the pipeline:

1. run unit tests
2. run relevant parser tests
3. run storage duplicate tests
4. run one end-to-end smoke test if network access is available
5. inspect at least one persisted normalized record
6. verify source URL and provenance
7. report limitations

## Anti-patterns

Avoid:

- fake sample success being presented as live success
- invented source URLs
- hardcoded absolute local paths
- selectors copied without validation
- catching `Exception` everywhere without useful handling
- mixing scraper logic into database code
- generating summaries during ingestion
- adding LangChain/LangGraph for ordinary ETL
- creating unused abstraction layers

## Final Output

When completing pipeline work, report:

- what changed
- files changed
- how to run it
- tests executed
- smoke-test result
- number of records observed, if applicable
- known limitations