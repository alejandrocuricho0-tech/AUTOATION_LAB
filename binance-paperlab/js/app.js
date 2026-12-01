import { fetchMarketSnapshot, connectMarketStream } from "./binance.js";
import { analyzeMarket } from "./indicators.js";
import { runEmaBacktest } from "./backtest.js";

const $ = (id) => document.getElementById(id);
const FEE_RATE = 0.001;
const INITIAL_VIRTUAL_BALANCE = 1000;
const COINS = {
  BTCUSDT: { name: "Bitcoin", ticker: "BTC", icon: "₿" },
  ETHUSDT: { name: "Ethereum", ticker: "ETH", icon: "◆" },
  BNBUSDT: { name: "BNB", ticker: "BNB", icon: "◆" },
  SOLUSDT: { name: "Solana", ticker: "SOL", icon: "◎" },
  XRPUSDT: { name: "XRP", ticker: "XRP", icon: "✕" },
  DOGEUSDT: { name: "Dogecoin", ticker: "DOGE", icon: "Ð" }
};

const state = {
  symbol: "BTCUSDT",
  interval: "5m",
  candles: [],
  ticker: null,
  currentPrice: null,
  stopStream: null,
  chart: null,
  wallet: null,
  alerts: loadJson("paperlab_alerts_v1", []),
  requestId: 0,
  reconnectStatus: "connecting"
};

function loadJson(key, fallback) {
  try {
    const value = JSON.parse(localStorage.getItem(key));
    return value == null ? fallback : value;
  } catch (_) {
    return fallback;
  }
}

function loadWallet(symbol) {
  const saved = loadJson("paperlab_wallet_" + symbol, null);
  if (saved && Number.isFinite(saved.cash) && Number.isFinite(saved.assetQty)) return saved;
  return { cash: INITIAL_VIRTUAL_BALANCE, assetQty: 0, costBasis: 0, trades: [] };
}

function saveWallet() {
  localStorage.setItem("paperlab_wallet_" + state.symbol, JSON.stringify(state.wallet));
}

function formatMoney(value, decimals = 2) {
  if (value == null || value === "" || !Number.isFinite(Number(value))) return "—";
  return "$" + Number(value).toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function formatPrice(value) {
  if (value == null || value === "") return "—";
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  const decimals = n >= 1000 ? 2 : n >= 1 ? 3 : 6;
  return formatMoney(n, decimals);
}

function formatPercent(value) {
  if (value == null || value === "" || !Number.isFinite(Number(value))) return "—";
  return (value > 0 ? "+" : "") + Number(value).toFixed(2) + "%";
}

function shortNumber(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 2 }).format(n);
}

function toast(message, type = "success") {
  const node = document.createElement("div");
  node.className = "toast" + (type === "error" ? " error" : "");
  node.textContent = message;
  $("toastRegion").appendChild(node);
  window.setTimeout(() => node.remove(), 3600);
}

function setConnection(status) {
  state.reconnectStatus = status;
  const pill = $("connectionPill");
  pill.classList.remove("is-live", "is-offline", "is-connecting");
  if (status === "live") {
    pill.classList.add("is-live");
    $("connectionText").textContent = "En vivo";
    $("dataSource").textContent = "WebSocket activo";
  } else if (status === "offline") {
    pill.classList.add("is-offline");
    $("connectionText").textContent = "Sin conexión";
    $("dataSource").textContent = "Esperando conexión";
  } else {
    pill.classList.add("is-connecting");
    $("connectionText").textContent = "Reconectando";
    $("dataSource").textContent = "Conectando a Binance";
  }
}

function updateClock() {
  $("localClock").textContent = new Intl.DateTimeFormat("es-EC", {
    hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false
  }).format(new Date());
}

function updateAssetHeader() {
  const coin = COINS[state.symbol] || { name: state.symbol, ticker: state.symbol.replace("USDT", ""), icon: "◈" };
  $("coinIcon").textContent = coin.icon;
  $("assetName").textContent = coin.name;
  $("assetPair").textContent = coin.ticker + " / USDT";
  $("assetSubline").textContent = "Precio spot en USDT";
}

