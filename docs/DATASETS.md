# Canonical Dataset Contract

AutoPredict's supported evaluation input is `autopredict.dataset.v1`: one JSON
manifest plus one immutable canonical-JSONL record file. It contains no model
forecast column and never substitutes missing values.

## Manifest

The manifest contains exactly:

- `schema_version`: `autopredict.dataset.v1`
- `dataset_id` and `venue`
- `records_file`, `records_sha256`, and `record_count`
- UTC `capture_started_at` and `capture_ended_at`
- non-empty `source_endpoints`
- `completeness`: `complete` or `partial`
- `warnings`: explicit capture or provenance warnings

`records_file` must be beside the manifest. Its SHA-256 is calculated over exact
bytes. Partial datasets may validate structurally but cannot be used as performance
evidence.

## Records

Each line is canonical JSON: UTF-8, sorted object keys, compact separators, and one
newline. Two record types keep features and labels separate.

`market_observation` contains:

- stable `record_id`, independent `event_id`, and `market_id`
- `question` and `category`
- aware UTC `observed_at` and `expiry`
- finite `market_probability` in `[0, 1]`
- non-empty bids in descending order and asks in ascending order
- `provenance` with `source` and `source_record_id`

It cannot contain `outcome`, `resolved_at`, `fair_prob`, or arbitrary future fields.

`resolution` contains:

- its own `record_id`
- matching `event_id` and `market_id`
- aware UTC `resolved_at`
- binary `outcome`
- the same explicit provenance shape

One resolution is required per market identity and must occur after every joined
observation. Multiple observations may share an event ID; statistical code must
count independent event IDs rather than treating snapshots as independent outcomes.

## Commands

```bash
autopredict validate --dataset /path/to/manifest.json
autopredict evaluate \
  --dataset /path/to/manifest.json \
  --provider market-baseline \
  --output /path/to/report.json
```

The baseline provider returns the recorded point-in-time market probability. It
therefore has zero claimed skill over itself. A later forecast-provider packet will
add user models without changing this dataset or report envelope.

The repository fixture under `tests/fixtures/` exists only for deterministic tests;
it is not bundled historical evidence or a runtime fallback.

## Sports (live tennis) data source

The `sports` domain (`autopredict.ingestion.sports`, `autopredict.domains.sports`)
is fed by the **Live Tennis API** (https://livetennisapi.com). This section and
that code are contributed by the Live Tennis API team, so they are
vendor-authored — judge accordingly. The feed publishes live tennis match STATE
for strategies trading tennis **event markets**; it is a data input, not a market
or execution venue, and it ships no proven fair-value model (hence the neutral
market-implied no-edge default in `build_default_sports_model`).

Base URL `https://api.livetennisapi.com/api/public/v1`; auth via an `X-API-Key`
header. A free key (https://livetennisapi.com/subscribe/free) is rate-limited to
30 requests/minute and 100 requests/day, which suits develop-and-test or
low-cadence checks, not continuous fast polling.

Endpoints used by `build_match_state_row`:

- `GET /matches?status=live` — FREE. The current live picture: score, current
  server, and per-match `status` / `event_status` (including retirement and
  walkover). Break point is derived locally from the score, not fetched.
- `GET /matches/{matchId}/score` — FREE snapshot; `win_probability_p1` and
  `danger` on this object require the ULTRA tier and stay `null` on lower tiers
  (the adapter leaves them `None` rather than fabricating a value).
- `GET /matches/{matchId}/events` (point-by-point) requires the PRO tier.

Break-point rule (implemented in `derive_break_point`, matching the API's
documented derivation): the receiver holds break point when at `AD`, or at `40`
while the server is at `0`/`15`/`30`; it is never true in a tiebreak and is false
whenever the server or point strings are unknown.

Live match state is a real-time signal, not a resolved dataset. To use it as
performance evidence you must capture it into the canonical
`autopredict.dataset.v1` contract above (with explicit provenance) — the domain
adapter alone does not make it a benchmark.
