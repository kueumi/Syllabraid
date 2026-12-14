"use strict";
const $ = (id) => document.getElementById(id);
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const icon = (n) =>
  `<svg aria-hidden="true"><use href="icons.svg#${n}"></use></svg>`;
document
  .querySelectorAll("[data-icon]")
  .forEach((e) => (e.outerHTML = icon(e.dataset.icon)));
const clock = (t) =>
  [Math.floor(t / 3600), Math.floor(t / 60) % 60, Math.floor(t) % 60]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
const modes = {
  fast: ["zap", "Fast", "A single quick pass for everyday recordings."],
  accurate: ["focus", "Accurate", "Recheck low-confidence speech locally."],
  adaptive: [
    "audio-lines",
    "Adaptive",
    "Budget CPU time across English speech.",
  ],
  offline: [
    "layers-3",
    "Maximum Offline",
    "Compare two local passes throughout.",
  ],
  hybrid: [
    "cloud-check",
    "Maximum Hybrid",
    "Verify disputes with paid AI on request.",
  ],
};
const names = {
  tiny: "Whisper Tiny",
  base: "Whisper Base",
  "base.en": "Whisper Base · EN",
  small: "Whisper Small",
  medium: "Whisper Medium",
  turbo: "Whisper Turbo",
  "large-v3": "Whisper Large v3",
  parakeet: "Parakeet TDT v3",
  speakers: "3D-Speaker",
};
const sizes = {
  tiny: "77 MB",
  base: "148 MB",
  "base.en": "148 MB",
  small: "490 MB",
  medium: "1.5 GB",
  turbo: "1.6 GB",
  "large-v3": "3.1 GB",
  parakeet: "670 MB",
  speakers: "40 MB",
};
let mode = "accurate",
  data = null,
  files = [],
  selected = null,
  loaded = null,
  timer,
  modal = "",
  busy = false,
  dirty = false;
async function api(path, opt = {}) {
  const res = await fetch("/api/" + path, {
    ...opt,
    headers: { "X-Syllabraid": "1", ...opt.headers },
  });
  if (!res.ok) {
    const e = await res.json().catch(() => null);
    throw Error(
      typeof e?.detail === "string"
        ? e.detail
        : "Request failed. Check the app console.",
    );
  }
  return res.json();
}
function toast(text) {
  $("toast").textContent = text;
  $("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => ($("toast").hidden = true), 5500);
}
window.addEventListener("unhandledrejection", (e) => toast(e.reason.message));
window.addEventListener("beforeunload", (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = true;
  }
});
function theme(dark) {
  document.documentElement.classList.toggle("dark", dark);
  $("theme").innerHTML = icon(dark ? "sun" : "moon");
  localStorage.setItem("theme", dark ? "dark" : "light");
}
theme(localStorage.getItem("theme") === "dark");
$("theme").onclick = () =>
  theme(!document.documentElement.classList.contains("dark"));
$("toggle").onclick = () =>
  document.body.classList.toggle(innerWidth > 900 ? "collapsed" : "open");
$("closeNav").onclick = $("shade").onclick = () =>
  document.body.classList.remove("open");
