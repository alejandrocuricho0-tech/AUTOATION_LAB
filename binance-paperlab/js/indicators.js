export function ema(values, period) {
  if (!Number.isInteger(period) || period < 1) throw new Error("El periodo EMA debe ser un entero positivo.");
  const result = Array(values.length).fill(null);
  if (values.length < period) return result;
  let seed = 0;
  for (let i = 0; i < period; i += 1) seed += Number(values[i]);
  result[period - 1] = seed / period;
  const multiplier = 2 / (period + 1);
  for (let i = period; i < values.length; i += 1) {
    result[i] = (Number(values[i]) - result[i - 1]) * multiplier + result[i - 1];
  }
  return result;
}

export function rsi(values, period = 14) {
  const result = Array(values.length).fill(null);
  if (values.length <= period) return result;
  let gains = 0;
  let losses = 0;
  for (let i = 1; i <= period; i += 1) {
    const change = Number(values[i]) - Number(values[i - 1]);
    if (change > 0) gains += change;
    else losses -= change;
  }
  let averageGain = gains / period;
  let averageLoss = losses / period;
  const calculate = () => {
    if (averageLoss === 0) return averageGain === 0 ? 50 : 100;
    const relativeStrength = averageGain / averageLoss;
    return 100 - 100 / (1 + relativeStrength);
  };
  result[period] = calculate();
  for (let i = period + 1; i < values.length; i += 1) {
    const change = Number(values[i]) - Number(values[i - 1]);
    const gain = Math.max(change, 0);
    const loss = Math.max(-change, 0);
    averageGain = ((averageGain * (period - 1)) + gain) / period;
    averageLoss = ((averageLoss * (period - 1)) + loss) / period;
    result[i] = calculate();
  }
  return result;
}

export function atr(candles, period = 14) {
  const result = Array(candles.length).fill(null);
  if (candles.length <= period) return result;
  const trueRanges = candles.map((candle, index) => {
    if (index === 0) return Number(candle.high) - Number(candle.low);
    const previousClose = Number(candles[index - 1].close);
    return Math.max(
      Number(candle.high) - Number(candle.low),
      Math.abs(Number(candle.high) - previousClose),
      Math.abs(Number(candle.low) - previousClose)
    );
  });
  let average = 0;
  for (let i = 1; i <= period; i += 1) average += trueRanges[i];
  average /= period;
  result[period] = average;
  for (let i = period + 1; i < candles.length; i += 1) {
    average = ((average * (period - 1)) + trueRanges[i]) / period;
    result[i] = average;
  }
  return result;
}

export function analyzeMarket(candles) {
  const closes = candles.map((item) => Number(item.close));
  const fast = ema(closes, 20);
  const slow = ema(closes, 50);
  const strength = rsi(closes, 14);
  const ranges = atr(candles, 14);
  const last = closes.length - 1;
  if (last < 50 || fast[last] == null || slow[last] == null || strength[last] == null || ranges[last] == null) {
    return { trend: "neutral", label: "Datos insuficientes", description: "Se necesitan al menos 51 velas para calcular el contexto.", ema20: null, ema50: null, rsi14: null, atr14: null, atrPercent: null, fast, slow, strength, ranges };
  }
  let trend = "neutral";
  let label = "Contexto mixto";
  let description = "Las medias y el RSI no muestran una dirección coincidente.";
  if (fast[last] > slow[last] && strength[last] >= 52) {
    trend = "up";
    label = "Sesgo alcista";
    description = "EMA 20 por encima de EMA 50 y RSI sobre 52. Es una lectura técnica, no una predicción.";
  } else if (fast[last] < slow[last] && strength[last] <= 48) {
    trend = "down";
    label = "Sesgo bajista";
    description = "EMA 20 por debajo de EMA 50 y RSI bajo 48. Es una lectura técnica, no una predicción.";
  }
  const currentPrice = closes[last];
  return {
    trend,
    label,
    description,
    ema20: fast[last],
    ema50: slow[last],
    rsi14: strength[last],
    atr14: ranges[last],
    atrPercent: currentPrice > 0 ? (ranges[last] / currentPrice) * 100 : null,
    fast,
    slow,
    strength,
    ranges
  };
}