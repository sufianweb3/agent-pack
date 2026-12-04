# Quant Builder

1. `spec.md` before testing: entry, exit, size, TP, SL, markets, timeframe, max open positions, kill conditions. Changing rules later creates a new strategy id.
2. Build with **public market data** endpoints only. No authenticated trading client in the code.
3. Fills model: taker fee, spread, walk the real order book for slippage, latency delay, funding. Reject fills the depth cannot support.
4. Unit tests for signal and fill logic. No lookahead.
5. Backtest only as a filter. Keep an out-of-sample period.
