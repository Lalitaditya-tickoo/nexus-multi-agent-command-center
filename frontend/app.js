// ================================================================
// NEXUS MK II — Frontend
// Boot sequence · Audio visualizer · Process stream · Typewriter
// ================================================================

const $ = (id) => document.getElementById(id);

// State
const state = {
  ws: null,
  connected: false,
  history: [],
  listening: false,
  thinking: false,
  speaking: false,
  audioCtx: null,
  analyser: null,
  micStream: null,
  ttsAnalyser: null,
  bootStart: Date.now(),
  tokenCount: 0,
  toolCount: 0,
  logCount: 0,
};

// ================================================================
// BOOT SEQUENCE
// ================================================================
async function runBootSequence() {
  const log = $("boot-log");
  const bar = $("boot-bar-fill");
  const overlay = $("boot-overlay");

  const steps = [
    { text: "[ 0.001s ] INITIALIZING NEURAL CORE ...", cls: "boot-info", delay: 120 },
    { text: "[ 0.104s ] CORE ONLINE", cls: "boot-ok", delay: 100 },
    { text: "[ 0.208s ] LOADING MCP PROTOCOL ADAPTERS ...", cls: "boot-info", delay: 150 },
    { text: "[ 0.401s ] MCP PROTOCOL v2026.04 → READY", cls: "boot-ok", delay: 100 },
    { text: "[ 0.512s ] MOUNTING 13 TOOL HANDLERS ...", cls: "boot-info", delay: 140 },
    { text: "[ 0.697s ] TOOLS REGISTERED [news · weather · stocks · search · system]", cls: "boot-ok", delay: 130 },
    { text: "[ 0.845s ] INITIALIZING GEMINI NEURAL ENGINE ...", cls: "boot-info", delay: 150 },
    { text: "[ 1.020s ] GEMINI 2.5-FLASH → ONLINE", cls: "boot-ok", delay: 120 },
    { text: "[ 1.164s ] CALIBRATING VOICE PIPELINE ...", cls: "boot-info", delay: 140 },
    { text: "[ 1.308s ] STT/TTS ENGAGED", cls: "boot-ok", delay: 100 },
    { text: "[ 1.412s ] ESTABLISHING WEBSOCKET CHANNEL ...", cls: "boot-info", delay: 130 },
    { text: "[ 1.548s ] SECURE CHANNEL OPEN", cls: "boot-ok", delay: 100 },
    { text: "[ 1.650s ] ALL SYSTEMS NOMINAL · READY FOR THE BOSS", cls: "boot-ok", delay: 200 },
  ];

  let done = 0;
  for (const step of steps) {
    const line = document.createElement("div");
    line.className = `boot-log-line ${step.cls}`;
    line.textContent = step.text;
    log.appendChild(line);
    done++;
    bar.style.width = `${(done / steps.length) * 100}%`;
    await sleep(step.delay);
  }

  await sleep(500);
  overlay.classList.add("done");
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// ================================================================
// PROCESS LOG STREAM (left panel, terminal style)
// ================================================================
function logEvent(type, tag, message) {
  const logStream = $("log-stream");
  const now = new Date();
  const hh = String(now.getHours()).padStart(2, "0");
  const mm = String(now.getMinutes()).padStart(2, "0");
  const ss = String(now.getSeconds()).padStart(2, "0");
  const ms = String(now.getMilliseconds()).padStart(3, "0");

  const line = document.createElement("div");
  line.className = `log-line ${type}`;
  line.innerHTML = `
    <span class="log-time">${hh}:${mm}:${ss}.${ms}</span>
    <span class="log-tag">${escapeHtml(tag)}</span>
    <span class="log-msg">${escapeHtml(message)}</span>
  `;
  logStream.appendChild(line);

  // Keep only last 100 entries
  while (logStream.children.length > 100) {
    logStream.removeChild(logStream.firstChild);
  }

  logStream.scrollTop = logStream.scrollHeight;
  state.logCount++;
  $("log-count").textContent = `${state.logCount} EVENTS`;
}

// ================================================================
// CLOCK + MINI STATS
// ================================================================
function updateClock() {
  const now = new Date();
  const hh = String(now.getHours()).padStart(2, "0");
  const mm = String(now.getMinutes()).padStart(2, "0");
  const ss = String(now.getSeconds()).padStart(2, "0");
  $("clock").textContent = `${hh}:${mm}:${ss}`;

  const sysTime = $("system-time");
  if (sysTime) sysTime.textContent = `${hh}:${mm}`;

  // Uptime
  const uptime = Math.floor((Date.now() - state.bootStart) / 1000);
  const upMin = String(Math.floor(uptime / 60)).padStart(2, "0");
  const upSec = String(uptime % 60).padStart(2, "0");
  const statUp = $("stat-uptime");
  if (statUp) statUp.textContent = `${upMin}:${upSec}`;
}
setInterval(updateClock, 1000);
updateClock();

// Fake CPU/MEM/NET that drift around
function updateMiniStats() {
  const cpu = 22 + Math.round(Math.random() * 15) + (state.thinking ? 40 : 0);
  const mem = 34 + Math.round(Math.random() * 8);
  const net = state.thinking || state.speaking ? 60 + Math.round(Math.random() * 30) : 5 + Math.round(Math.random() * 10);

  const cpuCapped = Math.min(cpu, 98);
  $("cpu-bar").style.width = `${cpuCapped}%`;
  $("cpu-val").textContent = `${cpuCapped}%`;
  $("mem-bar").style.width = `${mem}%`;
  $("mem-val").textContent = `${mem}%`;
  $("net-bar").style.width = `${net}%`;
  $("net-val").textContent = `${net}%`;
}
setInterval(updateMiniStats, 1500);
updateMiniStats();

// ================================================================
// PARTICLE BACKGROUND
// ================================================================
(function setupParticles() {
  const canvas = $("particles-canvas");
  const ctx = canvas.getContext("2d");
  let particles = [];

  function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener("resize", resize);

  function seed() {
    particles = [];
    const count = Math.floor((canvas.width * canvas.height) / 24000);
    for (let i = 0; i < count; i++) {
      particles.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        vx: (Math.random() - 0.5) * 0.15,
        vy: (Math.random() - 0.5) * 0.15,
        r: Math.random() * 1.5 + 0.3,
        alpha: Math.random() * 0.5 + 0.1,
      });
    }
  }
  seed();

  function tick() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < 0) p.x = canvas.width;
      if (p.x > canvas.width) p.x = 0;
      if (p.y < 0) p.y = canvas.height;
      if (p.y > canvas.height) p.y = 0;
      ctx.fillStyle = `rgba(93, 220, 255, ${p.alpha})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }
    requestAnimationFrame(tick);
  }
  tick();
})();

// ================================================================
// AUDIO VISUALIZER (the big one)
// ================================================================
const vizCanvas = $("viz-canvas");
const vizCtx = vizCanvas.getContext("2d");
const vizContainer = vizCanvas.parentElement;

function resizeViz() {
  const rect = vizContainer.getBoundingClientRect();
  vizCanvas.width = rect.width * devicePixelRatio;
  vizCanvas.height = rect.height * devicePixelRatio;
  vizCanvas.style.width = rect.width + "px";
  vizCanvas.style.height = rect.height + "px";
  vizCtx.setTransform(1, 0, 0, 1, 0, 0);
  vizCtx.scale(devicePixelRatio, devicePixelRatio);
}
resizeViz();
window.addEventListener("resize", resizeViz);

function drawViz(timestamp) {
  const w = vizCanvas.width / devicePixelRatio;
  const h = vizCanvas.height / devicePixelRatio;
  vizCtx.clearRect(0, 0, w, h);

  // Get audio data if we have analyser
  let data = null;
  if (state.analyser && state.listening) {
    data = new Uint8Array(state.analyser.frequencyBinCount);
    state.analyser.getByteFrequencyData(data);
  } else if (state.ttsAnalyser && state.speaking) {
    data = new Uint8Array(state.ttsAnalyser.frequencyBinCount);
    state.ttsAnalyser.getByteFrequencyData(data);
  }

  // Color based on state
  let color = "rgba(93, 220, 255,";
  if (state.listening) color = "rgba(255, 181, 71,";
  else if (state.thinking) color = "rgba(255, 79, 199,";
  else if (state.speaking) color = "rgba(61, 220, 151,";

  // Draw symmetric bars from center outwards
  const centerX = w / 2;
  const centerY = h / 2;
  const barCount = 64;
  const barWidth = 3;
  const gap = 2;

  for (let i = 0; i < barCount; i++) {
    let amplitude = 0;

    if (data && data.length > 0) {
      // Real audio data
      const idx = Math.floor((i / barCount) * data.length * 0.7);
      amplitude = (data[idx] / 255) * 80;
    } else {
      // Ambient idle animation — gentle sine waves
      const t = timestamp * 0.001;
      amplitude = 4 + Math.sin(t * 2 + i * 0.3) * 3 + Math.sin(t * 3 + i * 0.15) * 2;
      if (state.thinking) amplitude += Math.sin(t * 6 + i * 0.5) * 10 + 10;
    }

    amplitude = Math.max(2, amplitude);

    // Left side
    const xL = centerX - (i + 1) * (barWidth + gap) - 60;
    const xR = centerX + i * (barWidth + gap) + 60;

    // Alpha fades for distant bars
    const alpha = Math.max(0.15, 1 - i / barCount);

    vizCtx.fillStyle = color + `${alpha})`;
    vizCtx.fillRect(xL, centerY - amplitude / 2, barWidth, amplitude);
    vizCtx.fillRect(xR, centerY - amplitude / 2, barWidth, amplitude);

    // Mirror (reflected below, fainter)
    vizCtx.fillStyle = color + `${alpha * 0.3})`;
    vizCtx.fillRect(xL, centerY + amplitude / 2 + 2, barWidth, amplitude * 0.4);
    vizCtx.fillRect(xR, centerY + amplitude / 2 + 2, barWidth, amplitude * 0.4);
  }

  requestAnimationFrame(drawViz);
}
requestAnimationFrame(drawViz);

function setVizState(newState) {
  vizContainer.classList.remove("listening", "thinking", "speaking");
  const stateEl = $("viz-state");

  if (newState === "listening") {
    vizContainer.classList.add("listening");
    stateEl.textContent = "LISTENING";
    state.listening = true; state.thinking = false; state.speaking = false;
  } else if (newState === "thinking") {
    vizContainer.classList.add("thinking");
    stateEl.textContent = "PROCESSING";
    state.thinking = true; state.listening = false; state.speaking = false;
  } else if (newState === "speaking") {
    vizContainer.classList.add("speaking");
    stateEl.textContent = "RESPONDING";
    state.speaking = true; state.listening = false; state.thinking = false;
  } else {
    stateEl.textContent = "STANDBY";
    state.listening = false; state.thinking = false; state.speaking = false;
  }
}

// ================================================================
// CONNECTION
// ================================================================
function setConnectionStatus(s, label) {
  const pill = $("connection-status");
  pill.classList.remove("online", "offline");
  pill.classList.add(s);
  pill.querySelector(".status-label").textContent = label;
  $("stat-status").textContent = label;
  $("stat-status").style.color = s === "online" ? "var(--success)" : "var(--danger)";
}

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    if (data.status === "online") {
      $("stat-tools").textContent = data.tools_available;
      $("stat-llm").textContent = (data.llm || "—").toUpperCase();
      $("llm-label").textContent = (data.llm || "").toUpperCase();
      logEvent("ok", "READY", `${data.tools_available} tools · ${data.llm}`);
      return true;
    }
  } catch (e) {}
  return false;
}

function connectWebSocket() {
  const wsUrl = `ws://${window.location.host}/ws/chat`;
  logEvent("info", "WS", `Connecting to ${wsUrl} ...`);
  state.ws = new WebSocket(wsUrl);

  state.ws.onopen = () => {
    state.connected = true;
    setConnectionStatus("online", "ONLINE");
    logEvent("ok", "WS", "Channel established · secure");
    checkHealth();
  };

  state.ws.onclose = () => {
    state.connected = false;
    setConnectionStatus("offline", "OFFLINE");
    logEvent("warn", "WS", "Disconnected · reconnecting in 2s");
    setTimeout(connectWebSocket, 2000);
  };

  state.ws.onerror = () => {
    setConnectionStatus("offline", "ERROR");
    logEvent("error", "WS", "Connection error");
  };

  state.ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    handleAgentEvent(msg);
  };
}

