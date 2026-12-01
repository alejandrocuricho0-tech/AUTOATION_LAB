const REST_BASE = "https://data-api.binance.vision/api/v3";
const STREAM_BASE = "wss://data-stream.binance.vision/stream";

async function readJson(url) {
  const response = await fetch(url, { cache: "no-store", headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error("Binance respondió con HTTP " + response.status + ".");
  return response.json();
}

export async function fetchMarketSnapshot(symbol, interval, limit = 240) {
  const safeSymbol = encodeURIComponent(symbol.toUpperCase());
  const candleUrl = REST_BASE + "/klines?symbol=" + safeSymbol + "&interval=" + encodeURIComponent(interval) + "&limit=" + limit;
  const tickerUrl = REST_BASE + "/ticker/24hr?symbol=" + safeSymbol;
  const results = await Promise.all([readJson(candleUrl), readJson(tickerUrl)]);
  const candles = results[0].map((row) => ({
    openTime: Number(row[0]),
    open: Number(row[1]),
    high: Number(row[2]),
    low: Number(row[3]),
    close: Number(row[4]),
    volume: Number(row[5]),
    closeTime: Number(row[6])
  }));
  return { candles, ticker: results[1], receivedAt: Date.now() };
}

export function connectMarketStream(symbol, interval, handlers = {}) {
  const streams = symbol.toLowerCase() + "@ticker/" + symbol.toLowerCase() + "@kline_" + interval;
  const url = STREAM_BASE + "?streams=" + streams;
  let socket = null;
  let retryTimer = null;
  let retryCount = 0;
  let closedByUser = false;

  const connect = () => {
    if (closedByUser) return;
    try {
      socket = new WebSocket(url);
    } catch (error) {
      if (handlers.onStatus) handlers.onStatus("offline", error);
      scheduleReconnect();
      return;
    }
    socket.onopen = () => {
      retryCount = 0;
      if (handlers.onStatus) handlers.onStatus("live");
    };
    socket.onmessage = (event) => {
      try {
        const packet = JSON.parse(event.data);
        const payload = packet.data || packet;
        if (payload.e === "24hrTicker" && handlers.onTicker) handlers.onTicker(payload);
        if (payload.e === "kline" && payload.k && handlers.onCandle) handlers.onCandle(payload.k);
      } catch (error) {
        if (handlers.onError) handlers.onError(error);
      }
    };
    socket.onerror = () => {
      if (handlers.onStatus) handlers.onStatus("offline");
      try { socket.close(); } catch (_) {}
    };
    socket.onclose = () => {
      if (!closedByUser) {
        if (handlers.onStatus) handlers.onStatus("reconnecting");
        scheduleReconnect();
      }
    };
  };

  const scheduleReconnect = () => {
    if (closedByUser || retryTimer) return;
    const delay = Math.min(1000 * (2 ** retryCount), 30000);
    retryCount = Math.min(retryCount + 1, 5);
    retryTimer = setTimeout(() => {
      retryTimer = null;
      connect();
    }, delay);
  };

  connect();
  return () => {
    closedByUser = true;
    if (retryTimer) clearTimeout(retryTimer);
    if (socket) {
      socket.onclose = null;
      socket.close();
    }
  };
}