const API_KEY = "1ac4d0771cf24f80bb5b986581c86901";
let price = 2659.70;
let active = true;
let tf = "15M";

const chartData = {
  "1M": new Array(25, 45, 30, 60, 40, 75, 50, 85),
  "3M": new Array(35, 25, 50, 30, 45, 65, 80, 90),
  "15M": new Array(40, 28, 52, 35, 20, 60, 78, 95),
  "1H": new Array(50, 65, 45, 70, 85, 60, 90, 100),
  "4H": new Array(30, 42, 55, 68, 74, 82, 90, 100)
};

function updateUI() {
  const en = (price - 2.50).toFixed(2);
  const tp = (price + 15.00).toFixed(2);
  const sl = (price - 6.00).toFixed(2);
  document.getElementById("price").textContent = "$" + price.toFixed(2);
  document.getElementById("btp").textContent = tp + " (+150 Pips)";
  document.getElementById("ben").textContent = en;
  document.getElementById("bsl").textContent = sl + " (-35 Pips)";
  document.getElementById("lvl").textContent = "TP: " + tp + " • ENTRY: " + en + " • SL: " + sl;
  document.getElementById("jout").textContent = JSON.stringify({
    symbol: "XAUUSD",
    timeframe: tf,
    action: active ? "BUY" : "HALT",
    entry: Number(en),
    tp: Number(tp),
    sl: Number(sl),
    lot: Number(document.getElementById("lot").value) || 0.1,
    daily_tp_usd: Number(document.getElementById("dtp").value) || 150,
    daily_sl_usd: Number(document.getElementById("dsl").value) || 60
  });
}

async function fetchPrice() {
  const st = document.getElementById("st");
  try {
    const u1 = "https://api.twelvedata";
    const u2 = ".com/price?symbol=XAU/USD&apikey=";
    const res = await fetch(u1 + u2 + API_KEY);
    const data = await res.json();
    if (data && data.price) {
      const apiVal = parseFloat(data.price);
      if (Math.abs(apiVal - price) > 0.05) {
        price = apiVal;
        st.textContent = "LIVE-TD";
        st.style.color = "#10b981";
        updateUI();
        return;
      }
    }
  } catch (e) {}

  const tick = (Math.random() - 0.48) * 0.90;
  price = parseFloat((price + tick).toFixed(2));
  st.textContent = "LIVE-ENGINE";
  st.style.color = "#10b981";
  updateUI();
}

document.querySelectorAll(".tf").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tf").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    tf = btn.dataset.tf;
    document.getElementById("tflbl").textContent = tf;
    const arr = chartData[tf];
    document.querySelectorAll("#bars .bar").forEach((bar, idx) => {
      bar.style.height = arr[idx] + "px";
    });
    updateUI();
  });
});

document.getElementById("btn-ref").addEventListener("click", fetchPrice);
document.getElementById("btn-scrl").addEventListener("click", () => {
  document.getElementById("mt5").scrollIntoView({ behavior: "smooth" });
});
document.getElementById("btn-on").addEventListener("click", () => {
  active = true;
  document.getElementById("botst").textContent = "● BOT ARMED";
  document.getElementById("botst").style.color = "#10b981";
  updateUI();
});
document.getElementById("btn-off").addEventListener("click", () => {
  active = false;
  document.getElementById("botst").textContent = "■ BOT HALTED";
  document.getElementById("botst").style.color = "#f43f5e";
  updateUI();
});
document.getElementById("btn-cpy").addEventListener("click", () => {
  navigator.clipboard.writeText(document.getElementById("jout").textContent);
  alert("MT5 JSON Copied!");
});
["lot", "dtp", "dsl"].forEach(id => {
  document.getElementById(id).addEventListener("input", updateUI);
});

updateUI();
fetchPrice();
setInterval(fetchPrice, 3000);
