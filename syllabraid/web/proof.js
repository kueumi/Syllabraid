"use strict";
// Explicit keyboard and pointer actions. Replaying a clip never commits an edit.
const proofDialog = $("proof"),
  pAudio = $("pAudio");
let reviewPath = "",
  packet = null,
  at = 0,
  sending = false,
  frame = 0,
  playToken = 0;
const currentClip = () => packet?.plan.queue[at];
const shortTime = (t) => clock(t).replace(/^00:/, "");
const pFields = () =>
  Array.from($("pCurrent").querySelectorAll("textarea[data-index]"));
function changes() {
  return pFields()
    .filter((el) => el.value !== packet.segments[+el.dataset.index].text)
    .map((el) => ({ index: +el.dataset.index, text: el.value }));
}
function discard() {
  if (!dirty || confirm("Discard your unsaved changes to this passage?")) {
    dirty = false;
    return true;
  }
  return false;
}
function pMessage(text = "") {
  $("pWarn").hidden = !text;
  $("pWarn").textContent = text;
}
function stopClip() {
  ++playToken;
  cancelAnimationFrame(frame);
  pAudio.pause();
  if ($("pPlay")) $("pPlay").innerHTML = icon("play") + "Replay";
}
async function playClip(extra = 0) {
  stopClip();
  const clip = currentClip();
  if (!clip || sending) return;
  const token = playToken;
  const start = Math.max(0, clip.start - extra),
    end = clip.end + extra;
  pAudio.currentTime = start;
  try {
    await pAudio.play();
  } catch {
    if (token === playToken)
      pMessage(
        "Select Replay to start the audio. Check your browser’s playback permissions.",
      );
    return;
  }
  if (token !== playToken) return;
  $("pPlay").innerHTML = icon("pause") + "Pause";
  const tick = () => {
    if (token !== playToken) return;
    $("pElapsed").value = Math.max(
      0,
      (pAudio.currentTime - start) / (end - start),
    );
    if (pAudio.currentTime >= end || pAudio.ended) {
      stopClip();
      return;
    }
    frame = requestAnimationFrame(tick);
  };
  tick();
}
function goTo(i) {
  if (!packet?.plan.queue[i] || sending || !discard()) return;
  at = i;
  drawClip();
}
function drawClip() {
  stopClip();
  pMessage();
  const q = packet.plan.queue,
    clip = currentClip(),
    root = $("pCurrent");
  $("pRows")
    .querySelectorAll("button")
    .forEach((b, i) => b.setAttribute("aria-current", String(at === i)));
  $("pRows")
    .querySelector("[aria-current=true]")
    ?.scrollIntoView({ block: "nearest", inline: "nearest" });
  if (!clip) {
    root.innerHTML = `<div class="pComplete">${icon("circle-check")}<h2>No more passages fit</h2><p>Increase the playback budget to check more words, or return to the full transcript. Some errors may still remain.</p><button class="primary" id="pBack">Return to transcript</button></div>`;
    $("pBack").onclick = closeProof;
    $("pBack").focus({ preventScroll: true });
    return;
  }
  const { segments } = packet;
  const before = segments[clip.first - 1]?.text ?? "",
    after = segments[clip.last + 1]?.text ?? "";
  const word = esc(clip.target);
  const hint = clip.suggestions.map((s) => esc(s.text)).join(" · ");
  const original = clip.original
    .map((w, i) => (i === clip.highlight ? `<mark>${esc(w)}</mark>` : esc(w)))
    .join("");
  const labels = clip.reasons.filter(
    (r) => r !== "Elevated word risk" || clip.emitted == null,
  );
  if (clip.emitted != null)
    labels.unshift(Math.round(100 * clip.emitted) + "% est. word risk");
  root.innerHTML = `<div class="pBetween"><span class="pOver" role="status">Passage ${at + 1} of ${q.length} · ${shortTime(clip.start)}</span>
 <div class="pArrows"><button id="pPrev" aria-label="Previous passage" ${!at ? "disabled" : ""}>${icon("arrow-left")}</button><button id="pNext" aria-label="Next passage" ${at + 1 >= q.length ? "disabled" : ""}>${icon("arrow-right")}</button></div></div>
 <h3 class="pPhrase" dir="auto" tabindex="-1" id="pPhrase">${original}</h3>
 <div class="pTags">${labels.map((t) => `<span>${esc(t)}</span>`).join("")}</div>
 ${hint ? `<div class="pHint">${icon("book-open")} <span>Check glossary spelling · <b>${hint}</b></span></div>` : ""}
 <div class="pListen"><button id="pPlay">${icon("play")}Replay</button><progress id="pElapsed" max="1" value="0" aria-label="Audio playback"></progress><span>${clip.seconds.toFixed(1)}s</span><button id="pExtra" title="Replay with two extra seconds on each side">More context</button></div>
 <div class="pEdit"><p class="pContext">${esc(before)}</p>
 <div id="pEdits"></div>
 <p class="pContext">${esc(after)}</p></div>
 <label class="check"><input type="checkbox" disabled id="pCorrected"/>I corrected “${word}”. Prioritize other occurrences.</label>
 <div class="pActions"><button id="pSkip" title="Skip this passage and count its playback allowance">Skip</button><button class="primary" id="pSave"><span>Confirm & next</span>${icon("arrow-right")}</button></div>
 <div class="pKeys"><span><kbd>R</kbd> Replay</span><span><kbd>E</kbd> Edit</span><span><kbd>←</kbd> <kbd>→</kbd> Navigate</span><span><kbd>Ctrl ↵</kbd> Save</span></div>`;
  for (let i = clip.first; i <= clip.last; i++) {
    const el = document.createElement("textarea");
    el.dir = "auto";
    el.value = segments[i].text;
    el.dataset.index = i;
    el.maxLength = 10000;
    el.setAttribute(
      "aria-label",
      "Edit transcript at " + clock(segments[i].start),
    );
    if (i === clip.cue) el.id = "pEdit";
    $("pEdits").append(el);
    el.style.height = Math.min(185, Math.max(76, el.scrollHeight + 3)) + "px";
    el.oninput = () => {
      dirty = changes().length > 0;
      const focusChanged = changes().some((c) => c.index === clip.cue);
      $("pCorrected").disabled = !focusChanged;
      if (!focusChanged) $("pCorrected").checked = false;
      $("pSave").querySelector("span").textContent = dirty
        ? "Save & next"
        : "Confirm & next";
    };
  }
  $("pPlay").onclick = () => (pAudio.paused ? playClip() : stopClip());
  $("pExtra").onclick = () => playClip(2);
  $("pPrev").onclick = () => goTo(at - 1);
  $("pNext").onclick = () => goTo(at + 1);
  $("pSkip").onclick = () => submitProof("skip");
  $("pSave").onclick = () => submitProof("save");
  $("pPhrase").focus({ preventScroll: true });
  $("pDetail").scrollTop = 0;
  if ($("pEdit"))
    $("pEdits").scrollTop = Math.max(
      0,
      $("pEdit").offsetTop - $("pEdits").offsetTop - 26,
    );
  if ($("pAuto").checked) playClip();
}
function drawProof() {
  const { plan, quality, progress } = packet;
  $("pBudget").value = Number(progress.seconds.toFixed(1));
  $("pImportant").checked = progress.importance;
  $("pSwitch").value = plan.switch_seconds;
  $("pMethod").value = packet.method;
  methodHint();
  $("pProgress").max = Math.max(0.1, progress.seconds);
  $("pProgress").value = progress.spent;
  $("pCount").textContent = plan.queue.length + " left";
  $("pStatus").textContent =
    `${progress.spent}s of ${+progress.seconds.toFixed(1)}s used · ${progress.completed} done · ${progress.skipped} skipped`;
  $("pCaveat").textContent =
    (quality.profile
      ? "Estimates from English audiobooks may be wrong."
      : "Heuristic ranking without fitted probabilities.") +
    (quality.approximate_times ? " Approximate timestamps." : "") +
    " " +
    {
      greedy: "Greedy approximation",
      exact: "Exact schedule",
      all: "All eligible words fit",
    }[plan.method] +
    " · " +
    plan.listening_seconds +
    "s audio queued." +
    (plan.switch_seconds ? " Starts count against budget." : "");
  $("pRows").innerHTML = plan.queue
    .map(
      (c, i) =>
        `<button data-jump="${i}"><span class="pNo">${String(i + 1).padStart(2, "0")}</span><span><b>${esc(c.text)}</b><small>${shortTime(c.start)} · ${c.seconds.toFixed(1)}s</small></span></button>`,
    )
    .join("");
  at = 0;
  drawClip();
}
async function submitProof(action) {
  if (sending || (action !== "open" && !packet)) return;
  if (
    action === "reset" &&
    !confirm(
      "Clear the listening history and priorities? Saved transcript edits will stay.",
    )
  )
    return;
  if (action !== "save" && action !== "open" && !discard()) return;
  const payload = { action, revision: packet?.revision, position: at };
  if (action === "configure")
    Object.assign(payload, {
      seconds: +$("pBudget").value,
      method: $("pMethod").value,
      importance: $("pImportant").checked,
      switch_seconds: +$("pSwitch").value,
    });
  if (action === "save")
    Object.assign(payload, {
      changes: changes(),
      corrected: $("pCorrected").checked,
    });
  sending = true;
  stopClip();
  pMessage();
  proofDialog.setAttribute("aria-busy", "true");
  $("pDetail").inert = true;
  $("pOptions").inert = true;
  $("pApply").setAttribute("aria-busy", "true");
  try {
    packet = await api(reviewPath + "/proof", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    dirty = false;
    sending = false;
    $("pDetail").inert = false;
    drawProof();
  } catch (e) {
    pMessage(e.message);
    dirty = pFields().length > 0 && changes().length > 0;
  } finally {
    sending = false;
    $("pDetail").inert = false;
    $("pOptions").inert = false;
    $("pApply").removeAttribute("aria-busy");
    proofDialog.removeAttribute("aria-busy");
  }
}
function openProof(path) {
  if (dirty) return toast("Save your current edit first.");
  $("player")?.pause();
  reviewPath = path;
  packet = null;
  at = 0;
  $("pName").textContent =
    $("review").querySelector("h1")?.textContent || "Local transcript";
  $("pCurrent").innerHTML = "<p>Checking the transcript…</p>";
  for (const key of ["pRows", "pCount", "pStatus", "pCaveat"])
    $(key).replaceChildren();
  pAudio.src = "/api/" + path + "/audio";
  proofDialog.showModal();
  submitProof("open");
}
function closeProof() {
  if (sending || !discard()) return;
  stopClip();
  proofDialog.close();
  pAudio.removeAttribute("src");
  pAudio.load();
  choose(selected);
}
$("pRows").onclick = (e) => {
  const el = e.target.closest("[data-jump]");
  if (el) goTo(+el.dataset.jump);
};
$("pClose").onclick = closeProof;
$("pReset").onclick = () => submitProof("reset");
function methodHint() {
  $("pMethodInfo").hidden = $("pMethod").value !== "exact";
}
$("pMethod").onchange = methodHint;
$("pOptions").onsubmit = (e) => {
  e.preventDefault();
  submitProof("configure");
};
$("pAuto").onchange = () => {
  if (!$("pAuto").checked) stopClip();
};
proofDialog.oncancel = (e) => {
  e.preventDefault();
  closeProof();
};
proofDialog.onkeydown = (e) => {
  if (sending || !currentClip() || e.isComposing) return;
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    submitProof("save");
    return;
  }
  if (e.target.matches("textarea,input") || e.ctrlKey || e.altKey || e.metaKey)
    return;
  switch (e.key.toLowerCase()) {
    case "r":
      playClip();
      break;
    case "e":
      $("pEdit").focus();
      break;
    case "arrowright":
      goTo(at + 1);
      break;
    case "arrowleft":
      goTo(at - 1);
      break;
    case " ":
      if (e.target.closest("button")) return;
      $("pPlay").click();
      break;
    default:
      return;
  }
  e.preventDefault();
};
async function openPrepared(id, autostart = true) {
  await refresh();
  choose(id);
  await showJob();
  if (autostart && selected === id) openProof("jobs/" + id);
}
$("proofDemo").onclick = async () => {
  $("proofDemo").disabled = true;
  try {
    const job = await api("demo", { method: "POST" });
    await openPrepared(job.id);
  } finally {
    $("proofDemo").disabled = false;
  }
};
function pairing() {
  const plain = $("pairText").files[0]?.name.toLowerCase().endsWith(".txt");
  $("pairAudioLabel").hidden = $("pairAudio").disabled = !!plain;
  const paired = !plain && !!$("pairAudio").files.length;
  $("pairStart").hidden = !paired;
  $("pairExactLabel").hidden = $("pairExact").disabled = !!plain || paired;
  $("pairFit").hidden = !!plain;
  $("pairLimit").hidden = $("pairLimit").querySelector("input").disabled =
    !!plain || paired;
  $("pairForm").querySelector("button[type=submit]").textContent = paired
    ? "Open transcript"
    : "Build checklist";
}
$("pairAudio").onchange = $("pairText").onchange = pairing;
$("proofImport").onclick = () => {
  $("pairError").textContent = "";
  pairing();
  $("pair").showModal();
};
$("pairClose").onclick = () => $("pair").close();
$("listClose").onclick = () => $("checklist").close();
$("checklist").onclose = () => {
  $("listItems").replaceChildren();
  $("listDownload").onclick = null;
};
function showChecklist(result) {
  const untimed = result.mode === "untimed";
  const items = untimed ? result.prompts : result.plan.queue;
  $("listNote").textContent = untimed
    ? "Untimed. Check these lines against your source." +
      (result.truncated ? " Showing the first 100 prompts." : "")
    : result.plan.listening_seconds +
      " seconds of listening · " +
      result.plan.method +
      (result.quality.approximate_times ? " · Approximate word times" : "") +
      (result.quality.estimated_words
        ? " · English estimates can be wrong."
        : " · Heuristic ranking.");
  if (!items.length)
    $("listNote").textContent += untimed
      ? " No matching patterns found."
      : " No clip fits. Increase the budget.";
  for (const item of items) {
    const el = document.createElement("li");
    const prompt = document.createElement("strong");
    prompt.textContent = untimed
      ? `Line ${item.line}, column ${item.column} · ${item.reason}`
      : `${shortTime(item.start)} · ${item.seconds}s · ${item.reasons.join(", ")}`;
    el.append(
      prompt,
      document.createTextNode(
        item.text + (item.suggestion ? " · Check " + item.suggestion : ""),
      ),
    );
    $("listItems").append(el);
  }
  $("listDownload").onclick = () => {
    const link = document.createElement("a");
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(result, null, 2)], { type: "application/json" }),
    );
    link.href = url;
    link.download = "review.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  };
  $("checklist").showModal();
}
$("pairForm").onsubmit = async (e) => {
  e.preventDefault();
  const submit = $("pairForm").querySelector("button[type=submit]");
  submit.disabled = true;
  $("pairError").textContent = "Reading your transcript…";
  try {
    const form = new FormData($("pairForm"));
    if (!$("pairAudio").files.length) form.delete("file");
    form.set("estimate", String($("pairEnglish").checked));
    const autostart = $("pairReview").checked;
    const result = await api("import", { method: "POST", body: form });
    $("pair").close();
    $("pairForm").reset();
    if (result.id) await openPrepared(result.id, autostart);
    else showChecklist(result);
  } catch (e) {
    if ($("pair").open) $("pairError").textContent = e.message;
    else toast(e.message);
  } finally {
    submit.disabled = false;
  }
};

// Prevent a background tab from playing beyond the selected passage.
document.addEventListener("visibilitychange", () => {
  if (document.hidden && proofDialog.open) stopClip();
});
window.addEventListener("resize", () => {
  if (!proofDialog.open) return;
  for (const el of pFields()) {
    el.style.height = "auto";
    el.style.height = Math.min(185, Math.max(76, el.scrollHeight + 3)) + "px";
  }
});