$("find").onclick = () => {
  $("filter").hidden = !$("filter").hidden;
  $("filter").value = "";
  $("filter").focus();
  library();
};
$("filter").oninput = library;
function choose(id) {
  if (dirty && !confirm("Discard your unsaved edit?")) return;
  dirty = false;
  document.body.classList.remove("open");
  $("player")?.pause();
  selected = id;
  loaded = null;
  $("review").onclick = $("review").onkeydown = null;
  $("review").replaceChildren();
  $("create").hidden = !!id;
  $("review").hidden = !id;
  $("title").textContent = id ? "Transcript" : "New transcript";
  window.scrollTo(0, 0);
  library();
  if (id) showJob();
}
$("new").onclick = () => choose(null);
function library() {
  if (!data) return;
  const rows = data.jobs.filter((j) =>
    j.name.toLowerCase().includes($("filter").value.toLowerCase()),
  );
  $("library").innerHTML =
    rows
      .map(
        (j) =>
          `<button class="job ${j.id === selected ? "active" : ""}" data-id="${j.id}">${icon("file-audio")}<span>${esc(j.name)}<small>${j.status === "done" ? clock(j.duration) + " · " + j.flags + " flagged" : esc(j.stage)}</small></span></button>`,
      )
      .join("") ||
    `<div class="empty">${icon("folder-open")}<b>${data.jobs.length ? "No matches" : "No transcripts yet"}</b>${data.jobs.length ? "" : "Your recordings will<br> appear here."}</div>`;
}
$("library").onclick = (e) => {
  const id = e.target.closest("[data-id]")?.dataset.id;
  if (id) choose(id);
};
let prior = null;
const pinned = {
  model: "tiny",
  second: "parakeet",
  precision: "int8",
  language: "en",
  device: "cpu",
};
function setMode(next) {
  if (
    next === "adaptive" &&
    $("language").value &&
    $("language").value !== "en"
  ) {
    toast("Adaptive is English only. Choose English or use another mode.");
    return;
  }
  if (next === "adaptive" && !prior) {
    prior = {};
    for (const [k, v] of Object.entries(pinned)) {
      prior[k] = $(k).value;
      $(k).value = v;
      $(k).disabled = true;
    }
  } else if (next !== "adaptive" && prior) {
    for (const [k, v] of Object.entries(prior)) {
      $(k).disabled = false;
      $(k).value = v;
    }
    prior = null;
  }
  $("adaptive").hidden = next !== "adaptive";
  mode = next;
  $("modes").innerHTML = Object.entries(modes)
    .map(
      ([id, [i, name, desc]]) =>
        `<button data-mode="${id}" aria-pressed="${id === mode}" class="mode ${id === mode ? "selected" : ""}">${icon(i)}<span class="radio"></span><h3>${name}</h3><small>${desc}</small></button>`,
    )
    .join("");
  $("privacy").innerHTML =
    mode === "hybrid"
      ? icon("cloud") + "Paid verification"
      : icon("shield-check") + "Local processing";
  $("hybrid").hidden = mode !== "hybrid";
  $("second").disabled = mode === "fast" || mode === "adaptive";
  $("consent").checked = false;
  hint();
}
$("modes").onclick = (e) => {
  const id = e.target.closest("[data-mode]")?.dataset.mode;
  if (id) {
    setMode(id);
    $("modes")
      .querySelector('[aria-pressed="true"]')
      .focus({ preventScroll: true });
  }
};
setMode(mode);
const lang = new Intl.DisplayNames(["en"], { type: "language" });
for (let i = 1; i <= 20; i++)
  $("speakers").add(new Option(i + " speaker" + (i > 1 ? "s" : ""), i));
for (const [id, n] of Object.entries(names))
  if (id !== "speakers") $("model").add(new Option(n, id));
$("model").value = "base";
$("second").add(new Option("Alternate beam size", ""));
for (const opt of $("model").options) $("second").add(opt.cloneNode(true));
$("advanced").onclick = () => {
  $("advancedPanel").hidden = !$("advancedPanel").hidden;
  $("advanced").setAttribute(
    "aria-expanded",
    String(!$("advancedPanel").hidden),
  );
};
$("dictionary").onchange = async () => {
  const file = $("dictionary").files[0];
  if (!file) return;
  $("dictionary").value = "";
  if (file.size > 370000)
    throw Error("Choose a glossary of up to 500 short lines.");
  $("glossary").value = await file.text();
};
$("browse").onclick = () => $("pick").click();
$("pick").onchange = () => {
  add($("pick").files);
  $("pick").value = "";
};
$("drop").ondragover = (e) => {
  e.preventDefault();
  $("drop").classList.add("over");
};
$("drop").ondragleave = () => $("drop").classList.remove("over");
$("drop").ondrop = (e) => {
  e.preventDefault();
  $("drop").classList.remove("over");
  add(e.dataTransfer.files);
};
$("sample").onclick = async () =>
  add([
    new File(
      [await (await fetch("sample.flac")).blob()],
      "LibriSpeech sample.flac",
      { type: "audio/flac" },
    ),
  ]);
