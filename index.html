const API_KEY = "1ac4d0771cf24f80bb5b986581c86901";
let price = 3653.99;
let active = true;
let tf = "15min";
let lastCandle = null;

const chartBox = document.getElementById("tv-chart");
const chart = LightweightCharts.createChart(chartBox, {
  layout: { background: { color: "#090b10" }, textColor: "#94a3b8" },
  grid: { vertLines: { color: "#1e293b" }, horzLines: { color: "#1e293b" } },
  timeScale: { timeVisible: true, secondsVisible: false, borderColor: "#263147" },
  rightPriceScale: { borderColor: "#263147" },
  crosshair: { mode: LightweightCharts.CrosshairMode.Normal }
});

const candleSeries = chart.addCandlestickSeries({
  upColor: "#10b981",
  downColor: "#f43f5e",
  borderVisible: false,
  wickUpColor: "#10b981",
  wickDownColor: "#f43f5e"
});

let tpLine = null, enLine = null, slLine = null;

function drawLevels() {
  const en = parseFloat((price - 2.50).toFixed(2));
  const tp = parseFloat((price + 15.00).toFixed(2));
  const sl = parseFloat((price - 6.00).toFixed(2));

  document.getElementById("price").textContent = "$" + price.toFixed(2);
  document.getElementById("lvl").textContent = "TP: " + tp + " • ENTRY: " + en + " • SL: " + sl;

  if (tpLine) candleSeries.removePriceLine(tpLine);
  if (enLine) candleSeries.removePriceLine(enLine);
  if (slLine) candleSeries.removePriceLine(slLine);

  tpLine = candleSeries.createPriceLine({ price: tp, color: "#10b981", lineWidth: 1, lineStyle: 2, title: "TP" });
  enLine = candleSeries.createPriceLine({ price: en, color: "#f59e0b", lineWidth: 1, lineStyle: 2, title: "ENTRY" });
  slLine = candleSeries.createPriceLine({ price: sl, color: "#f43f5e", lineWidth: 1, lineStyle: 2, title: "SL" });

  document.getElementById("jout").textContent = JSON.stringify({
    symbol: "XAUUSD",
    timeframe: tf,
    action: active ? "BUY" : "HALT",
    entry: en,
    tp: tp,
    sl: sl,
    lot: Number(document.getElementById("lot").value) || 0.1,
    daily_tp_usd: Number(document.getElementById("dtp").value) || 150,
    daily_sl_usd: Number(document.getElementById("dsl").value) || 60
  });
}

async function loadCandles() {
  const st = document.getElementById("st");
  st.textContent = "LOADING...";
  try {
    const u1 = "https://api.twelvedata";
    const u2 = ".com/time_series?symbol=XAU/USD&interval=" + tf + "&outputsize=60&apikey=";
    const res = await fetch(u1 + u2 + API_KEY);
    const data = await res.json();
    if (data && data.values) {
      const bars = data.values.reverse().map(v => ({
        time: Math.floor(new Date(v.datetime.replace(" ", "T") + "Z").getTime() / 1000),
        open: parseFloat(v.open),
        high: parseFloat(v.high),
        low: parseFloat(v.low),
        close: parseFloat(v.close)
      }));
      candleSeries.setData(bars);
      lastCandle = bars[bars.length - 1];
      price = lastCandle.close;
      st.textContent = "LIVE-TD";
      st.style.color = "#10b981";
      chart.timeScale().fitContent();
      drawLevels();
      return;
    }
  } catch (e) {}
  st.textContent = "FEED-WAIT";
  drawLevels();
}

async function liveTick() {
  if (!lastCandle) return;
  try {
    const u1 = "https://api.twelvedata";
    const u2 = ".com/price?symbol=XAU/USD&apikey=";
    const res = await fetch(u1 + u2 + API_KEY);
    const data = await res.json();
    if (data && data.price) {
      price = parseFloat(data.price);
    } else {
      price = parseFloat((price + (Math.random() - 0.49) * 0.6).toFixed(2));
    }
  } catch (e) {
    price = parseFloat((price + (Math.random() - 0.49) * 0.6).toFixed(2));
  }

  lastCandle.close = price;
  if (price > lastCandle.high) lastCandle.high = price;
  if (price < lastCandle.low) lastCandle.low = price;
  candleSeries.update(lastCandle);
  drawLevels();
}

document.querySelectorAll(".tf").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tf").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    tf = btn.dataset.tf;
    document.getElementById("tflbl").textContent = btn.textContent;
    loadCandles();
  });
});

document.getElementById("btn-full").addEventListener("click", () => {
  const card = document.getElementById("chart-card");
  card.classList.toggle("chart-full");
  const isFull = card.classList.contains("chart-full");
  document.getElementById("btn-full").textContent = isFull ? "✕ کوچک" : "⛶ کلان";
  chart.applyOptions({ width: chartBox.clientWidth, height: chartBox.clientHeight });
});

window.addEventListener("resize", () => {
  chart.applyOptions({ width: chartBox.clientWidth, height: chartBox.clientHeight });
});

document.getElementById("btn-ref").addEventListener("click", loadCandles);
document.getElementById("btn-scrl").addEventListener("click", () => {
  document.getElementById("mt5").scrollIntoView({ behavior: "smooth" });
});
document.getElementById("btn-on").addEventListener("click", () => {
  active = true;
  document.getElementById("botst").textContent = "● BOT ARMED";
  document.getElementById("botst").style.color = "#10b981";
  drawLevels();
});
document.getElementById("btn-off").addEventListener("click", () => {
  active = false;
  document.getElementById("botst").textContent = "■ BOT HALTED";
  document.getElementById("botst").style.color = "#f43f5e";
  drawLevels();
});
document.getElementById("btn-cpy").addEventListener("click", () => {
  navigator.clipboard.writeText(document.getElementById("jout").textContent);
  alert("MT5 JSON Copied!");
});
["lot", "dtp", "dsl"].forEach(id => {
  document.getElementById(id).addEventListener("input", drawLevels);
});

loadCandles();
setInterval(liveTick, 4000);
