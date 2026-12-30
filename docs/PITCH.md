# Readpath: the pitch

**PDFs that read right for blind readers, with a score that says so before anyone listens.**

## The problem

A blind resident opens the county budget the night before a council hearing. The screen reader reads the left and
right columns line by line into one stream and the budget table as bare numbers. The file passes every machine
check: it is tagged, marked, has a language and a title. Reading order is the one thing no checker can verify, so
Acrobat marks it "needs manual check" and a person has to listen to every page.

The deadline makes this urgent. The ADA Title II web rule requires US state and local governments with 50,000 or
more people to make their web documents accessible by 26 April 2027. Smaller ones have until 26 April 2028 (Federal
Register 2026-07663). A 2026 study of 3,348 PDFs from 169 US governments found 19.1 percent pass even four basic
machine checks.

## The commodity

A tagged PDF whose structure tree makes a screen reader read the page in the right order, with headings, lists,
table headers and figure descriptions announced for what they are, while the page looks exactly as it did. Each
file comes with a score and the pages a person should still check.

## Why Bittensor

- **The hard part is measurable.** Validators build every test document from a secret seed, so they know the
  reading path before they send the file. No human listens and no model judges. On 200 fresh tasks the score
  separates a content-order tagger (0.678) from the best reference miner (0.974), while all of them pass the
  usual machine checks.
- **The long tail needs many solvers.** Every agency's PDFs come from a different template, scanner and authoring
  tool. Open competition puts many approaches on the hardest layouts at once. The score pays whoever reads
  them best.
- **Copying pays nothing.** Miners earn their lift over the free content-order baseline on the same file. Each
  miner gets a different document.

## Customers

| Who | What they buy | Why now |
| --- | --- | --- |
| ADA coordinators and web teams at US state and local governments | remediation of PDF backlogs, per page | the 2027 and 2028 Title II dates |
| University disability services offices | course readings and syllabi on request, fast | each file a student needs is fixed by hand today |
| PDF remediation vendors | an API backend that does the first pass and tells them which pages need a person | their price per page is set by review time |

## Pricing (plan)

Per page, from 0.40 USD at launch, with volume plans for agencies and vendors. Vendor surveys put manual
remediation near 4.70 USD for a simple page and 6.00 for a complex one, so the first pass and the review list cut
the part of the price that review time sets.

## Going to market

1. **Vendors first.** One API call per file, the tagged PDF and the list of pages to check. A vendor keeps its
   customer and its review staff and spends their time where the miners disagree.
2. **Public bodies through the vendors and cooperative purchasing,** then direct for the counties that ask.
3. **Universities** through a request form for disability services offices: a student's reading back the same day.
4. **Developers** through the open API and a CMS upload hook, so new documents are fixed when they are published.

## Economics beyond emissions

Customer fees are paid in USD. The plan routes a share of revenue to buy the subnet's alpha and reward the
miners whose files customers kept, so miners earn from demand as well as emissions. The subnet is worth more
as the backlog work grows.

## Roadmap to mainnet

| Step | What it proves |
| --- | --- |
| Testnet 819 (live) | public miners, a validator setting weights, the product API on the subnet |
| Scanned PDFs and forms | the next two document types every agency has |
| A vendor pilot on a real backlog | price, review time saved and the pages flagged |
| Mainnet registration with Bitstarter | a funded subnet with paying customers from the first day |

## Proof you can check

- The app: https://readpath.pages.dev/app/
- The API: https://readpath-api.zkasuran.dev/api/health
- The subnet: NetUID 819 on Bittensor testnet
- The benchmark: `python scripts/bench.py` (results in `docs/bench.json`)
- The mechanism and every attack it answers: `docs/MECHANISM.md`