function add(more) {
  files.push(...more);
  $("selected").innerHTML = files
    .map(
      (f, i) =>
        `<div class="file">${icon("file-audio")}<b>${esc(f.name)}</b><small>${(f.size / 1048576).toFixed(1)} MB</small><button aria-label="Remove file" data-remove="${i}">${icon("x")}</button></div>`,
    )
    .join("");
  $("consent").checked = false;
  hint();
}
$("selected").onclick = (e) => {
  const i = e.target.closest("[data-remove]")?.dataset.remove;
  if (i != null) {
    files.splice(+i, 1);
    add([]);
  }
};
function required() {
  return [
    ...new Set(
      [
        $("model").value,
        mode !== "fast" && $("second").value,
        +$("speakers").value && "speakers",
      ].filter(Boolean),
    ),
  ];
}
function hint() {
  if (!data) return;
  const language = $("language").value;
  const compatible = (n) =>
    !n || !language || data.languages[n].includes(language);
  for (const id of ["model", "second"]) {
    for (const option of $(id).options)
      option.disabled = !compatible(option.value);
    if (!compatible($(id).value)) {
      const choices = [
        "base",
        "tiny",
        "turbo",
        "small",
        "medium",
        "large-v3",
      ].filter(compatible);
      $(id).value =
        id === "second"
          ? ""
          : choices.find((n) => data.models[n]) || choices[0];
      toast(
        id === "second"
          ? "Incompatible second model cleared."
          : "Compatible model selected: " + names[$(id).value],
      );
    }
  }
  if ($("second").value === $("model").value && mode !== "adaptive")
    $("second").value = "";
  $("languageNote").textContent =
    $("model").value === "base.en"
      ? "English only. Language detection is unavailable."
      : $("model").value === "parakeet"
        ? "Parakeet recognizes 25 languages automatically. Selection declares the language for review, without forcing recognition."
        : language && language !== "en"
          ? "Experimental review uses timing and confidence cues. English cleanup is off."
          : "";
  $("languageNote").hidden = !$("languageNote").textContent;
  const missing = required().filter((n) => !data.models[n]);
  const installing = missing.some((n) => data.downloads[n] === "installing");
  const cost = +$("budget").value * files.length;
  $("key").textContent = data.key
    ? "Server key available. Clips are sent only for disagreements."
    : "Disabled. Start locally with SYLLABRAID_ENABLE_CLOUD=1 and your own OPENAI_API_KEY.";
  $("estimate").textContent =
    `Batch limit $​${cost.toFixed(2)} · About $0.01 per minute of submitted audio plus prompt and response tokens. Reservations can be higher.`;
  $("hint").innerHTML = missing.length
    ? icon("download") +
      "Model download · " +
      missing.map((n) => sizes[n]).join(" + ")
    : mode === "hybrid"
      ? icon("cloud") + "Per-file budget applies"
      : icon("lock-keyhole") + "Audio stays on this computer";
  $("start").innerHTML =
    (installing
      ? "Installing…"
      : missing.length
        ? "Install models"
        : "Transcribe" +
          (files.length > 1 ? " " + files.length + " files" : "")) +
    icon("arrow-right");
  $("start").disabled = busy || installing || (mode === "hybrid" && !data.key);
}
for (const id of ["model", "language", "second", "speakers", "budget"])
  $(id).oninput = hint;
