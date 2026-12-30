# Readpath gateway API

The web app talks to one gateway (`gateway/app.py`). All routes are JSON unless noted. Boxes are PDF points with
the origin at the bottom left of the page; `page_sizes[n]` gives `[width, height]` of page `n` in the same units.

| Route | What it returns |
| --- | --- |
| `GET /api/health` | `{ok, version, mode, netuid}` |
| `GET /api/samples` | `{samples: [{id, title, kind, pages, columns}]}` |
| `GET /api/samples/{id}` | `{id, title, pages, job, page_urls, before: Reading}` |
| `POST /api/samples/{id}/remediate` | `RemediateResult` with `score` and `baseline` (the sample has an answer key) |
| `POST /api/remediate` (body `application/pdf`, up to 8 MB) | `RemediateResult` without a score |
| `GET /api/jobs/{job}/pages/{n}.png` | page image, 1.5x scale (PNG) |
| `GET /api/jobs/{job}/tagged.pdf` | the chosen tagged PDF |
| `GET /api/subnet` | `SubnetState`: miners, weights, recent scored tasks from the validator |
| `GET /api/tasks/{task_id}` | `TaskDetail`: one scored testnet task with both readings |

`Reading` is what a screen reader says: `{tagged, utterances: [{role, text, spoken, page, scope, boxes}],
heard_ops, total_ops, page_sizes, checks: {tagged, marked, language, title}}`. An untagged file is read in content
stream order, the order a screen reader falls back to without tags.

`RemediateResult`: `{status, pages, miners: [{uid, hotkey, strategy, latency, gate, reason, score?, agreement?}],
before, after, best_uid, confidence: [{page, confidence, flagged}], baseline?, score?, job, source, tagged_url,
page_urls}`. `source` is `subnet` when testnet miners answered and `reference` when the gateway ran the three
reference miners itself.

The TypeScript types are in `web/src/shared/types.ts`. Recorded responses live in `web/public/fixtures/`; the app
falls back to them when the gateway cannot be reached and labels them as recorded.
