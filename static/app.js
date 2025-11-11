const datetimeEl = document.getElementById("datetime");
const weatherResult = document.getElementById("weatherResult");
const btnFetch = document.getElementById("btnFetch");
const cityInput = document.getElementById("cityInput");
const chatWindow = document.getElementById("chatWindow");
const userInput = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const btnClearHistory = document.getElementById("btnClearHistory");

function updateDateTime(){
  fetch("/api/datetime")
    .then(r => r.json())
    .then(j => {
      datetimeEl.textContent = `${j.date} • ${j.time}`;
    })
    .catch(e => {
      datetimeEl.textContent = "Server time unavailable";
      console.error(e);
    });
}
updateDateTime();
setInterval(updateDateTime, 1000);

function showWeather(data){
  if (!data) {
    weatherResult.innerHTML = '<p class="hint">No weather data.</p>';
    return;
  }
  weatherResult.innerHTML = `
    <div class="weather-row">
      <img src="${data.weather.icon_url}" alt="icon" width="80" height="80" />
      <div>
        <div style="font-weight:700">${data.location}</div>
        <div style="display:flex;gap:12px;align-items:center">
          <div class="weather-temp">${Math.round(data.temp)}°C</div>
          <div class="weather-desc">${data.weather.description}</div>
        </div>
        <div style="margin-top:10px;color:var(--muted);font-size:14px">
          Feels like: ${Math.round(data.feels_like ?? data.temp)}°C • Humidity: ${data.humidity ?? "N/A"}%
        </div>
      </div>
    </div>
  `;
}

async function fetchWeatherByCity(city){
  weatherResult.innerHTML = "<p class='hint'>Loading…</p>";
  try{
    const res = await fetch(`/api/weather?city=${encodeURIComponent(city)}`);
    if (!res.ok) {
      const err = await res.json().catch(()=>({detail:res.statusText}));
      throw new Error(err.detail || res.statusText);
    }
    const j = await res.json();
    showWeather(j);
  }catch(err){
    weatherResult.innerHTML = `<p class="hint">Error: ${err.message}</p>`;
  }
}

btnFetch.addEventListener("click", () => {
  const city = cityInput.value.trim();
  if(!city) return alert("Enter a city name.");
  fetchWeatherByCity(city);
});

// CHAT
function appendMessage(text, from="assistant") {
  const wrapper = document.createElement("div");
  wrapper.className = "message " + (from === "user" ? "user":"assistant");
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerText = text;
  wrapper.appendChild(bubble);
  chatWindow.appendChild(wrapper);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

async function sendMessage() {
  const text = userInput.value.trim();
  if(!text) return;
  appendMessage(text, "user");
  userInput.value = "";
  const loading = document.createElement("div");
  loading.className = "message assistant";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerText = "Thinking…";
  loading.appendChild(bubble);
  chatWindow.appendChild(loading);
  chatWindow.scrollTop = chatWindow.scrollHeight;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({message: text, include_history: true})
    });
    const j = await res.json();
    loading.remove();
    if(!res.ok || !j.ok) {
      appendMessage("Error: " + (j.error || JSON.stringify(j)), "assistant");
      return;
    }
    appendMessage(j.response, "assistant");
  } catch(e) {
    loading.remove();
    appendMessage("Network error: " + e.message, "assistant");
  }
}

sendBtn.addEventListener("click", sendMessage);
userInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

btnClearHistory.addEventListener("click", async () => {
  if(!confirm("Clear client chat view? This does not delete server file.")) return;
  chatWindow.innerHTML = "";
  appendMessage("History cleared (client view). To delete server file, remove chat_history.json on the server.", "assistant");
});
