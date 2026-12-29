const $ = (id) => document.getElementById(id);
const presets = [
  [
    ["WASHED", 0, 26, 2],
    ["DOOR", 5, 10, 5],
    ["RAIN", 8, 4, 1],
  ],
  [
    ["BUS", 0, 18, 3],
    ["KEYS", 3, 8, 4],
    ["TAXI", 7, 7, 5],
    ["MAIL", 11, 12, 1],
  ],
  [
    ["BUILD", 0, 24, 2],
    ["MEET", 4, 15, 4],
    ["CALL", 8, 4, 5],
    ["TESTS", 15, 8, 3],
  ],
];
const el = (tag, cls, text = "") => {
  const e = document.createElement(tag);
  e.className = cls;
  e.textContent = text;
  return e;
};
let time = 9,
  events,
  model,
  timer,
  start,
  example = 0;
const lanes = [
  ["Queue", "In order"],
  ["Replace", "Latest"],
  ["Still", "Priority"],
].map(([title, note]) => {
  const row = el("div", "lane"),
    tag = el("div", "tag", title),
    canvas = el("canvas", "display"),
    track = el("div", "track"),
    needle = el("i", "needle");
  tag.append(el("span", "", note));
  canvas.width = 256;
  canvas.height = 64;
  canvas.setAttribute("role", "img");
  row.append(tag, canvas, track);
  $("lanes").append(row);
  return { canvas, track, needle, title };
});
const glyphs = {
  A: "25755",
  B: "65656",
  C: "34443",
  D: "65556",
  E: "74647",
  F: "74644",
  G: "34553",
  H: "55755",
  I: "72227",
  J: "11152",
  K: "55655",
  L: "44447",
  M: "57755",
  N: "57555",
  O: "25552",
  P: "65644",
  Q: "25573",
  R: "65655",
  S: "34216",
  T: "72222",
  U: "55557",
  V: "55552",
  W: "55775",
  X: "55255",
  Y: "55222",
  Z: "71247",
  0: "75557",
  1: "26227",
  2: "71747",
  3: "71717",
  4: "55711",
  5: "74717",
  6: "74757",
  7: "71111",
  8: "75757",
  9: "75717",
  ":": "02020",
  " ": "00000",
};

