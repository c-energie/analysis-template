---
# The Codebook template. Copy this folder to codebooks/<name>/, then replace
# every placeholder below and in schema.json. research-runner reads it
# (`research-runner check-codebook codebooks/<name>` says whether it holds);
# its README, "`research-runner check-codebook`", is the contract, and an
# unknown key here is refused.
#
# MAJOR.MINOR: a change in meaning bumps MAJOR (and starts its Gold Units
# afresh), a wording fix bumps MINOR. Quoting is never needed: the reader takes
# the characters typed, so 1.10 is MINOR 10.
version: 1.0
# The built-in defaults, written out so a reader sees the bar. Raise one for
# the whole Codebook here; set one field's bar in schema.json's x-quality.
# min_alpha is never below 0.667, from any layer.
thresholds:
  min_gold: 0.90
  min_alpha: 0.80
  min_conformance: 0.90
  max_human_rows: 50
# Claude Code's aliases, meaning whichever model is current. Name an exact
# model only when a run must be compared across time.
models:
  primary: sonnet
  second: opus
  conformance: opus
# The most Units in one run, 1 to 2000.
unit_cap: 2000
# GitHub logins who may fill a `decision` on a row left for a human call.
adjudicators:
  - your-github-login
# The Conformance review checks the coding-fault baseline: beyond-text,
# invented-entity, default-neutral, missing-evidence, opponent-as-author.
# `off` switches one off by that name; `add` adds this Codebook's own, each a
# kebab-case name and a one-line rule. Delete the example if you have none.
faults:
  off: []
  add:
    - name: example-fault
      rule: Replace with a fault specific to this Codebook, in one line.
---

# Codebook name

One paragraph: what this Codebook codes, and from which documents. Say what one **Unit** is (a
document, a response, a decision) so a coder never has to guess where it starts and ends.

Everything below the front matter is what the coders read. Write it for a careful reader who
knows nothing of the project: a definition, the rules that decide hard cases, and worked examples.

## Fields

One section per field in `schema.json`, by its name. The examples below show one field of each
type; replace them with this Codebook's own.

### example_category

What the category records. Define every allowed value, in the order `schema.json` lists them:

- `value_a`: when it applies.
- `value_b`: when it applies.
- `unclear`: the Unit settles nothing. This is a finding, not a default.

#### Decision rules

- When two values both seem to fit: which wins, and why.
- What the coder must never infer from outside the text.

#### Worked example

> A short quoted passage from a made-up Unit.

is `value_a`, because the rule above says so.

### example_flag

A `boolean`: what true means, and that false means the text says otherwise or says nothing.

#### Decision rules

- What counts as the text saying so.

#### Worked example

> A short quoted passage.

is `true`.

### example_count

A `number`: what is counted or measured, in which unit, and how a range or an estimate is coded.

#### Decision rules

- How to code "about", "over" and "up to".

#### Worked example

> A short quoted passage.

is `12`.

### example_entity

An `entity-id`: which kind of entity, and the id form (`prefix:<slug>`). Only an entity the text
names; leave an optional field empty rather than inferring one.

#### Decision rules

- How to tell the author from an entity the text only mentions.

#### Worked example

> A short quoted passage.

is `prefix:example-slug`.

### example_text

A `text` field: what to write, how long, and in whose words. Text is spot-checked by a human and
never gated; if analysis needs a gated answer, add a closed companion field beside it.

#### Decision rules

- Quote the author where possible; never paraphrase a quoted opponent as the author.

#### Worked example

> A short quoted passage.

is "One sentence in the author's words."

## How to read the scores

> **How to read the scores.** For a maintainer reading a run's report.
>
> - **Agreement (Krippendorff's alpha)**, per field: how far two coders, working blind, agree
>   beyond what chance would give. 1 is perfect agreement and 0 is no better than chance. At
>   least 0.80 is reliable; 0.667 to 0.80 is tentative, enough for a provisional conclusion only;
>   below 0.667 supports no conclusion, and no setting can allow it (Krippendorff, *Content
>   Analysis: An Introduction to Its Methodology*, 4th ed., 2019, ch. 12).
> - **Gold score**, per field: the share of **Gold Units**, whose answers a maintainer has
>   confirmed, that the coder got right. The bar is `min_gold`, 0.90 unless this Codebook says
>   otherwise. Before any Gold is confirmed it is "not run", never a pass.
> - **Conformance score**, per field: the share of sampled Units in which a separate reviewer,
>   checking the coding against this Codebook's decision rules and its coding faults, found no
>   fault. The bar is `min_conformance`, 0.90 unless this Codebook says otherwise.
> - **Lowered threshold**: a bar set looser than this Codebook's own, by a field's `x-quality` or
>   for one run. It is allowed, but the report flags it and the run needs a maintainer's approval
>   to merge.
> - **Below threshold**: the run missed a bar on at least one field. Its codings are kept, but
>   they do not become current values; fix the Codebook or the coding and run again.