function updateTicker(ticker) {
  state.ticker = ticker;
  const price = ticker.c ?? ticker.lastPrice;
  const changeValue = ticker.P ?? ticker.priceChangePercent;
  const high = ticker.h ?? ticker.highPrice;
  const low = ticker.l ?? ticker.lowPrice;
  const quoteVolume = ticker.q ?? ticker.quoteVolume;
  state.currentPrice = Number(price);
  $("currentPrice").textContent = formatPrice(price);
  const change = Number(changeValue);
  $("priceChange").textContent = formatPercent(change) + " en 24 h";
  $("priceChange").className = "price-change " + (change >= 0 ? "positive" : "negative");
  $("high24").textContent = formatPrice(high);
  $("low24").textContent = formatPrice(low);
  $("volume24").textContent = "$" + shortNumber(quoteVolume);
  $("lastUpdated").textContent = new Intl.DateTimeFormat("es-EC", { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date());
  checkAlerts();
  renderWallet();
}

function mapKline(kline) {
  return {
    openTime: Number(kline.t),
    open: Number(kline.o),
    high: Number(kline.h),
    low: Number(kline.l),
    close: Number(kline.c),
    volume: Number(kline.v),
    closeTime: Number(kline.T)
  };
}

function applyCandle(kline) {
  const candle = mapKline(kline);
  const last = state.candles[state.candles.length - 1];
  if (last && last.openTime === candle.openTime) state.candles[state.candles.length - 1] = candle;
  else {
    state.candles.push(candle);
    if (state.candles.length > 300) state.candles.shift();
  }
  state.currentPrice = candle.close;
  renderChart();
  renderAnalysis();
  renderWallet();
}

function waitForChart() {
  return new Promise((resolve) => {
    let attempts = 0;
    const check = () => {
      if (window.Chart) return resolve(true);
      attempts += 1;
      if (attempts > 60) return resolve(false);
      window.setTimeout(check, 150);
    };
    check();
  });
}

function initChart() {
  const canvas = $("priceChart");
  if (!window.Chart || !canvas) {
    $("chartLoading").textContent = "No se pudo cargar el módulo del gráfico. Comprueba tu conexión.";
    return;
  }
  state.chart = new window.Chart(canvas, {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "Precio", data: [], borderColor: "#6fe4da", backgroundColor: "rgba(111,228,218,.08)", borderWidth: 2, pointRadius: 0, pointHitRadius: 8, tension: .18, fill: true },
        { label: "EMA 20", data: [], borderColor: "#9c8cff", borderWidth: 1.4, pointRadius: 0, tension: .12 },
        { label: "EMA 50", data: [], borderColor: "#e9c879", borderWidth: 1.2, pointRadius: 0, tension: .12, borderDash: [4, 4] }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#1b2740",
          borderColor: "rgba(159,179,217,.2)",
          borderWidth: 1,
          titleColor: "#edf3ff",
          bodyColor: "#b9c6dd",
          displayColors: true,
          callbacks: { label: (context) => context.dataset.label + ": " + formatPrice(context.parsed.y) }
        }
      },
      scales: {
        x: {
          grid: { display: false },
          border: { display: false },
          ticks: { color: "#7585a4", maxTicksLimit: 7, maxRotation: 0, font: { size: 9 } }
        },
        y: {
          position: "right",
          grid: { color: "rgba(159,179,217,.08)" },
          border: { display: false },
          ticks: { color: "#7585a4", maxTicksLimit: 6, font: { size: 9 }, callback: (value) => formatPrice(value) }
        }
      }
    }
  });
}

function renderChart() {
  if (!state.chart || !state.candles.length) return;
  const result = analyzeMarket(state.candles);
  const labels = state.candles.map((candle) => new Intl.DateTimeFormat("es-EC", {
    month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit"
  }).format(new Date(candle.openTime)));
  state.chart.data.labels = labels;
  state.chart.data.datasets[0].data = state.candles.map((candle) => candle.close);
  state.chart.data.datasets[1].data = result.fast;
  state.chart.data.datasets[2].data = result.slow;
  state.chart.update("none");
  $("chartLoading").style.display = "none";
  $("candleCount").textContent = state.candles.length + " velas";
}

function renderAnalysis() {
  if (!state.candles.length) return;
  const result = analyzeMarket(state.candles);
  const card = $("trendCard");
  card.classList.remove("trend-up", "trend-down", "trend-neutral");
  card.classList.add(result.trend === "up" ? "trend-up" : result.trend === "down" ? "trend-down" : "trend-neutral");
  $("trendLabel").textContent = result.label;
  $("trendTitle").textContent = result.trend === "up" ? "Estructura positiva" : result.trend === "down" ? "Estructura negativa" : "Sin dirección clara";
  $("trendDescription").textContent = result.description;
  $("rsiValue").textContent = result.rsi14 == null ? "—" : result.rsi14.toFixed(1);
  $("ema20Value").textContent = formatPrice(result.ema20);
  $("ema50Value").textContent = formatPrice(result.ema50);
  $("atrValue").textContent = result.atrPercent == null ? "—" : result.atrPercent.toFixed(2) + "%";
  let rsiState = "Neutral";
  if (Number.isFinite(result.rsi14) && result.rsi14 >= 70) rsiState = "Alto";
  else if (Number.isFinite(result.rsi14) && result.rsi14 <= 30) rsiState = "Bajo";
  $("rsiState").textContent = rsiState;
  $("rsiState").className = "state-chip";
  $("rsiState").style.color = rsiState === "Alto" ? "var(--red)" : rsiState === "Bajo" ? "var(--green)" : "var(--muted)";
}

