# Feature name

Date: YYYY-MM-DD
Status: **Draft.** One of: Draft, In progress, Done, Blocked (say by what).

## Problem

Two sentences. Who is blocked, and by what.

## Goal

What is true when this is done. Say what a person can do, not how.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | The first open question | The answer, and the reason in a few words |

## Doctypes

Every doctype the feature touches, standard or custom. For each new doctype or custom field, the standard ones that were considered and why they do not work.

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Address` | Standard | The property | None |

## Data

New fields, settings, records and patches. Each also goes into `data-model.md`.

## Phases

Each phase is a thin slice through every layer (doctype, API, UI, test) that you can run and see. Do not build one layer at a time.

### Phase 1: the tracer bullet

- Build: what you build.
- Check automatically: the tests that prove it.
- Check by hand: what you do on `evergro.local` (v15) and what you see.

### Phase 2

## Tests

- Unit: each bug fix has a test. Revert the fix and confirm the test fails.
- Playwright: each user flow.

## Out of scope

What this spec does not do, so nobody adds it by accident.

## Open questions

None, or a numbered list. A decision taken without the owner says "assumed" and is listed in the decisions file of that day.

## Progress

- YYYY-MM-DD: Spec written.
