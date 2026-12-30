# Security and the threat model

Readpath pays strangers for files and parses files from strangers. Every row below names the attacker, the attack,
the defence, the file that holds it and the test that proves it. `./verify.sh` runs every test listed here.

## Miners gaming the score

| Attack | Defence | Where | Test |
| --- | --- | --- | --- |
| Re-typeset the task into an easier document | the gate compares the multiset of text operators (position, font, size, bytes) | `readpath/score.py` `gate` | `test_gate_rejects_retypeset_document` |
| Change or add words | same multiset check | `readpath/score.py` | `test_gate_rejects_changed_text` |
| Draw an overlay or change graphics | coarse render of every page must match the task (0.2 percent pixel budget) | `readpath/score.py` `render_diff` | `test_gate_rejects_added_drawing` |
| Reorder text objects into reading order (a legitimate fix) | allowed: same operators, same pixels | `readpath/score.py` | `test_reordering_text_objects_is_allowed` |
| Cover a wrong reading with ActualText | ActualText that does not match its content removes that content from the heard path | `readpath/score.py` | `test_actualtext_cannot_replace_content` |
| Reference lines twice to satisfy two orders | first hearing counts, duplicates scale the order part down | `readpath/score.py` `order_score` | `test_reading_lines_twice_is_penalised` |
| Read running headers and page numbers aloud | artifact part scores heard artifacts 0 | `readpath/score.py` | `test_artifact_lines_must_not_be_heard` |
| Return the untagged file | scores below 0.2 | `readpath/score.py` | `test_untagged_input_scores_low` |
| Run the free content-order tagger | reward is the lift over that same baseline, so it earns 0 | `readpath/weights.py` | `test_weights_pay_only_for_lift_over_baseline` |
| Nobody beats the free tagger | weight goes to the owner UID and is burned | `readpath/weights.py` | `test_weights_burn_when_nobody_beats_baseline` |
| Take over a UID and inherit its average | a new hotkey on a UID starts from zero | `readpath/weights.py` | `test_new_hotkey_on_a_uid_starts_from_zero` |
| Copy another miner's answer | every miner gets its own document from `sha256(secret, round, uid)` | `neurons/validator.py` `task_seed` | `test_task_seeds_differ_per_miner_and_round` |
| Memorise the generator | determinism is only for the validator's secret seed; the seed space is 64 bits | `readpath/docgen` | `test_generator_is_deterministic_and_walkable` |

## Hostile files and requests

| Attack | Defence | Where | Test |
| --- | --- | --- | --- |
| Malformed PDF bytes into the scorer | every parse is inside ceilings and returns an error, never an abort | `readpath/pdfio.py`, `readpath/limits.py` | `test_random_bytes_never_crash_the_scorer` (hypothesis) |
| A structure tree with a cycle | visited set, depth cap of 64, element cap of 20,000 | `readpath/reader.py` | `test_structure_cycle_does_not_hang` |
| A file that hangs or exhausts memory during scoring | forked sandbox with a deadline and an address space cap | `readpath/sandbox.py` | `test_sandbox_deadline`, `test_sandbox_memory_cap` |
| Unsigned request to a miner | `btauth/1` verification before any work | `neurons/miner.py` | `test_unsigned_request_is_refused` |
| A non-validator calling a miner | only hotkeys with a validator permit (refreshed from the metagraph) | `neurons/miner.py` `Allow` | `test_stranger_is_refused` |
| Relaying a request meant for another miner | receiver hotkey must be this miner | `neurons/miner.py` | `test_request_for_another_miner_is_refused` |
| Replaying a signed request | nonce store and a 10 second freshness window | `neurons/miner.py` | `test_replayed_request_is_refused` |
| Oversized request or response | body ceilings on both sides, streamed with a cap in the validator | `readpath/limits.py`, `neurons/validator.py` | `test_oversized_body_is_refused` |
| Malformed protocol fields | strict parsing of spec, task id, language, deadline and base64 | `readpath/protocol.py` | `test_protocol_rejects_bad_requests` |
| An answer for a different task | task id must match | `readpath/protocol.py` | `test_response_for_another_task_is_rejected` |
| A non-PDF or oversized upload to the gateway | magic bytes, 8 MB cap, re-save before use | `gateway/app.py`, `readpath/pdfio.py` | `test_upload_of_a_non_pdf_is_refused`, `test_oversized_upload_is_refused` |
| Path tricks in ids | strict patterns for task, job and sample ids | `gateway/app.py` | `test_bad_ids_are_refused` |
| Flooding the gateway | per address rate limit | `gateway/app.py` | `test_remediation_is_rate_limited` |

## The web app

| Attack | Defence | Where | Test |
| --- | --- | --- | --- |
| Script injection | strict CSP generated at build time: `default-src 'none'`, scripts by hash, `connect-src` the API origin only | `web/vite.config.ts` | `web/scripts/check-csp.mjs` (part of `npm run check`) |
| Framing and sniffing | `_headers`: frame-ancestors none, nosniff, no referrer, HSTS, deny-all permissions | `web/public/_headers` | `check-csp.mjs` checks it ships |
| A hostile or broken gateway response | timeouts, size caps, shape checks, URLs only from `/api/` or `/fixtures/` | `web/src/shared/api.ts` | `web/src/test/api.test.ts` |
| One view crashing the page | error boundary around the routed view | `web/src/shared/ErrorBoundary.tsx` | private browser driver |

## Keys

Validators and miners read hotkeys from the standard wallet directory. The validator's task secret lives in
`state/validator/secret.bin`, created with mode 600 and refused when it is readable by others. No key or secret
is in the repository, in a log line or in a URL.

Report a problem privately to zkasuran@gmail.com.