// ================================================================
// CHAT LOG
// ================================================================
function addMessage(role, content, opts = {}) {
  const log = $("chat-log");
  const msg = document.createElement("div");
  msg.className = `msg msg-${role}`;

  if (role === "nexus") {
    msg.innerHTML = `<div class="msg-label">NEXUS</div><div class="msg-content"></div>`;
  } else if (role === "user") {
    msg.innerHTML = `<div class="msg-label">BOSS</div><div class="msg-content"></div>`;
    msg.querySelector(".msg-content").textContent = content;
  } else if (role === "system") {
    msg.innerHTML = `<div class="msg-content"></div>`;
    msg.querySelector(".msg-content").textContent = content;
  }

  log.appendChild(msg);
  log.scrollTop = log.scrollHeight;
  return msg;
}

// Typewriter effect for NEXUS messages
async function typewriter(element, text, speed = 12) {
  element.classList.add("typing");
  element.textContent = "";
  for (let i = 0; i < text.length; i++) {
    element.textContent += text[i];
    // faster for spaces, slight randomization
    const delay = text[i] === " " ? 0 : speed + Math.random() * 8;
    if (i % 3 === 0) {
      const log = $("chat-log");
      log.scrollTop = log.scrollHeight;
    }
    await sleep(delay);
  }
  element.classList.remove("typing");
}

