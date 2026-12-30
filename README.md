# Readpath

**PDFs that read right for blind readers.** A screen reader often turns a two-column county budget into one
jumbled stream and its tables into bare numbers, while every accessibility checker says the file is fine.
Readpath fixes the file: miners on a Bittensor subnet tag the PDF so it is heard in the right order with real
headings, list items, table headers and chart descriptions. Validators score what the reader will hear, because
they built every test document themselves and know its reading path.

- **Fix a PDF:** https://readpath.pages.dev/app/
- **The site:** https://readpath.pages.dev/
- **Live API:** https://readpath-api.zkasuran.dev/api/health
- **Testnet subnet:** NetUID **819** on Bittensor testnet (`btcli subnets show 819 --network test`)

## What you get

Upload a PDF and get back the same pages, tagged for screen readers, with:

- the reading path drawn on each page, before and after, so you see the order a reader follows;
- the file read aloud before and after in your browser;
- a score from the miners that answered and a list of the pages a person should check, where the top miners
  disagree.

The page looks exactly as it did. Readpath only adds the structure a screen reader needs.

## Measured

On 200 fresh test documents (`scripts/bench.py`, seed 20261229, results in `docs/bench.json`):

| Tagger | Mean reading path score | Passes the four machine checks |
| --- | --- | --- |
| content order, the way basic auto-taggers work | 0.678 | 200 of 200 |
| reference layout miner (columns, lists, joins) | 0.767 | 200 of 200 |
| reference plus miner (adds artifacts, ruled tables, chart alt text) | **0.974** | 200 of 200 |
| the answer key | 1.000 | 200 of 200 |

Every tagger passes the checks an accessibility checker runs first (tagged, marked, language, title). Only the
reading path score tells them apart.

**On testnet (NetUID 819, 30 Dec 2026):** the validator's first scored round gave the plus miner 0.977, the layout
miner 0.797 and the content-order miner 0.607. A county budget sent through the public API came back tagged by the
plus miner with a score of 0.985 against 0.619 for content order.

## How it works

```mermaid
sequenceDiagram
    participant V as Validator
    participant M as Miner
    participant C as Chain
    V->>V: build a document from a secret seed, keep its reading path, draw it in a trap order
    V->>M: untagged PDF (signed for the miner's hotkey)
    M->>V: tagged PDF
    V->>V: gate: same text, same pixels
    V->>V: score the reading path, run the free baseline on the same file
    V->>C: weights from each miner's lift over the baseline
```

1. **The test documents.** `readpath/docgen` writes budgets, meeting minutes, public notices, course guides and
   service changes from a seeded random stream: one to three columns, headings at three levels, paragraphs that
   break across columns and pages, tables, charts drawn from known data, running headers and footers. The text is
   drawn in a trap order, so the order inside the file is not the reading order.
2. **The gate.** The tagged file must keep the same text operators and render to the same pixels. A miner cannot
   re-typeset the page into an easier one or hide an overlay.
3. **The score.** The validator walks the structure tree the way a screen reader does and compares it with the
   answer key: reading order 0.35, roles 0.20, grouping 0.15, table headers 0.10, PDF syntax 0.10, artifacts
   0.05, alt text 0.05.
4. **The weights.** A miner earns its lift over the content-order baseline on the same file, averaged per
   hotkey and squared, so copying a free tool earns nothing and the best reading path earns clearly more than a
   near copy. Weights go on chain through commit-reveal.
5. **Customer files.** The gateway sends a real PDF to the top three miners, returns the best file and compares
   the others with it page by page. Pages where they agree less than 0.85 are flagged for a person.

The full mechanism with every attack and what stops it: [`docs/MECHANISM.md`](docs/MECHANISM.md).

## Why it matters now

US state and local governments with 50,000 or more people must make their web documents accessible by
26 April 2027. Smaller ones have until 26 April 2028 (Federal Register 2026-07663). A 2026 study of 3,348 government
PDFs found 19.1 percent pass even four basic machine checks. Remediation vendors price a typical page between
about 4.70 and 6.00 USD. Reading order still needs a person to check it. Readpath measures that reading order
without a person. A subnet keeps many miners competing on the hardest layouts.

The plan for customers, pricing and the road to mainnet: [`docs/PITCH.md`](docs/PITCH.md).

## Run a miner

```sh
git clone https://github.com/zkdobby/readpath && cd readpath
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e ".[dev]"
btcli subnets register --netuid 819 -w <wallet> -H <hotkey> --network test
python -m neurons.miner --wallet <wallet> --hotkey <hotkey> --netuid 819 --network test \
    --port 8901 --strategy plus --serve --external-ip <your public IP>
```

A miner is a small web server that answers `POST /v1/remediate` for requests signed by a validator. The reference
strategies are `naive`, `layout` and `plus`. A competitive miner brings its own tagger. Validators, the local
network without a chain and every option: [`docs/RUNNING.md`](docs/RUNNING.md).

## API

The web app calls the gateway: samples, remediation of a sample or an uploaded PDF, page images with the reading
path, the tagged PDF and the live subnet state. Routes and shapes: [`docs/API.md`](docs/API.md).

## Repository

| Path | What it holds |
| --- | --- |
| `readpath/` | the generator, the reading path reader, the scorer, the reference taggers, weights and limits |
| `neurons/` | the miner and the validator |
| `gateway/` | the product API |
| `web/` | the site and the app (React 19, TypeScript, Vite, a strict content security policy) |
| `tests/` | unit, adversarial and property tests |
| `scripts/` | the benchmark, fixtures and testnet setup |
| `docs/` | mechanism, API, running notes and the benchmark results |

`./verify.sh` runs lint, the Python tests, the web typecheck, tests, build, the CSP check and the dependency audit,
and prints ALL GREEN when every check passes.

## Roadmap

- [x] Generator, reading path scorer and gate, measured on 200 tasks
- [x] Three reference miners and the validator on bittensor 11
- [x] Testnet subnet 819 with public miners and a validator setting weights
- [x] The app: fix a PDF, hear it before and after, see the subnet live
- [ ] Scanned PDFs (OCR before tagging)
- [ ] Forms and form fields
- [ ] A remediation vendor pilot on real backlogs
- [ ] Mainnet

## Licence

Source-available under `LicenseRef-zkasuran-SAND-1.0`: run it for any purpose, read it, benchmark it. See
[`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