async function install(name) {
  if (["parakeet", "speakers"].includes(name) && !data[name])
    throw Error("Install the " + name + " Python extra first.");
  await api("models/" + name, { method: "POST" });
  data.downloads[name] = "installing";
  hint();
  if (modal === "models") manager();
}
$("start").onclick = async () => {
  if (!data || busy) return;
  if (
    $("model").value === "parakeet" &&
    mode !== "fast" &&
    !$("second").value
  ) {
    $("advancedPanel").hidden = false;
    $("advanced").setAttribute("aria-expanded", "true");
    $("second").focus();
    toast("Select a Whisper cross-check, or use Fast to run only Parakeet.");
    return;
  }
  if (!files.length && required().every((n) => data.models[n])) {
    $("pick").click();
    return;
  }
  busy = true;
  hint();
  try {
    const missing = required().filter((n) => !data.models[n]);
    if (missing.length) {
      for (const n of missing) await install(n);
      toast("Model installation queued. See Model manager for status.");
      return;
    }
    if (!files.length) {
      $("pick").click();
      return;
    }
    const settings = {
      mode,
      clean: $("style").value === "clean",
      denoise: $("denoise").checked,
      consent: mode === "hybrid" && $("consent").checked,
    };
    for (const key of [
      "model",
      "second",
      "device",
      "language",
      "precision",
      "terms",
    ])
      settings[key] = $(key).value || (key === "terms" ? "" : null);
    if (mode === "fast") settings.second = null;
    for (const key of ["threads", "threshold", "budget", "speakers"])
      settings[key] = +$(key).value;
    settings.review_seconds = +$("review_seconds").value;
    settings.glossary = $("glossary")
      .value.split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (
      settings.glossary.length > 500 ||
      settings.glossary.some((s) => s.length > 180)
    )
      throw Error(
        "Use up to 500 glossary entries with at most 180 characters per line.",
      );
    if (mode === "adaptive") {
      settings.effort = +$("effort").value;
      settings.reserve = +$("reserve").value;
    }
    if (mode !== "hybrid") settings.budget = 0;
    if (mode === "hybrid" && !settings.consent)
      throw Error("Review the upload consent before using Hybrid.");
    let first = null;
    const batch = files.slice();
    if (
      mode === "hybrid" &&
      !confirm(
        "Send disputed audio and text for " +
          batch.length +
          " file(s) to OpenAI with a combined limit of $" +
          (settings.budget * batch.length).toFixed(2) +
          "?",
      )
    )
      return;
    for (const f of batch) {
      const form = new FormData();
      form.set("file", f);
      form.set("settings", JSON.stringify(settings));
      const { id } = await api("jobs", { method: "POST", body: form });
      first ??= id;
      files.splice(files.indexOf(f), 1);
    }
    await refresh();
    choose(first);
  } finally {
    busy = false;
    add([]);
  }
};
function manager() {
  $("content").innerHTML =
    "<p>Download once, then transcribe offline. Models are stored on this computer.</p>" +
    Object.keys(data.models)
      .map(
        (n) =>
          `<div class="modelRow"><div><b>${esc(names[n])}</b><small>${sizes[n]} · ${n === "speakers" ? "Anonymous speaker labels" : n === "parakeet" ? "25 European languages · CPU" : n === "base.en" ? "English" : "Multilingual"}</small></div>${data.models[n] ? "<span>Installed</span>" : data.downloads[n] === "installing" ? "<span>Installing…</span>" : `<button data-install="${n}">${icon("download")}${data.downloads[n] === "failed" ? "Retry" : "Install"}</button>`}</div>`,
      )
      .join("") +
    "<p>Whisper weights are MIT licensed. Parakeet is CC BY 4.0. See THIRD_PARTY.md for terms and attribution.</p>";
}
$("content").onclick = (e) => {
  const n = e.target.closest("[data-install]")?.dataset.install;
  if (n) install(n);
};
$("models").onclick = () => {
  if (!data) return;
  modal = "models";
  $("dialogTitle").textContent = "Model manager";
  manager();
  $("dialog").showModal();
};
$("help").onclick = () => {
  $("dialogTitle").textContent = "Help & privacy";
  $("content").innerHTML =
    `<h3>Get started</h3><p>Choose files or a sample. Install the selected model once, then press Transcribe. For two different engines, choose a second model in Advanced. Leave it blank for two Whisper search strategies.</p>
 <h3>Review uncertainty</h3><p>Select highlighted words to play their audio. Check disagreements to compare the exact phrases. Use the pencil to edit and the checkmark to save. Cleaned mode removes English fillers. JSON includes original word evidence.</p>
 <h3>Lecture review</h3><p>Adaptive chooses an English CPU decoder for each window. To use a single model with fitted risk estimates, select Fast, English, CPU and Tiny or Parakeet, with denoising off. Under Advanced, add a glossary and choose a listening time. Start review to hear high-priority cues. The queue and glossary reflect the original audio analysis. Use arrow keys within a cue and Enter to play a word. Save an edit with Ctrl or Command and Enter, or press Escape to cancel.</p>
 <h3>Where does my data go?</h3><p>Files are processed on the computer running this server. Audio, settings and transcripts stay in ~/.syllabraid until deleted. Hybrid alone sends clips and related text to OpenAI after consent. Resuming a Hybrid job continues under the same consent and budget.</p>
 <p>Sample from LibriSpeech, 1272-128104-0000, © 2014 Vassil Panayotov, CC BY 4.0. See THIRD_PARTY.md.</p>`;
  $("dialog").showModal();
};
$("closeDialog").onclick = () => $("dialog").close();
$("dialog").onclose = () => (modal = "");
async function refresh() {
  const prev = data;
  data = await api("status");
  if (!prev)
    for (const code of data.languages.turbo)
      if (code !== "en") $("language").add(new Option(lang.of(code), code));
  if (!prev && !data.models.base && mode !== "adaptive") {
    const n = Object.keys(names).find(
      (k) => k !== "speakers" && k !== "parakeet" && data.models[k],
    );
    if (n) $("model").value = n;
  }
  $("cpu").textContent = "CPU " + Math.round(data.cpu) + "%";
  $("ram").textContent = "RAM " + Math.round(data.ram) + "%";
  $("gpu").textContent = data.gpu || "";
  $("gpu").hidden = !data.gpu;
  $("installed").textContent = Object.values(data.models).filter(
    Boolean,
  ).length;
  if (modal === "models") manager();
  if (JSON.stringify(data.jobs) !== JSON.stringify(prev?.jobs)) library();
  for (const [n, state] of Object.entries(data.downloads))
    if (state === "failed" && prev?.downloads[n] !== "failed")
      toast(
        "Download failed. Check your connection and retry in Model manager.",
      );
  hint();
  if (selected) await showJob();
}
async function poll() {
  try {
    await refresh();
  } catch (e) {
    toast("Connection lost. Is Syllabraid running?");
  }
  setTimeout(poll, 1800);
}
async function showJob() {
  const j = data.jobs.find((j) => j.id === selected);
  if (!j || loaded === j.id) return;
  const path = "jobs/" + j.id;
  const banner = `<div class="intro"><h1>${esc(j.name)}</h1><button id="delete" aria-label="Delete recording" title="Delete recording">${icon("trash-2")}</button></div>`;
  if (j.status !== "done") {
    const running = ["queued", "running"].includes(j.status);
    $("review").innerHTML =
      banner +
      `<progress value="${j.progress}" max="1"></progress><p>${esc(j.stage)} · ${Math.floor(j.progress * 100)}% ${j.eta ? "· ~" + clock(j.eta) + " left" : ""}</p><div class="toolbar"><button id="manage">${running ? "Cancel" : "Resume"}</button></div>`;
    $("manage").onclick = async () => {
      if (
        !running &&
        j.settings.mode === "hybrid" &&
        !confirm(
          "Continue paid verification under the original file budget and upload consent?",
        )
      )
        return;
      const consent = j.settings.mode === "hybrid" ? "?consent=true" : "";
      await api(path + (running ? "/cancel" : "/resume" + consent), {
        method: "POST",
      });
      await refresh();
    };
    $("delete").hidden = running;
  } else {
    const doc = await api(path + "/result");
    if (selected !== j.id || loaded === j.id) return;
    loaded = j.id;
    transcript(doc, path, banner);
  }
  $("delete").onclick = async () => {
    if (!confirm("Delete this audio, transcript and checkpoints permanently?"))
      return;
    await api(path, { method: "DELETE" });
    dirty = false;
    choose(null);
    await refresh();
  };
}
function listeningPlan(doc) {
  const queue = doc.review ?? [],
    terms = doc.terminology ?? [],
    plan = doc.allocation;
  const sum = queue.reduce((s, q) => s + q.seconds, 0);
  const explain = plan
    ? `<details class="routing">
    <summary>Model choices · ${doc.audit.length} ${doc.audit.length === 1 ? "window" : "windows"} · ${plan.retries} rechecked · ${plan.predicted_cpu.toFixed(1)} of ${plan.estimated_ceiling.toFixed(1)} estimated CPU seconds</summary>
    <small>Estimated error means at least one edit in the decoded window. These estimates come from English audiobooks and can be wrong on new material. Measured decoder time including model load was ${plan.decoder_seconds.toFixed(1)} seconds${plan.decoder_cpu_seconds != null ? " (" + plan.decoder_cpu_seconds.toFixed(1) + " process CPU seconds)" : ""}.</small>
    <div class="evidence">${doc.audit.map((a) => `<button data-time="${a.offset}">${clock(a.offset)} · ${esc(a.routing.initial)}${a.routing.initial !== a.routing.final ? " → " + esc(a.routing.final) : ""} · ${Math.round(100 * a.risk.any_error)}% estimated error · ${a.candidates[0].words.length ? "" : "Check for missing speech · "}${a.routing.predicted_cpu.toFixed(1)} CPU s</button>`).join("")}</div>
    </details>`
    : doc.audit.some((a) => a.risk)
      ? `<details class="routing"><summary>Window risk · Single model</summary><small>Estimated chance of at least one error. These scores were fitted on English audiobooks. They can be unreliable on new material.</small>
      <div class="evidence">${doc.audit
        .filter((a) => a.risk)
        .map(
          (a) =>
            `<button data-time="${a.offset}">${clock(a.offset)} · ${Math.round(a.risk.any_error * 100)}% estimated error${a.candidates[0].words.length ? "" : " · Check for missing speech"}</button>`,
        )
        .join("")}</div></details>`
      : "";
  if (!queue.length && !terms.length) return explain;
  return (
    `<div class="review-plan">
    ${
      queue.length
        ? `<details><summary><strong>Listening queue</strong> · ${queue.length} ${queue.length === 1 ? "passage" : "passages"} · ${Math.ceil(sum - 1e-8)}s</summary>
    <div class="evidence">${queue.map((q, i) => `<button data-cue="${i}">${i + 1}. ${clock(q.start)} · ${esc(q.flags.join(", ") || (q.calibrated ? "Estimated risk" : "Low confidence"))} · <span id="preview${q.index}">${esc(doc.segments[q.index].text.slice(0, 90))}</span></button>`).join("")}</div></details>
    <button id="nextCue">${icon("headphones")}Start review</button>`
        : ""
    }
    ${terms.length ? `<details id="matches"><summary>Glossary · ${terms.length} ${terms.length === 1 ? "match" : "matches"}</summary><div class="evidence">${terms.map((m) => `<button data-time="${m.start}">${clock(m.start)} · ${esc(m.term)}${m.alias ? " · heard “" + esc(m.observed) + "”" : ""}</button>`).join("")}</div></details>` : ""}
    </div>` + explain
  );
}
function wordInfo(w) {
  return [
    w.flags.join(", "),
    w.confidence == null
      ? "No word confidence"
      : w.error_probability == null
        ? Math.round(100 * w.confidence) + "% model confidence"
        : Math.round(100 * w.error_probability) + "% estimated error",
  ]
    .filter(Boolean)
    .join(" · ");
}
function transcript(doc, path, banner) {
  const { segments, words, audit, settings } = doc;
  const runtime = [
    ...new Set(
      audit.flatMap((a) =>
        a.candidates.map(
          (h) => h.source.split("/")[0] + (h.runtime ? " · " + h.runtime : ""),
        ),
      ),
    ),
  ].join(" + ");
  const charges =
    audit.reduce((sum, a) => sum + (a.cloud.estimated_cost || 0), 0) / 1000000;
  const disputes = audit.flatMap((a) =>
    a.decisions.map((d) => ({
      ...d,
      time: a.offset + d.start,
      sources: a.candidates.map((c) => c.source),
    })),
  );
  const languages = [...new Set(audit.map((a) => a.language).filter(Boolean))];
  const reports = audit.filter((a) => a.cloud.status);
  $("review").innerHTML =
    banner +
    `<p>${clock(doc.duration)} · ${doc.imported ? "Imported" : esc(modes[settings.mode][1])} · ${doc.imported ? "Timed words" : esc(runtime || settings.model)} · ${esc(languages.join(", ") || "Auto")} · ${settings.clean ? "Cleaned" : "Verbatim"}</p>
 ${settings.mode === "hybrid" ? `<p>Reserved $${doc.reserved_usd.toFixed(4)} · Estimated successful requests $${charges.toFixed(4)} · ${esc([...new Set(reports.map((a) => a.cloud.status))].join(" · ") || "No requests")}</p>` : ""}
 <div class="pEntry"><button id="proofStart" class="primary">${icon("headphones")}${doc.proofreading?.spent ? "Resume proofreading" : "Proofread"}</button><span>Review priority passages in the time you choose.</span></div>
 ${listeningPlan(doc)}
 <div class="toolbar"><input type="search" id="search" placeholder="Search transcript" aria-label="Search transcript">
 <label class="check"><input type="checkbox" id="flagged">Flagged (${words.filter((w) => w.flags.length).length})</label>
 <button id="compare">${icon("layers-3")}Disputes (${disputes.length})</button>
 <select id="format" aria-label="Export format">${data.formats.map((f) => `<option value="${f}">${f.toUpperCase()}</option>`).join("")}</select>
 <a class="link" id="export">${icon("download")}Export</a></div>
 <div class="evidence" id="evidence" hidden><b>Original evidence · selected reading in bold</b>
 ${disputes.map((d) => `<button data-time="${d.time}">${clock(d.time)} &nbsp;<span>${d.options.map((t, i) => `${esc(d.sources[i])} ${d.selected === i ? "<b>" : ""}${esc(t || "∅")}${d.selected === i ? "</b>" : ""}`).join(" &nbsp; / &nbsp; ")} ${d.cloud ? " · Astra " + esc(d.cloud.choice) + " " + Math.round(d.cloud.confidence * 100) + "%" : ""}</span></button>`).join("") || "No competing readings."}</div>
 <div class="player"><div id="activeQueue" hidden><span id="queueNow" role="status"></span><button id="stepCue">Next passage</button></div><audio id="player" controls preload="metadata" src="/api/${path}/audio"></audio></div>
 <div id="cues"></div>`;
  $("proofStart").onclick = () => openProof(path);
  const link = () =>
    ($("export").href = "/api/" + path + "/export/" + $("format").value);
  link();
  $("format").onchange = link;
  $("export").onclick = (e) => {
    if (dirty) {
      e.preventDefault();
      toast("Save your edit before exporting.");
    }
  };
  $("compare").onclick = () => ($("evidence").hidden = !$("evidence").hidden);
  function draw(i) {
    const seg = segments[i];
    const original = !seg.edited && seg.original === seg.text;
    const html = original
      ? words
          .slice(seg.first, seg.last + 1)
          .map(
            (w, k) =>
              `<span id="w${seg.first + k}" data-time="${w.start}" role="button" tabindex="${k ? -1 : 0}" aria-label="${esc(w.text.trim())} · ${esc(wordInfo(w))}" title="${esc(wordInfo(w))}" class="${w.flags.length ? "flag" : ""}">${esc(k ? w.text : w.text.trimStart())}</span>`,
          )
          .join("")
      : esc(seg.text);
    return `<div class="cue" id="s${i}"><button class="at" data-time="${seg.start}">${clock(seg.start).replace(/^00:/, "")}</button><div class="copy" dir="auto"><b>${esc(seg.speaker)} ${seg.edited ? "Edited" : !original ? "Cleaned" : ""}</b>${html}</div><button aria-label="Edit cue" data-edit="${i}">${icon("pencil")}</button></div>`;
  }
  $("cues").innerHTML =
    segments.map((s, i) => draw(i)).join("") ||
    "<p>No speech detected. Check the recording and language.</p>";
  function filter() {
    segments.forEach(
      (s, i) =>
        ($("s" + i).hidden =
          !s.text.toLowerCase().includes($("search").value.toLowerCase()) ||
          ($("flagged").checked &&
            !words.slice(s.first, s.last + 1).some((w) => w.flags.length))),
    );
  }
  $("search").oninput = $("flagged").onchange = filter;
  const player = $("player");
  player.onerror = () =>
    toast("Playback unavailable. Check that the audio cache still exists.");
  let stopAt = null,
    position = -1;
  function stopReview() {
    stopAt = null;
    $("queueNow").textContent = "";
    $("activeQueue").hidden = true;
  }
  async function listen(index) {
    if (dirty) return toast("Save your current edit first.");
    const queue = doc.review;
    position = index % queue.length;
    const q = queue[position];
    const target = $("s" + q.index);
    $("search").value = "";
    $("flagged").checked = false;
    filter();
    $("queueNow").textContent =
      "Review " +
      (position + 1) +
      " of " +
      queue.length +
      " · " +
      clock(q.start) +
      " · " +
      (q.flags.join(", ") || "Listen for errors");
    $("nextCue").textContent =
      position + 1 === queue.length ? "Replay queue" : "Next passage";
    $("activeQueue").hidden = false;
    $("stepCue").textContent = $("nextCue").textContent;
    stopAt = q.start + q.seconds;
    target.scrollIntoView({ block: "center" });
    player.currentTime = q.start;
    await player.play();
  }
  if ($("nextCue")) $("nextCue").onclick = () => listen(position + 1);
  $("stepCue").onclick = () => listen(position + 1);
  $("review").onkeydown = (e) => {
    if (e.target.id === "edit") {
      if (e.target.readOnly) return;
      const save = $("review").querySelector("[data-save]");
      if (e.key === "Escape") {
        const i = +save.dataset.save;
        $("s" + i).outerHTML = draw(i);
        dirty = false;
        $("search").disabled = $("flagged").disabled = false;
        $("s" + i)
          .querySelector("[data-edit]")
          .focus();
      } else if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        save.click();
      }
      return;
    }
    if (!e.target.matches(".copy [data-time]")) return;
    if (["Enter", " "].includes(e.key)) {
      e.preventDefault();
      e.target.click();
    }
    if (["ArrowRight", "ArrowLeft"].includes(e.key)) {
      e.preventDefault();
      const next =
        e.key === "ArrowRight"
          ? e.target.nextElementSibling
          : e.target.previousElementSibling;
      if (next?.matches("[data-time]")) {
        e.target.tabIndex = -1;
        next.tabIndex = 0;
        next.focus();
      }
    }
  };
  $("review").onclick = async (e) => {
    const jump = e.target.closest("[data-cue]");
    if (jump) return listen(+jump.dataset.cue);
    const target = e.target.closest("[data-time],[data-edit],[data-save]");
    if (!target) return;
    const { time, edit, save } = target.dataset;
    if (time != null) {
      stopReview();
      if (!dirty && e.target.closest(".evidence")) {
        $("search").value = "";
        $("flagged").checked = false;
        filter();
      }
      player.currentTime = Math.max(0, +time - 0.08);
      await player.play();
      return;
    }
    if (edit != null) {
      if (dirty) {
        toast("Save your current edit first.");
        return;
      }
      dirty = true;
      const cue = $("s" + edit);
      cue.querySelector(".copy").innerHTML =
        '<textarea dir="auto" id="edit" aria-label="Cue text" maxlength="10000"></textarea>';
      $("edit").value = segments[edit].text;
      $("edit").focus();
      target.outerHTML = `<button aria-label="Save cue" data-save="${edit}">${icon("check")}</button>`;
      $("search").disabled = $("flagged").disabled = true;
    } else if (save != null) {
      const text = $("edit").value;
      if (target.disabled) return;
      target.disabled = true;
      $("edit").readOnly = true;
      try {
        const reply = await api(path + "?revision=" + (doc.revision ?? 0), {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify([{ index: +save, text }]),
        });
        doc.revision = reply.revision;
      } finally {
        target.disabled = false;
        if (target.isConnected && $("edit")) $("edit").readOnly = false;
      }
      if (selected !== loaded || !target.isConnected) return;
      Object.assign(segments[save], { text, edited: true });
      if ($("preview" + save))
        $("preview" + save).textContent = text.slice(0, 90);
      $("s" + save).outerHTML = draw(+save);
      $("search").disabled = $("flagged").disabled = false;
      dirty = false;
      filter();
      $("s" + save)
        .querySelector("[data-edit]")
        .focus();
      toast("Edit saved");
    }
  };
  let last = -1,
    word = -1;
  player.ontimeupdate = () => {
    const t = player.currentTime;
    if (stopAt != null && t >= stopAt) {
      player.pause();
      stopAt = null;
    }
    let a = 0,
      b = segments.length;
    while (a < b) {
      const mid = (a + b) >> 1;
      if (segments[mid].start <= t) a = mid + 1;
      else b = mid;
    }
    const i = a > 0 && segments[a - 1].end >= t ? a - 1 : -1;
    if (last !== i) {
      $("s" + last)?.classList.remove("playing");
      const el = $("s" + i);
      el?.classList.add("playing");
      if (
        el &&
        !dirty &&
        !el.hidden &&
        (el.getBoundingClientRect().bottom > innerHeight ||
          el.getBoundingClientRect().top < 85)
      )
        el.scrollIntoView({ block: "center" });
      last = i;
    }
    $("w" + word)?.classList.remove("current");
    if (i >= 0)
      for (let k = segments[i].first; k <= segments[i].last; k++)
        if (words[k].start <= t && words[k].end >= t) {
          word = k;
          $("w" + k)?.classList.add("current");
          break;
        }
  };
}
poll();