function renderWallet() {
  if (!state.wallet) return;
  const price = Number(state.currentPrice || 0);
  const assetValue = state.wallet.assetQty * price;
  const total = state.wallet.cash + assetValue;
  const pnl = total - INITIAL_VIRTUAL_BALANCE;
  const pnlPct = (pnl / INITIAL_VIRTUAL_BALANCE) * 100;
  const coin = COINS[state.symbol] || { ticker: state.symbol.replace("USDT", "") };
  $("walletTotal").textContent = formatMoney(total);
  $("walletCash").textContent = formatMoney(state.wallet.cash);
  $("walletAsset").textContent = state.wallet.assetQty.toFixed(coin.ticker === "BTC" ? 7 : 5) + " " + coin.ticker;
  $("walletPnl").textContent = "Resultado: " + formatMoney(pnl) + " (" + formatPercent(pnlPct) + ")";
  $("walletPnl").className = pnl < 0 ? "negative" : "";
  $("tradeCount").textContent = state.wallet.trades.length;
  const trades = state.wallet.trades.slice(0, 5);
  $("tradeList").innerHTML = trades.length ? trades.map((trade) =>
    '<div class="trade-row"><span>' + trade.side + ' · ' + trade.symbol + '</span><span>' + formatMoney(trade.value) + '</span></div>'
  ).join("") : '<p class="history-empty">Todavía no hay operaciones simuladas.</p>';
}

function renderBacktest(result) {
  const positive = result.netProfit >= 0;
  const tiles = [
    ["Capital final", formatMoney(result.finalEquity), positive],
    ["Resultado neto", formatMoney(result.netProfit), positive],
    ["Rendimiento", formatPercent(result.returnPercent), positive],
    ["Caída máxima", result.maxDrawdownPercent.toFixed(2) + "%", false],
    ["Operaciones cerradas", String(result.totalTrades), false],
    ["Operaciones positivas", result.winRatePercent.toFixed(1) + "%", false]
  ];
  $("backtestResults").className = "backtest-results";
  $("backtestResults").innerHTML = '<div class="result-grid">' + tiles.map((item) =>
    '<div class="result-item"><span>' + item[0] + '</span><strong class="' + (item[2] ? "result-positive" : item[0] === "Resultado neto" || item[0] === "Rendimiento" ? "result-negative" : "") + '">' + item[1] + '</strong></div>'
  ).join("") + '</div><p class="result-summary">La prueba usa ' + result.totalTrades + ' operaciones cerradas. Resultado histórico simulado, no una proyección.</p>';
}

function runBacktest() {
  const capital = Number($("backtestCapital").value);
  try {
    const result = runEmaBacktest(state.candles, { initialCapital: capital });
    renderBacktest(result);
  } catch (error) {
    toast(error.message, "error");
  }
}

function paperBuy() {
  const amount = Number($("paperAmount").value);
  const price = Number(state.currentPrice);
  if (!Number.isFinite(price) || price <= 0) return toast("Aún no hay precio disponible.", "error");
  if (!Number.isFinite(amount) || amount < 5) return toast("Introduce al menos 5 USDT virtuales.", "error");
  if (amount > state.wallet.cash) return toast("No hay suficiente saldo virtual.", "error");
  const quantity = (amount * (1 - FEE_RATE)) / price;
  state.wallet.cash -= amount;
  state.wallet.assetQty += quantity;
  state.wallet.costBasis += amount;
  state.wallet.trades.unshift({ side: "COMPRA", symbol: state.symbol, value: amount, time: Date.now() });
  state.wallet.trades = state.wallet.trades.slice(0, 30);
  saveWallet();
  renderWallet();
  $("paperStatus").textContent = "Compra simulada. Sin órdenes reales.";
  toast("Compra virtual registrada.");
}

function paperSell() {
  const price = Number(state.currentPrice);
  if (!Number.isFinite(price) || price <= 0) return toast("Aún no hay precio disponible.", "error");
  if (state.wallet.assetQty <= 0) return toast("No tienes una posición virtual abierta.", "error");
  const gross = state.wallet.assetQty * price;
  const proceeds = gross * (1 - FEE_RATE);
  state.wallet.cash += proceeds;
  state.wallet.trades.unshift({ side: "VENTA", symbol: state.symbol, value: proceeds, time: Date.now() });
  state.wallet.trades = state.wallet.trades.slice(0, 30);
  state.wallet.assetQty = 0;
  state.wallet.costBasis = 0;
  saveWallet();
  renderWallet();
  $("paperStatus").textContent = "Venta simulada. Comisión del 0,10% aplicada.";
  toast("Venta virtual registrada.");
}

