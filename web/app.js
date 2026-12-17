const API = "http://localhost:8000";
const LABEL = { good: "Good", moderate: "Moderate", poor: "Poor", very_poor: "Very poor", severe: "Severe" };
const $ = (id) => document.getElementById(id);

async function fillLocalities() {
  const res = await fetch(`${API}/localities`);
  const rows = await res.json();
  $("locality").innerHTML = rows.map((r) => `<option value="${r.id}">${r.name}</option>`).join("");
}

function card(w) {
  const flags = [
    w.mask ? "Mask on" : "",
    w.inhaler ? "Carry inhaler" : "",
    w.take_car ? "Take the car" : "",
  ].filter(Boolean);
  return `<div class="card ${w.band}">
    <h2>${w.start} – ${w.end}</h2>
    <div class="band">${LABEL[w.band]} · AQI ${w.effective_aqi}</div>
    <p>${w.reason}</p>
    <div class="flags">${flags.map((f) => `<span class="flag">${f}</span>`).join("")}</div>
  </div>`;
}

$("ask").addEventListener("click", async () => {
  $("ask").disabled = true;
  try {
    const res = await fetch(`${API}/windows`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        locality_id: $("locality").value,
        child_age: Number($("age").value),
        planned_time: $("time").value,
      }),
    });
    const data = await res.json();
    $("meta").textContent = `Nearest station ${data.nearest_km} km away · newest reading ${data.newest_minutes} min old · coverage ${data.coverage}`;
    $("cards").innerHTML = data.windows.map(card).join("");
  } catch (err) {
    $("meta").textContent = "The station feed did not answer. Try again.";
    $("cards").innerHTML = "";
  } finally {
    $("ask").disabled = false;
  }
});

fillLocalities();