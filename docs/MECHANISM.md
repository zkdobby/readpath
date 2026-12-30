# The Readpath incentive mechanism

**The commodity:** a tagged PDF whose structure tree makes a screen reader read the page in the right order,
with headings, lists, table headers and figure descriptions announced for what they are, while the page looks
exactly as it did.

**Why a validator can score it:** the validator builds every test document itself, so it knows the reading path
before it sends the file. No human listens and no model judges.

## One round

```mermaid
sequenceDiagram
    participant V as Validator
    participant M as Miner
    participant C as Chain
    V->>V: seed = sha256(secret, round, uid)
    V->>V: build a document, keep its reading path, draw it in a trap order
    V->>M: untagged PDF (btauth/1 signed for the miner hotkey)
    M->>V: tagged PDF
    V->>V: gate (same text operators, same pixels), then score the reading path
    V->>V: run the free baseline on the same file
    V->>V: EMA of (score - baseline) per hotkey
    V->>C: weights = positive EMA squared, normalised (burn to owner when nobody beats the baseline)
```

## The task generator

`readpath/docgen` writes budgets, meeting minutes, public notices, course guides and service changes from a seeded
random stream: one to three columns, headings at three levels, paragraphs that break across columns and pages,
bulleted lists, ruled tables with column and row headers, bar charts with labels, running headers and page numbers.
Fonts, sizes, margins, gutters and line spacing vary per task. Some lines are split into several text objects.

Then the generator draws each page in a trap order: rows across columns, columns right to left, shuffled blocks,
tables column by column, artifacts first. One task in eight is drawn in reading order as a control, so a miner that
assumes content order is always wrong loses there.

## The gate

A returned file scores 0 unless it shows what the task showed:

| Check | Why |
| --- | --- |
| same page count and page boxes | no re-layout |
| same multiset of text operators (position, font, size, bytes) | no re-typesetting into an easier document, no added or removed text |
| same pixels at 36 dpi (at most 0.2 percent differ by more than 32 levels) | no hidden overlays, no changed graphics |
| parses inside the ceilings in `readpath/limits.py`, in a sandbox with a memory cap and a deadline | a hostile file costs the miner, never the validator |

## The score

| Part | Weight | What it measures |
| --- | --- | --- |
| order | 0.35 | ordered pairs and adjacent pairs of the heard sequence against the true reading path, times a penalty for lines read twice |
| roles | 0.20 | each line announced with the right role: heading level, paragraph, list item, header cell, data cell, figure |
| grouping | 0.15 | B-cubed F1 of lines into elements: a paragraph is one paragraph, a cell is one cell |
| tables | 0.10 | rows, table membership and header scope (Column or Row) |
| artifacts | 0.05 | running headers and page numbers marked as artifacts, so they are not read |
| alt | 0.05 | the figure's alt text names the chart title, the largest bar and its value |
| syntax | 0.10 | PDF/UA basics: marked, language, title shown, ParentTree consistent, all content tagged, figures with alt |

Parts that a document does not contain are left out and the weights renormalise. `ActualText` that does not match
the content it covers replaces that content, so a miner cannot paper over a wrong reading with a label.

## Measured on 200 fresh tasks (`scripts/bench.py`, seed 20261229)

| Tagger | Mean score | Passes the four machine checks |
| --- | --- | --- |
| baseline: content order, the way basic auto-taggers work | 0.678 | 200 of 200 |
| reference layout miner (columns, lists, joins) | 0.767 | 200 of 200 |
| reference plus miner (adds artifacts, tables, chart alt text) | **0.974** | 200 of 200 |
| the answer key itself | 1.000 | 200 of 200 |

Every tagger passes the checks an accessibility checker runs first (tagged, marked, language, title). Only the
reading path score tells them apart.

## From scores to weights (`readpath/weights.py`)

- Per task, a miner earns `score - baseline`, where the baseline is the content-order tagger run by the validator
  on the same file. Copying a free tool earns zero.
- An exponential moving average per hotkey (step 0.08). A new hotkey on a UID starts from zero.
- A miner needs 5 scored tasks before it can earn. Weights are the positive averages squared, then normalised, so
  the best reading path earns clearly more than a near copy.
- When no miner beats the baseline, the weight goes to the owner UID and is burned.

In a local run of 10 rounds with the three reference strategies as miners, the naive miner ended at an average lift
of 0.000 and weight 0, the layout miner at 0.057 and weight 0.107, the plus miner at 0.163 and weight 0.893.

## Attacks and what stops them

| Attack | Defence | Where |
| --- | --- | --- |
| look up or memorise answers | every task is generated from a secret seed per round and miner | `neurons/validator.py`, `readpath/docgen` |
| re-typeset the document into an easier one | text operator multiset and pixel gate | `readpath/score.py` `gate` |
| hide an overlay or change graphics | pixel gate | `readpath/score.py` `render_diff` |
| tag in content order, the free answer | reward is lift over that baseline on the same file | `readpath/weights.py` |
| assume content order is always wrong | control tasks drawn in reading order | `readpath/docgen/layout.py` |
| ActualText that hides the real content | mismatched ActualText removes the lines it covers | `readpath/score.py` |
| read lines twice to cover both orders | duplicate penalty on order | `readpath/score.py` `order_score` |
| copy another miner's answer | each miner gets a different document | `neurons/validator.py` `task_seed` |
| sybil copies of one model | squared weights split among identical copies, registration burn per hotkey | `readpath/weights.py` |
| weight copying by validators | private tasks plus commit-reveal through `bt.set_weights` | chain hyperparameter |
| malformed PDF to crash or stall a validator | ceilings, cycle-safe tree walk, forked sandbox with memory cap and deadline | `readpath/limits.py`, `readpath/reader.py`, `readpath/sandbox.py` |
| treat customer files differently from tasks | customer files are re-saved the same way as tasks before they are sent | `readpath/pdfio.py` `normalise_upload` |

## Customer files

A customer file has no answer key. The gateway sends it to the top three miners by moving average, keeps the
answers that pass the gate, returns the top miner's file and compares the others with it page by page. Pages where
they agree less than 0.85 are flagged for a person to check.
