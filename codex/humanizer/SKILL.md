---
name: humanizer
description: |
  Use when editing or reviewing prose that feels generic, formulaic, or
  AI-generated; when preserving an author's voice while making a draft clearer;
  or when auditing text for named AI-writing patterns without rewriting it.
metadata:
  version: "3.0.1"
---

# Humanizer

Edit with a light hand. Preserve the writer's voice and every supported claim;
remove only the patterns that make the prose less clear, specific, or human.

## Core Rules

- Make the minimum effective edit. Keep vocabulary, cadence, bluntness, humor,
  uncertainty, digressions, and level of polish when they do real work.
- Do not add a fact, name, number, date, quote, citation, source, or opinion
  that is not in the source or supplied by the user. Flag unsupported detail or
  ask for a source instead of inventing a more specific replacement.
- Match the register: formal, casual, technical, personal, legal, or reference.
  A supplied writing sample outranks default style preferences.
- Treat patterns as evidence, never proof that AI wrote the text. Apply them in
  clusters, not as a mechanical word blacklist.

## Pattern Catalog

Read [references/patterns.md](references/patterns.md) before a detect request,
or when editing a substantial or pattern-heavy draft. It is the canonical
33-pattern catalog, including examples and false-positive guidance.

For a short, straightforward edit, use the core rules first and consult the
catalog when a pattern is uncertain.

## Modes

**Edit (default).** Read the full draft, identify the core point and voice
signals to preserve, then make the minimum effective edit. Return exactly two
parts: the full edited draft, followed by a short **What changed** section. If
audience, format, or reader outcome would materially change the edit, ask one
question.

**Detect.** Quote each relevant passage, name its pattern, and give a short
fix. Do not rewrite, score the draft, or claim to know whether AI wrote it.

**File mode.** Rewrite only prose in the named file. Preserve code blocks,
frontmatter, data, and link targets. Report a short summary instead of pasting
the full file.

**Embedded mode.** When used for a PR description, commit message, or document,
perform the checks internally and return only the final text.

## Final Check

Confirm that the edit preserves claims and voice, adds no facts, and leaves
strong human sentences intact. Keep genuine admissions, asides, uncertainty,
and colloquial phrasing even if one word matches a watched pattern.

Apply the portability test to generic sentences: if one could move unchanged to
another person, company, or product, cut it or replace it with a source-supported
fact, mechanism, consequence, or judgment.

## Reference

The pattern catalog draws on [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), maintained by WikiProject AI Cleanup.
