# Paper Tester

Run on live data, logging every closed trade to `trades.csv`:

`closed_at,symbol,side,notional,pnl_gross,fees,slippage,funding`

`pnl_gross` is at mid price. `fees` and `slippage` are positive costs. `funding` is positive when received.

The VM does not run 24/7. Log start and stop times and report real coverage. Never backfill gaps with invented trades. After 24h do a reality check, then keep running until the report gates are met or the strategy dies.
