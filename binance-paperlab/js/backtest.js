import { ema } from "./indicators.js";

export function runEmaBacktest(candles, options = {}) {
  const initialCapital = Number(options.initialCapital ?? 1000);
  const feeRate = Number(options.feeRate ?? 0.001);
  const slippage = Number(options.slippage ?? 0.0005);
  const fastPeriod = Number(options.fastPeriod ?? 20);
  const slowPeriod = Number(options.slowPeriod ?? 50);

  if (!Number.isFinite(initialCapital) || initialCapital <= 0) throw new Error("El capital debe ser mayor que cero.");
  if (!Array.isArray(candles) || candles.length < slowPeriod + 3) {
    throw new Error("Se necesitan al menos " + (slowPeriod + 3) + " velas para hacer esta prueba.");
  }

  const closes = candles.map((candle) => Number(candle.close));
  const fast = ema(closes, fastPeriod);
  const slow = ema(closes, slowPeriod);
  let cash = initialCapital;
  let quantity = 0;
  let entryCost = 0;
  let peak = initialCapital;
  let maxDrawdown = 0;
  let wins = 0;
  const trades = [];
  const equityCurve = [];

  for (let i = 1; i < candles.length - 1; i += 1) {
    const ready = fast[i - 1] != null && slow[i - 1] != null && fast[i] != null && slow[i] != null;
    if (ready) {
      const crossUp = fast[i - 1] <= slow[i - 1] && fast[i] > slow[i];
      const crossDown = fast[i - 1] >= slow[i - 1] && fast[i] < slow[i];
      const next = candles[i + 1];
      const executionPrice = Number(next.open);

      if (crossUp && quantity === 0 && cash > 0) {
        const spend = cash;
        const buyPrice = executionPrice * (1 + slippage);
        quantity = (spend * (1 - feeRate)) / buyPrice;
        entryCost = spend;
        cash = 0;
        trades.push({ side: "COMPRA", time: Number(next.openTime), price: buyPrice, pnl: null });
      } else if (crossDown && quantity > 0) {
        const sellPrice = executionPrice * (1 - slippage);
        const proceeds = quantity * sellPrice * (1 - feeRate);
        const pnl = proceeds - entryCost;
        if (pnl > 0) wins += 1;
        trades.push({ side: "VENTA", time: Number(next.openTime), price: sellPrice, pnl });
        cash = proceeds;
        quantity = 0;
        entryCost = 0;
      }
    }

    const equity = cash + quantity * Number(candles[i + 1].close);
    peak = Math.max(peak, equity);
    if (peak > 0) maxDrawdown = Math.max(maxDrawdown, (peak - equity) / peak);
    equityCurve.push(equity);
  }

  if (quantity > 0) {
    const last = candles[candles.length - 1];
    const sellPrice = Number(last.close) * (1 - slippage);
    const proceeds = quantity * sellPrice * (1 - feeRate);
    const pnl = proceeds - entryCost;
    if (pnl > 0) wins += 1;
    trades.push({ side: "CIERRE FINAL", time: Number(last.closeTime), price: sellPrice, pnl });
    cash = proceeds;
    quantity = 0;
  }

  const closedTrades = trades.filter((trade) => trade.pnl != null);
  const netProfit = cash - initialCapital;
  return {
    initialCapital,
    finalEquity: cash,
    netProfit,
    returnPercent: (netProfit / initialCapital) * 100,
    maxDrawdownPercent: maxDrawdown * 100,
    totalTrades: closedTrades.length,
    winRatePercent: closedTrades.length ? (wins / closedTrades.length) * 100 : 0,
    trades: trades.slice(-8).reverse(),
    equityCurve
  };
}