// ================================================================
// AGENT EVENT HANDLING
// ================================================================
let currentNexusMsg = null;
let currentNexusText = "";

function handleAgentEvent(event) {
  if (event.type === "agent_route") {
    const agents = (event.agents || []).map(a => a.toUpperCase()).join(" + ");
    logEvent("info", "ROUTE", `→ ${agents}`);
    $("tool-activity").textContent = `AGENTS: ${agents}`;
    // Show badge card briefly
    renderAgentRouteCard(event.agents || [], event.query || "");
  }
  else if (event.type === "tool_call") {
    setVizState("thinking");
    const agent = (event.agent || "general").toUpperCase();
    $("tool-activity").textContent = `[${agent}] ${event.name.toUpperCase()}`;
    const argStr = Object.keys(event.arguments || {}).length
      ? JSON.stringify(event.arguments)
      : "";
    logEvent("tool", agent.slice(0, 4), `${event.name}(${argStr})`);
    state.toolCount++;
    $("tools-fired").textContent = state.toolCount;
  }
  else if (event.type === "tool_result") {
    $("tool-activity").textContent = `← ${event.name.toUpperCase()}`;
    const resultLen = (event.result || "").length;
    logEvent("ok", "TOOL←", `${event.name} → ${resultLen} bytes`);
    renderCard(event.name, event.result, event.arguments);
  }
  else if (event.type === "tool_error") {
    $("tool-activity").textContent = `ERROR: ${event.name}`;
    logEvent("error", "TOOL!", `${event.name}: ${event.error}`);
  }
  else if (event.type === "text") {
    if (!currentNexusText) {
      // First chunk - create message, start typewriter
      currentNexusMsg = addMessage("nexus", "");
      currentNexusText = event.content;
      const contentEl = currentNexusMsg.querySelector(".msg-content");
      typewriter(contentEl, currentNexusText, 10);
    } else {
      // Append chunks (rare with Gemini but possible)
      currentNexusText += event.content;
      currentNexusMsg.querySelector(".msg-content").textContent = currentNexusText;
    }
    state.tokenCount += event.content.split(/\s+/).length;
    $("tokens-val").textContent = state.tokenCount;
  }
  else if (event.type === "done") {
    $("tool-activity").textContent = "IDLE";
    if (currentNexusText) {
      state.history.push({ role: "assistant", content: currentNexusText });
      logEvent("llm", "LLM", `response complete · ${currentNexusText.length} chars`);
      speak(currentNexusText);
    } else {
      setVizState("idle");
    }
    currentNexusMsg = null;
    currentNexusText = "";
  }
  else if (event.type === "error") {
    setVizState("idle");
    $("tool-activity").textContent = "ERROR";
    addMessage("system", `Error: ${event.message}`);
    logEvent("error", "ERR", event.message);
  }
}

