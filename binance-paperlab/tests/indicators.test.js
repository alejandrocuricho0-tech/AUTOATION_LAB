import test from "node:test";
import assert from "node:assert/strict";
import { ema, rsi, atr, analyzeMarket } from "../js/indicators.js";
import { runEmaBacktest } from "../js/backtest.js";

test("EMA seeds with a simple average and then smooths values", () => {
  const values = ema([1, 2, 3, 4], 3);
  assert.equal(values[0], null);
  assert.equal(values[1], null);
  assert.equal(values[2], 2);
  assert.equal(values[3], 3);
});

test("RSI returns 100 for a continuous rising series", () => {
  const values = rsi(Array.from({ length: 20 }, (_, index) => index + 1), 14);
  assert.equal(values[14], 100);
  assert.equal(values[19], 100);
});

test("ATR is positive for candles with a non-zero range", () => {
  const candles = Array.from({ length: 20 }, (_, index) => {
    const close = 100 + index;
    return { high: close + 2, low: close - 2, close };
  });
  const values = atr(candles, 14);
  assert.ok(values[14] > 0);
});

test("market analysis reports insufficient history below 51 candles", () => {
  const candles = Array.from({ length: 30 }, (_, index) => ({
    high: 101 + index, low: 99 + index, close: 100 + index
  }));
  assert.equal(analyzeMarket(candles).trend, "neutral");
});

test("backtest validates capital and history length", () => {
  assert.throws(() => runEmaBacktest([], { initialCapital: 1000 }), /velas/);
  assert.throws(() => runEmaBacktest([], { initialCapital: -1 }), /capital/);
});

test("backtest returns a finite equity result for historical candles", () => {
  const closes = [];
  for (let index = 0; index < 120; index += 1) {
    const close = index < 35 ? 150 - index * 0.7 : index < 80 ? 125 + (index - 35) * 0.9 : 165 - (index - 80) * 0.8;
    closes.push(close);
  }
  const candles = closes.map((close, index) => ({
    openTime: index * 60000,
    closeTime: (index + 1) * 60000 - 1,
    open: close,
    high: close + 1,
    low: close - 1,
    close
  }));
  const result = runEmaBacktest(candles, { initialCapital: 1000 });
  assert.ok(Number.isFinite(result.finalEquity));
  assert.ok(Number.isFinite(result.returnPercent));
  assert.ok(result.maxDrawdownPercent >= 0);
  assert.ok(result.trades.length >= 0);
});