function display(lane, event) {
  const text = event?.text || "CLOCK";
  const ctx = lane.canvas.getContext("2d");
  lane.canvas.setAttribute("aria-label", lane.title + ": " + text);
  ctx.fillStyle = "#10120f";
  ctx.fillRect(0, 0, 256, 64);
  const offset = Math.floor((33 - 4 * text.length) / 2);
  for (let y = 0; y < 8; y++)
    for (let x = 0; x < 32; x++) {
      const i = x - offset,
        ch = text[Math.floor(i / 4)];
      const on = ch && i % 4 < 3 && glyphs[ch][y - 1] & (4 >> i % 4);
      ctx.fillStyle = on ? event?.color || "#adafa0" : "#22251f";
      ctx.fillRect(x * 8, y * 8, 6, 6);
    }
}
function position(t) {
  return (100 * t) / model.end + "%";
}
function update(t) {
  time = Math.min(model.end, Math.max(0, t));
  $("seek").value = time;
  $("time").textContent = `${time}s / ${model.end}s`;
  const active = model.tracks.map((track, i) => {
    const e = track.find((s) => s.start <= time && time < s.end);
    lanes[i].needle.style.left = position(time);
    display(lanes[i], e);
    return e;
  });
  const [q, r, s] = active;
  const note = [];
  if (s) {
    const waiting = events.filter(
      (e) => e.at <= time && time < e.until && e.seq !== s.seq,
    );
    const resumed = s.start > s.at;
    note.push(
      `${s.text} ${resumed ? "returns" : "wins"} at priority ${s.rank}${waiting.some((e) => e.rank === s.rank) ? " on a newer arrival" : ""}. ${s.until - time}s left.`,
    );
    if (r && r.seq !== s.seq)
      note.push(`Replace would show ${r.text} instead.`);
    if (waiting.length)
      note.push(`Waiting: ${waiting.map((e) => e.text).join(", ")}.`);
  } else note.push("No fresh signals. Still gives the clock back.");
  if (q && time >= q.until)
    note.push(`Queue is showing ${q.text} after its deadline.`);
  else if (q && s && q.seq !== s.seq && r?.seq === s.seq)
    note.push(`Queue is still on ${q.text}.`);
  $("reason").textContent = note.join(" ");
}
function pause() {
  clearInterval(timer);
  timer = null;
  $("play").textContent = "Play";
}
function values() {
  return [...$("rows").children].map((row) => {
    const [txt, at, life, rank] = row.querySelectorAll("input,select");
    return [
      txt.value.toUpperCase().trim(),
      at.valueAsNumber,
      life.valueAsNumber,
      +rank.value,
    ];
  });
}
function rebuild(t = time) {
  pause();
  $("notice").textContent = "";
  $("bridgeNote").textContent = "";
  try {
    events = scenario(values());
  } catch (err) {
    events = null;
    $("notice").textContent = err.message + " Showing the last valid scene.";
  }
  for (const id of ["share", "flow", "play", "next", "seek", "add"])
    $(id).disabled = !events;
  if (!events) return;
  $("add").disabled = events.length >= 5;
  model = compare(events);
  $("seek").max = model.end;
  lanes.forEach((lane, i) => {
    lane.track.replaceChildren();
    const labels = [];
    for (const s of model.tracks[i]) {
      const bar = el(
        "span",
        "block",
        ((s.end - s.start) * lane.track.clientWidth) / model.end >=
          10 + s.text.length * 8
          ? s.text
          : String(s.seq + 1),
      );
      bar.title = `${s.text} · ${s.start}–${s.end}s`;
      labels.push(bar.title);
      Object.assign(bar.style, {
        left: position(s.start),
        width: position(s.end - s.start),
        background: s.color,
      });
      lane.track.append(bar);
    }
    lane.track.setAttribute("role", "img");
    lane.track.setAttribute("aria-label", labels.join(", "));
    lane.track.append(lane.needle);
  });
  update(t);
}
function load(rows, t) {
  const list = scenario(rows);
  $("rows").replaceChildren();
  for (const e of list) {
    const row = el("div", "line");
    row.style.setProperty("--light", e.color);
    function input(label, val, type, max) {
      const l = el("label", "", label),
        field = el(type === "select" ? "select" : "input", "");
      if (type === "select")
        for (let n = 1; n <= 5; n++) field.add(new Option(n, n));
      else {
        field.type = type;
        if (type === "number") {
          field.min = label === "Start (s)" ? 0 : 1;
          field.max = max;
        } else field.maxLength = 7;
      }
      field.value = val;
      l.append(field);
      row.append(l);
    }
    input("Signal " + (e.seq + 1), e.text, "text");
    input("Start (s)", e.at, "number", 60);
    input("Life (s)", e.life, "number", 60);
    input("Priority", e.rank, "select");
    const del = el("button", "", "×");
    del.setAttribute("aria-label", "Remove signal " + (e.seq + 1));
    del.disabled = list.length <= 2;
    del.onclick = () => {
      const v = values();
      v.splice(e.seq, 1);
      try {
        load(v, time);
        custom();
      } catch (err) {
        $("notice").textContent = err.message;
      }
    };
    row.append(del);
    $("rows").append(row);
  }
  rebuild(t);
}
function custom() {
  $("preset").value = "custom";
  if (location.hash)
    history.replaceState(null, "", location.pathname + location.search);
}
$("rows").oninput = () => {
  custom();
  rebuild();
};
$("add").onclick = () => {
  load([...values(), ["NEW", Math.min(60, time), 10, 3]], time);
  custom();
  $("rows").lastChild.querySelector("input").select();
};
$("preset").onchange = () => {
  example = $("preset").selectedIndex;
  $("reset").click();
};
$("reset").onclick = () => {
  custom();
  $("preset").selectedIndex = example;
  load(presets[example], 9);
};
$("seek").oninput = () => {
  pause();
  update(+$("seek").value);
};
$("play").onclick = () => {
  if (timer) return pause();
  if (time === model.end) update(0);
  start = performance.now() - time * 1000;
  $("play").textContent = "Pause";
  timer = setInterval(() => {
    const t = Math.floor((performance.now() - start) / 1000);
    if (t !== time) update(t);
    if (time === model.end) pause();
  }, 125);
};
$("next").onclick = () => {
  pause();
  const times = model.tracks
    .flatMap((track) => track.flatMap((s) => [s.start, s.end]))
    .filter((t) => t > time);
  update(times.length ? Math.min(...times) : 0);
};
$("share").onclick = async () => {
  const hash = "#v1=" + encodeURIComponent(JSON.stringify([values(), time]));
  history.replaceState(null, "", hash);
  try {
    await navigator.clipboard.writeText(location.href);
    $("notice").textContent = "Scene link copied.";
  } catch {
    $("notice").textContent = "Copy the link from your address bar.";
  }
};
$("flow").onclick = () => {
  try {
    const data = makeFlow(events, $("prefix").value);
    const a = el("a", "");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
    );
    a.download = "still-node-red.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 3000);
    $("bridgeNote").textContent =
      "Import this flow into Node-RED and open Debug. No broker required.";
  } catch (err) {
    $("bridgeNote").textContent = err.message;
  }
};
function openScene() {
  example = 0;
  $("preset").selectedIndex = 0;
  try {
    if (location.hash.startsWith("#v1=")) {
      if (location.hash.length > 1500) throw Error();
      const [rows, t] = JSON.parse(decodeURIComponent(location.hash.slice(4)));
      if (!Number.isInteger(t) || t < 0 || t > 360) throw Error();
      load(rows, t);
      $("preset").value = "custom";
    } else load(presets[0], 9);
  } catch {
    load(presets[0], 9);
    $("notice").textContent = "Invalid link. Showing the kitchen example.";
  }
}
window.addEventListener("hashchange", openScene);
window.addEventListener("resize", () => {
  if (!events) return;
  lanes.forEach((lane, i) =>
    model.tracks[i].forEach((s, j) => {
      const bar = lane.track.children[j];
      bar.textContent =
        bar.clientWidth >= 10 + s.text.length * 8 ? s.text : String(s.seq + 1);
    }),
  );
});
openScene();