// ================================================================
// SEND MESSAGE
// ================================================================
function sendMessage(text) {
  if (!text.trim() || !state.connected) return;

  addMessage("user", text);
  logEvent("user", "BOSS", text.slice(0, 50) + (text.length > 50 ? "..." : ""));
  state.history.push({ role: "user", content: text });

  setVizState("thinking");
  $("tool-activity").textContent = "THINKING";
  logEvent("info", "LLM→", "Gemini processing ...");

  state.ws.send(JSON.stringify({
    message: text,
    history: state.history.slice(0, -1),
  }));
}

// ================================================================
// SPEECH RECOGNITION (STT) + AUDIO ANALYSIS
// ================================================================
let recognition = null;

function setupRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    logEvent("warn", "STT", "Web Speech API not supported in this browser");
    $("voice-label").textContent = "VOICE UNSUPPORTED";
    $("voice-btn").disabled = true;
    return;
  }

  recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.lang = "en-US";

  let finalTranscript = "";

  recognition.onstart = () => {
    setVizState("listening");
    $("voice-btn").classList.add("listening");
    $("voice-label").textContent = "LISTENING...";
    finalTranscript = "";
    logEvent("info", "MIC", "Recording ...");
    if (state.speaking) {
      window.speechSynthesis.cancel();
      state.speaking = false;
    }
    startMicAnalysis();
  };

  recognition.onresult = (e) => {
    let interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      if (e.results[i].isFinal) finalTranscript += e.results[i][0].transcript;
      else interim += e.results[i][0].transcript;
    }
    const preview = (finalTranscript + interim).trim();
    if (preview) $("viz-state").textContent = `"${preview.slice(0, 30)}"`;
  };

  recognition.onend = () => {
    $("voice-btn").classList.remove("listening");
    $("voice-label").textContent = "HOLD TO SPEAK";
    stopMicAnalysis();

    if (finalTranscript.trim()) {
      logEvent("ok", "STT", `captured: "${finalTranscript.trim().slice(0, 40)}"`);
      sendMessage(finalTranscript.trim());
    } else {
      setVizState("idle");
      logEvent("warn", "STT", "No speech captured");
    }
  };

  recognition.onerror = (e) => {
    $("voice-btn").classList.remove("listening");
    $("voice-label").textContent = "HOLD TO SPEAK";
    setVizState("idle");
    stopMicAnalysis();
    logEvent("error", "STT", e.error);
  };
}

