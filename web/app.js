const API = location.origin + "/";
const LABEL = { good: "Good", moderate: "Moderate", poor: "Poor", very_poor: "Very poor", severe: "Severe", hazardous: "Hazardous" };
const PRESETS = [
  { text: "Toddler · Anand Vihar · 7 AM", id: "anand-vihar", age: 3, time: "07:00" },
  { text: "School run · Rohini · 8 AM", id: "rohini", age: 8, time: "08:00" },
  { text: "Afternoon · Najafgarh · 3 PM", id: "najafgarh", age: 12, time: "15:00" },
];
const $ = (id) => document.getElementById(id);

async function call(path, options = {}, ms = 9000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ms);
  try {
    return await fetch(`${API}${path}`, { ...options, signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function boot() {
  try {
    const rows = await (await call("/localities")).json();
    $("locality").innerHTML = rows.map((r) => `<option value="${r.id}">${r.name}</option>`).join("");
  } catch {
    $("locality").innerHTML = `<option value="">feed unavailable</option>`;
  }
  $("presets").innerHTML = PRESETS.map(
    (p, i) => `<button class="chip" data-i="${i}">${p.text}</button>`
  ).join("");
  $("presets").addEventListener("click", (e) => {
    const chip = e.target.closest(".chip");
    if (!chip) return;
    const p = PRESETS[Number(chip.dataset.i)];
    $("locality").value = p.id;
    $("age").value = p.age;
    $("time").value = p.time;
    run();
  });
}

function skeleton() {
  $("cards").innerHTML = `<div class="skel"></div><div class="skel"></div><div class="skel"></div>`;
}

function card(w) {
  const flags = [w.mask && "Mask on", w.inhaler && "Carry inhaler", w.take_car && "Take the car"].filter(Boolean);
  return `<div class="card ${w.band}">
    <h2>${w.start} – ${w.end}</h2>
    <span class="band">${LABEL[w.band]} · AQI ${w.effective_aqi}</span>
    <p>${w.reason}</p>
    <div class="flags">${flags.map((f) => `<span class="flag">${f}</span>`).join("")}</div>
  </div>`;
}

async function ledger(id) {
  try {
    const rows = await (await call(`/stations/${id}`)).json();
    rows.sort((a, b) => a.distance_km - b.distance_km);
    $("ledger").innerHTML = rows
      .map((s) => {
        const m = Math.round(s.distance_km * 1000);
        const drop = s.age_minutes > 90;
        return `<tr class="${drop ? "drop" : ""}">
          <td>${s.name}</td>
          <td>${m < 1000 ? `${m} m` : `${s.distance_km.toFixed(1)} km`}</td>
          <td>${s.age_minutes} min</td>
          <td>${s.aqi}</td>
          <td><span class="pill ${drop ? "dropped" : "used"}">${drop ? "DROPPED" : "USED"}</span></td>
        </tr>`;
      })
      .join("");
  } catch {
    $("ledger").innerHTML = `<tr><td colspan="5">Station list unavailable.</td></tr>`;
  }
}

function stats(res) {
  $("s-ms").textContent = res.headers.get("X-Saans-Ms") ?? "–";
  $("s-cache").textContent = res.headers.get("X-Saans-Cache") ?? "–";
  $("s-src").textContent = res.headers.get("X-Saans-Source") ?? "–";
  $("s-drop").textContent = res.headers.get("X-Saans-Dropped") ?? "–";
}

async function run() {
  if (!$("locality").value) {
    $("meta").textContent = "No colonies loaded yet — reload the page.";
    return;
  }
  $("ask").disabled = true;
  $("meta").textContent = "Reading the nearest stations…";
  skeleton();
  const id = $("locality").value;
  try {
    const res = await call("/windows", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        locality_id: id,
        child_age: Number($("age").value),
        planned_time: $("time").value,
      }),
    });
    stats(res);
    if (!res.ok) {
      $("cards").innerHTML = "";
      $("meta").textContent =
        res.status === 503 ? "The station feed is quiet right now. Try another colony." : "That colony did not come back. Try another.";
      return;
    }
    const data = await res.json();
    $("meta").textContent = `Nearest station ${Math.round(data.nearest_km * 1000)} m · newest reading ${data.newest_minutes} min old · coverage ${data.coverage}`;
    $("cards").innerHTML = data.windows.map(card).join("");
    ledger(id);
  } catch {
    $("cards").innerHTML = "";
    $("meta").textContent = "The feed did not answer in time. Try again.";
  } finally {
    $("ask").disabled = false;
  }
}

$("ask").addEventListener("click", run);
boot();