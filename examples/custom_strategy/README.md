# Custom Strategy Example

This example shows how to create a custom trading strategy by extending the AutoPredict agent.

## Tennis Domain Specialist (observe-only)

`tennis_agent.py` shows the other extension style: a **domain specialist** rather
than a custom `ExecutionStrategy`. It builds a `sports` `DomainFeatureBundle` from
live tennis match state (score, current server, break point, retirement status)
and runs `TennisSpecialistStrategy` on a tennis event market.

Vendor note: the `sports` domain and the Live Tennis API feed it consumes are
contributed by the Live Tennis API team (https://livetennisapi.com), so they are
vendor-authored — judge accordingly. Live Tennis API is a live-tennis DATA
provider, not a market or execution venue. The default sports model is the
production-safe market-implied no-edge model, so this walkthrough is observe-only:
it prints a neutral forecast and a `HOLD` decision and places no orders. See
[docs/DATASETS.md](../../docs/DATASETS.md#sports-live-tennis-data-source) for the
endpoints, tiers, and break-point rule.

```bash
python examples/custom_strategy/run_tennis.py
```

## Conservative Limit-Only Strategy

This strategy NEVER uses market orders, always using limit orders to capture the spread.

### Implementation

See `conservative_agent.py` for the custom agent implementation.

### Key Modifications

1. **Override `decide_order_type()`**: Always return "limit"
2. **Adjust sizing**: More conservative position sizes
3. **Stricter gating**: Higher edge threshold

### Running the Example

```bash
cd "/Users/howdymary/Documents/New project/autopredict"
python3 examples/custom_strategy/run_conservative.py
```

### Expected Results

Compared to baseline:
- Lower slippage (only using limit orders)
- Lower fill rate (passive orders don't always fill)
- Higher Sharpe ratio (better execution quality)
- Fewer trades (stricter filters)

### When to Use This Strategy

- Markets with wide spreads
- High liquidity environments
- When you can afford to wait for fills
- Prioritizing execution quality over fill rate