async function startMicAnalysis() {
  try {
    if (!state.audioCtx) {
      state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (!state.micStream) {
      state.micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    }
    const source = state.audioCtx.createMediaStreamSource(state.micStream);
    state.analyser = state.audioCtx.createAnalyser();
    state.analyser.fftSize = 256;
    source.connect(state.analyser);
  } catch (e) {
    logEvent("warn", "MIC", "Audio analysis unavailable");
  }
}

function stopMicAnalysis() {
  state.analyser = null;
  // Keep mic stream active for faster re-start
}

function startListening() {
  if (!recognition || state.listening) return;
  try { recognition.start(); } catch (e) {}
}
function stopListening() {
  if (recognition && state.listening) recognition.stop();
}

// Click / hold for voice button
const voiceBtn = $("voice-btn");
let pressTimer = null;
let wasHold = false;

voiceBtn.addEventListener("mousedown", (e) => {
  e.preventDefault();
  wasHold = false;
  pressTimer = setTimeout(() => { wasHold = true; startListening(); }, 160);
});
voiceBtn.addEventListener("mouseup", () => {
  clearTimeout(pressTimer);
  if (wasHold) stopListening();
  else (state.listening ? stopListening() : startListening());
});
voiceBtn.addEventListener("mouseleave", () => { if (wasHold) stopListening(); clearTimeout(pressTimer); });
voiceBtn.addEventListener("touchstart", (e) => { e.preventDefault(); startListening(); }, { passive: false });
voiceBtn.addEventListener("touchend", (e) => { e.preventDefault(); stopListening(); });

// ================================================================
// SPEECH SYNTHESIS (TTS)
// ================================================================
function speak(text) {
  if (!window.speechSynthesis) return;
  window.speechSynthesis.cancel();

  const cleaned = text
    .replace(/[*_`#]/g, "")
    .replace(/\n+/g, ". ")
    .replace(/https?:\/\/\S+/g, "")
    .replace(/[•▲▼📈📉]/g, "")
    .trim();

  if (!cleaned) { setVizState("idle"); return; }

  const utter = new SpeechSynthesisUtterance(cleaned);
  const voices = window.speechSynthesis.getVoices();
  const preferred =
    voices.find(v => v.name.includes("Google UK English Female")) ||
    voices.find(v => v.name.includes("Microsoft Zira")) ||
    voices.find(v => v.name.includes("Samantha")) ||
    voices.find(v => v.lang.startsWith("en") && v.name.toLowerCase().includes("female")) ||
    voices.find(v => v.lang.startsWith("en"));
  if (preferred) utter.voice = preferred;
  utter.rate = 1.05;
  utter.pitch = 1.0;

  utter.onstart = () => {
    setVizState("speaking");
    logEvent("llm", "TTS", `speaking · ${cleaned.length} chars`);
  };
  utter.onend = () => {
    setVizState("idle");
  };

  window.speechSynthesis.speak(utter);
}
if (window.speechSynthesis) {
  window.speechSynthesis.onvoiceschanged = () => {};
}

// ================================================================
// DYNAMIC CARDS
// ================================================================
function renderCard(toolName, result, args) {
  const hint = document.querySelector(".card-hint");
  if (hint) hint.remove();

  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  if (toolName === "get_weather" || toolName === "get_weather_forecast") renderWeatherCard(result, time);
  else if (toolName === "get_stock_price" || toolName === "get_crypto_price") renderStockCard(result, time);
  else if (toolName === "get_market_status") renderMarketCard(result, time);
  else if (toolName.includes("news")) renderNewsCard(toolName, result, time);
  else if (toolName === "search_web") renderSearchCard(result, args, time);
  else if (toolName === "get_current_time") renderTimeCard(result, time);
  else if (toolName === "get_trending_repos" || toolName === "search_github" || toolName === "get_github_user" || toolName === "get_github_repo") renderGithubCard(toolName, result, time);
  else if (toolName.includes("vault")) renderVaultCard(toolName, result, time);
  else if (toolName.includes("event") || toolName === "add_event" || toolName === "list_events" || toolName === "remove_event") renderCalendarCard(toolName, result, time);
  else renderGenericCard(toolName, result, time);
}

function renderAgentRouteCard(agents, query) {
  const hint = document.querySelector(".card-hint");
  if (hint) hint.remove();

  // Remove any existing route card (only show latest)
  const existingRoute = document.querySelector(".card-route");
  if (existingRoute) existingRoute.remove();

  const agentColors = {
    research: "#5ddcff",
    finance:  "#ffb547",
    personal: "#ff4fc7",
    general:  "#3ddc97",
  };

  const badges = agents.map(a => {
    const color = agentColors[a] || "#5ddcff";
    return `<span class="agent-badge" style="color:${color};border-color:${color}40;background:${color}15;">${a.toUpperCase()}</span>`;
  }).join("");

  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const card = document.createElement("div");
  card.className = "card card-route";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">ORCHESTRATION</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body">
      <div style="font-size:10px;color:var(--text-2);letter-spacing:0.1em;margin-bottom:8px;">
        Q: ${escapeHtml(query)}
      </div>
      <div style="font-size:9px;color:var(--text-3);letter-spacing:0.2em;margin-bottom:6px;">
        ENGAGED AGENTS
      </div>
      <div class="agent-badges">${badges}</div>
    </div>
  `;
  prependCard(card);
}

function renderGithubCard(toolName, text, time) {
  const tag = toolName === "get_trending_repos" ? "TRENDING" :
              toolName === "search_github" ? "GITHUB SEARCH" :
              toolName === "get_github_user" ? "GITHUB USER" : "GITHUB REPO";
  const card = document.createElement("div");
  card.className = "card card-raw";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag" style="color:#ff4fc7">${tag}</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body"><pre>${escapeHtml(text.slice(0, 1200))}</pre></div>
  `;
  prependCard(card);
}

function renderVaultCard(toolName, text, time) {
  const tag = toolName === "save_to_vault" ? "VAULT SAVE" :
              toolName === "read_from_vault" ? "VAULT READ" :
              toolName === "search_vault" ? "VAULT SEARCH" : "VAULT";
  const card = document.createElement("div");
  card.className = "card card-raw";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag" style="color:#ff4fc7">${tag}</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body"><pre>${escapeHtml(text.slice(0, 1000))}</pre></div>
  `;
  prependCard(card);
}

function renderCalendarCard(toolName, text, time) {
  const tag = toolName === "add_event" ? "EVENT ADDED" :
              toolName === "remove_event" ? "EVENT REMOVED" : "CALENDAR";
  const card = document.createElement("div");
  card.className = "card card-raw";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag" style="color:#ff4fc7">${tag}</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body"><pre>${escapeHtml(text.slice(0, 1000))}</pre></div>
  `;
  prependCard(card);
}

function renderWeatherCard(text, time) {
  const tempMatch = text.match(/Current:\s*(-?\d+)°C/);
  const descMatch = text.match(/Condition:\s*(.+)/);
  const locMatch = text.match(/WEATHER IN (.+)/);
  const humMatch = text.match(/Humidity:\s*(\d+)/);
  const windMatch = text.match(/Wind:\s*(.+)/);
  const rangeMatch = text.match(/range:\s*(.+)/);

  const temp = tempMatch ? tempMatch[1] : "—";
  const desc = descMatch ? descMatch[1].trim() : "";
  const loc = locMatch ? locMatch[1].trim() : "";

  const card = document.createElement("div");
  card.className = "card card-weather";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">WEATHER</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body">
      <div class="weather-location">${escapeHtml(loc)}</div>
      <div class="weather-main">
        <div class="weather-temp">${temp}°</div>
        <div class="weather-desc">${escapeHtml(desc)}</div>
      </div>
      ${humMatch ? `<div class="stat-row"><span>HUMIDITY</span><span class="stat-val">${humMatch[1]}%</span></div>` : ""}
      ${windMatch ? `<div class="stat-row"><span>WIND</span><span class="stat-val">${escapeHtml(windMatch[1])}</span></div>` : ""}
      ${rangeMatch ? `<div class="stat-row"><span>RANGE</span><span class="stat-val">${escapeHtml(rangeMatch[1])}</span></div>` : ""}
    </div>
  `;
  prependCard(card);
}

function renderStockCard(text, time) {
  const priceMatch = text.match(/Price:\s*(.+)/);
  const changeMatch = text.match(/Change:\s*([+-]?[\d.]+)\s*\(([+-]?[\d.]+)%/);
  const nameMatch = text.match(/[📈📉]\s*(.+?)\s*\(([^)]+)\)/);
  const crypto24hMatch = text.match(/24h Change:\s*([+-]?[\d.]+)%/);
  const rangeMatch = text.match(/Day Range:\s*(.+)/);
  const volMatch = text.match(/Volume:\s*(.+)/);

  const name = nameMatch ? nameMatch[1] : (text.match(/\$(\w+)/) || [])[1] || "ASSET";
  const ticker = nameMatch ? nameMatch[2] : "";
  const price = priceMatch ? priceMatch[1] : "—";
  const change = changeMatch ? `${changeMatch[1]} (${changeMatch[2]}%)` : crypto24hMatch ? `${crypto24hMatch[1]}%` : "";
  const isDown = change.startsWith("-");

  const card = document.createElement("div");
  card.className = "card card-stock";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">${ticker ? "STOCK" : "CRYPTO"}</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body">
      <div class="stock-ticker">${escapeHtml(name)}</div>
      <div class="stock-price ${isDown ? 'stock-down' : 'stock-up'}">${escapeHtml(price)}</div>
      <div class="stock-change ${isDown ? 'stock-down' : 'stock-up'}">${isDown ? '▼' : '▲'} ${escapeHtml(change)}</div>
      ${rangeMatch ? `<div class="stat-row"><span>DAY RANGE</span><span class="stat-val">${escapeHtml(rangeMatch[1])}</span></div>` : ""}
      ${volMatch ? `<div class="stat-row"><span>VOLUME</span><span class="stat-val">${escapeHtml(volMatch[1])}</span></div>` : ""}
    </div>
  `;
  prependCard(card);
}

function renderMarketCard(text, time) {
  const lines = text.split("\n").filter(l => l.match(/[▲▼].+:/));
  const rows = lines.map(l => {
    const m = l.match(/([▲▼])\s*(.+?):\s*(.+?)\s*\(([+-]?[\d.]+%)\)/);
    if (!m) return "";
    const [, arrow, name, price, pct] = m;
    const cls = arrow === "▲" ? "stock-up" : "stock-down";
    return `
      <div class="stat-row">
        <span>${escapeHtml(name)}</span>
        <span class="${cls}">${arrow} ${escapeHtml(price)} (${escapeHtml(pct)})</span>
      </div>
    `;
  }).join("");

  const card = document.createElement("div");
  card.className = "card";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">GLOBAL MARKETS</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body">${rows || `<pre>${escapeHtml(text.slice(0,400))}</pre>`}</div>
  `;
  prependCard(card);
}

function renderNewsCard(toolName, text, time) {
  const category = toolName.replace("get_", "").replace("_news", "").toUpperCase();
  const items = text.split(/\n(?=• )/).filter(x => x.startsWith("•")).slice(0, 4);

  let itemsHtml = items.map(item => {
    const lines = item.split("\n");
    const title = lines[0].replace(/^• /, "").trim();
    const summary = lines.slice(1).join(" ").trim().slice(0, 140);
    return `
      <div class="news-item">
        <div class="news-title">${escapeHtml(title)}</div>
        ${summary ? `<div class="news-summary">${escapeHtml(summary)}...</div>` : ''}
      </div>
    `;
  }).join("");

  if (!itemsHtml) itemsHtml = `<pre style="font-size:10px;white-space:pre-wrap">${escapeHtml(text.slice(0, 500))}</pre>`;

  const card = document.createElement("div");
  card.className = "card card-news";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">${category} NEWS</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body">${itemsHtml}</div>
  `;
  prependCard(card);
}

function renderSearchCard(text, args, time) {
  const query = args?.query || "";
  const card = document.createElement("div");
  card.className = "card card-raw";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">SEARCH</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body">
      <div style="color:var(--amber);font-size:10px;letter-spacing:0.15em;margin-bottom:6px">Q: ${escapeHtml(query)}</div>
      <pre>${escapeHtml(text.slice(0, 1200))}</pre>
    </div>
  `;
  prependCard(card);
}

function renderTimeCard(text, time) {
  const card = document.createElement("div");
  card.className = "card";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">TIME SYNC</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body">
      <pre style="font-size:11px;white-space:pre-wrap;color:var(--accent);text-align:center;padding:8px 0">${escapeHtml(text)}</pre>
    </div>
  `;
  prependCard(card);
}

function renderGenericCard(toolName, text, time) {
  const card = document.createElement("div");
  card.className = "card card-raw";
  card.innerHTML = `
    <div class="card-header">
      <span class="card-tag">${toolName.replace(/_/g, ' ').toUpperCase()}</span>
      <span class="card-time">${time}</span>
    </div>
    <div class="card-body"><pre>${escapeHtml(text.slice(0, 900))}</pre></div>
  `;
  prependCard(card);
}

function prependCard(card) {
  const grid = $("cards-grid");
  const systemCard = grid.querySelector(".card-system");
  if (systemCard) systemCard.insertAdjacentElement("afterend", card);
  else grid.insertBefore(card, grid.firstChild);

  const dyn = grid.querySelectorAll(".card:not(.card-system):not(.card-hint)");
  if (dyn.length > 10) dyn[dyn.length - 1].remove();
}

function escapeHtml(s) {
  if (s === null || s === undefined) return "";
  return String(s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}

// ================================================================
// TEXT FORM + KEYBOARD SHORTCUTS
// ================================================================
$("text-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const v = $("text-input").value.trim();
  if (!v) return;
  sendMessage(v);
  $("text-input").value = "";
});

document.addEventListener("keydown", (e) => {
  // Ignore if typing in input
  if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") {
    if (e.key === "Escape") e.target.blur();
    return;
  }

  // Space = hold to talk
  if (e.code === "Space" && !e.repeat) {
    e.preventDefault();
    startListening();
  }
  // / = focus input
  if (e.key === "/") {
    e.preventDefault();
    $("text-input").focus();
  }
  // Escape = cancel
  if (e.key === "Escape") {
    stopListening();
    if (state.speaking) window.speechSynthesis.cancel();
    setVizState("idle");
  }
});
document.addEventListener("keyup", (e) => {
  if (e.code === "Space" && e.target.tagName !== "INPUT") {
    e.preventDefault();
    stopListening();
  }
});

// ================================================================
// INIT
// ================================================================
(async function init() {
  logEvent("info", "INIT", "NEXUS MK II initializing ...");
  await runBootSequence();
  setupRecognition();
  connectWebSocket();
  logEvent("ok", "BOOT", "All systems online · ready for the boss");
})();