function resetWallet() {
  if (!window.confirm("¿Reiniciar la cartera virtual de " + state.symbol + "? Se borrará su historial local.")) return;
  state.wallet = { cash: INITIAL_VIRTUAL_BALANCE, assetQty: 0, costBasis: 0, trades: [] };
  saveWallet();
  renderWallet();
  $("paperStatus").textContent = "Cartera virtual reiniciada a 1.000 USDT.";
}

function saveAlerts() {
  localStorage.setItem("paperlab_alerts_v1", JSON.stringify(state.alerts));
}

function renderAlerts() {
  const relevant = state.alerts.filter((alert) => alert.symbol === state.symbol);
  $("alertList").innerHTML = relevant.length ? relevant.map((alert) =>
    '<span class="alert-chip">' + (alert.triggered ? "✓ Avisada" : "↑ Superar") + ' ' + formatPrice(alert.target) + ' <button type="button" data-alert-id="' + alert.id + '" aria-label="Eliminar alerta">×</button></span>'
  ).join("") : '<span class="empty-alert">No hay alertas activas para este activo.</span>';
}

function createAlert(event) {
  event.preventDefault();
  const target = Number($("alertTarget").value);
  if (!Number.isFinite(target) || target <= Number(state.currentPrice || 0)) {
    return toast("El nivel debe ser mayor que el precio actual.", "error");
  }
  state.alerts.push({ id: String(Date.now()), symbol: state.symbol, target, triggered: false });
  saveAlerts();
  renderAlerts();
  $("alertTarget").value = "";
  toast("Alerta guardada en este dispositivo.");
}

function checkAlerts() {
  let changed = false;
  for (const alert of state.alerts) {
    if (alert.symbol === state.symbol && !alert.triggered && Number(state.currentPrice) >= alert.target) {
      alert.triggered = true;
      changed = true;
      toast(state.symbol + " superó " + formatPrice(alert.target) + ".", "success");
      if ("vibrate" in navigator) navigator.vibrate(90);
    }
  }
  if (changed) {
    saveAlerts();
    renderAlerts();
  }
}

async function loadMarket() {
  const request = ++state.requestId;
  if (state.stopStream) state.stopStream();
  state.stopStream = null;
  setConnection("connecting");
  $("chartLoading").style.display = "grid";
  $("chartLoading").textContent = "Cargando velas de mercado…";
  updateAssetHeader();
  state.wallet = loadWallet(state.symbol);
  renderWallet();
  renderAlerts();
  try {
    const snapshot = await fetchMarketSnapshot(state.symbol, state.interval);
    if (request !== state.requestId) return;
    state.candles = snapshot.candles;
    updateTicker(snapshot.ticker);
    renderChart();
    renderAnalysis();
    $("lastUpdated").textContent = new Intl.DateTimeFormat("es-EC", { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date(snapshot.receivedAt));
    state.stopStream = connectMarketStream(state.symbol, state.interval, {
      onStatus: setConnection,
      onTicker: updateTicker,
      onCandle: applyCandle,
      onError: () => {}
    });
  } catch (error) {
    if (request !== state.requestId) return;
    setConnection("offline");
    $("chartLoading").textContent = "No se pudieron cargar los datos. Toca actualizar para reintentar.";
    toast(error.message || "No se pudo conectar con Binance.", "error");
  }
}

function bindEvents() {
  $("symbolSelect").addEventListener("change", (event) => {
    state.symbol = event.target.value;
    loadMarket();
  });
  $("intervalOptions").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-interval]");
    if (!button) return;
    state.interval = button.dataset.interval;
    document.querySelectorAll("[data-interval]").forEach((node) => node.classList.toggle("active", node === button));
    loadMarket();
  });
  $("refreshButton").addEventListener("click", () => loadMarket());
  $("runBacktest").addEventListener("click", runBacktest);
  $("paperBuy").addEventListener("click", paperBuy);
  $("paperSell").addEventListener("click", paperSell);
  $("resetWallet").addEventListener("click", resetWallet);
  $("alertForm").addEventListener("submit", createAlert);
  $("alertList").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-alert-id]");
    if (!button) return;
    state.alerts = state.alerts.filter((alert) => alert.id !== button.dataset.alertId);
    saveAlerts();
    renderAlerts();
  });
  window.addEventListener("online", () => loadMarket());
  window.addEventListener("offline", () => setConnection("offline"));
}

async function init() {
  state.wallet = loadWallet(state.symbol);
  bindEvents();
  renderWallet();
  renderAlerts();
  updateClock();
  window.setInterval(updateClock, 1000);
  await waitForChart();
  initChart();
  await loadMarket();
  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }
}

init();