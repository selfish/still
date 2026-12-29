if (new URLSearchParams(location.search).has("studio")) {
  location.replace("playground.html?studio");
}
const el = (id) => document.getElementById(id);
function draw(canvas, pixels) {
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#141818";
  ctx.fillRect(0, 0, 640, 160);
  for (let i = 0; i < 256; i++) {
    const lit = pixels[i];
    ctx.fillStyle = lit ? "#" + lit.toString(16).padStart(6, "0") : "#272b2a";
    ctx.shadowColor = ctx.fillStyle;
    ctx.shadowBlur = lit ? 10 : 0;
    ctx.beginPath();
    ctx.roundRect((i % 32) * 20 + 2, Math.floor(i / 32) * 20 + 2, 16, 16, 4);
    ctx.fill();
  }
}
const glyphs = {
  D: "65556",
  O: "25552",
  R: "65655",
  W: "55575",
  A: "25755",
  S: "34216",
  H: "55755",
  E: "74647",
  I: "72227",
  N: "57555",
};
function show(event) {
  const { text, color } = event;
  const pixels = Array(256).fill(0);
  const badge = {
    DOOR: [8, 28, 62, 62, 62, 127, 8],
    RAIN: [0, 28, 62, 127, 0, 42, 84],
  }[text];
  if (badge)
    badge.forEach((row, y) => {
      for (let x = 0; x < 7; x++)
        if (row & (64 >> x)) pixels[y * 32 + 3 + x] = 0xfff4be;
    });
  [...text].forEach((letter, i) => {
    [...glyphs[letter]].forEach((bits, y) => {
      for (let x = 0; x < 3; x++)
        if (bits & (4 >> x))
          pixels[(y + 1) * 32 + (badge ? 13 : 4) + i * 4 + x] = parseInt(
            color.slice(1),
            16,
          );
    });
  });
  draw(el("matrix"), pixels);
  el("matrix").setAttribute("aria-label", text);
}
let answered = false,
  mode = 2;
function update() {
  const t = answered ? 10 : 9;
  const rows = [
    ["WASHED", 0, 26, 2],
    ["DOOR", 5, 10, 5, answered ? 10 : null],
    ["RAIN", 8, 4, 1],
  ];
  const tracks = compare(scenario(rows)).tracks;
  const now = tracks.map((track) =>
    track.find((e) => e.start <= t && t < e.end),
  );
  const captions = [
    "The doorbell waits 21 seconds. Its deadline passes before it gets a turn.",
    "Rain replaces the doorbell after just three seconds.",
    answered
      ? "The door is answered. Laundry returns for its last 16 seconds."
      : "The doorbell stays up. Rain expires before it can interrupt.",
  ];
  const titles = {
    WASHED: "Laundry done",
    DOOR: "At the door",
    RAIN: "Rain outside",
  };
  ["q", "r", "s"].forEach((key, i) => {
    el(key).textContent = titles[now[i].text];
    el(key + "t").textContent = captions[i];
  });
  document
    .querySelectorAll("[data-mode]")
    .forEach((button, i) =>
      button.setAttribute("aria-pressed", String(mode === i)),
    );
  document.querySelector(".desk small").textContent =
    `Kitchen  /  ${String(t).padStart(2, "0")} s in`;
  el("reason").textContent = [
    "First in line: laundry. The doorbell is still waiting.",
    "Rain took the screen. The doorbell is gone.",
    answered
      ? "Back to laundry, with 16 seconds left. The timer never restarted."
      : "The doorbell outranks both other alerts. What if you answer it?",
  ][mode];
  el("answer").textContent =
    mode !== 2 ? "Try Still" : answered ? "Undo answer" : "Answer door";
  el("edit").href =
    "rehearsal/#v1=" + encodeURIComponent(JSON.stringify([rows, t, null]));
  el("inspect").href = el("edit").href;
  show(now[mode]);
}
document.querySelectorAll("[data-mode]").forEach(
  (button) =>
    (button.onclick = () => {
      mode = +button.dataset.mode;
      update();
    }),
);
el("reset").onclick = () => {
  answered = false;
  mode = 2;
  update();
};
el("answer").onclick = () => {
  if (mode !== 2) mode = 2;
  else answered = !answered;
  update();
};
update();
async function samples() {
  const data = await (await fetch("story/desk.json")).json();
  const labels = ["BUILD", "CALL", "BUILD", "TESTS", "BUILD"];
  data.forEach((pixels, i) => {
    const row = document.createElement("div"),
      canvas = document.createElement("canvas");
    canvas.width = 640;
    canvas.height = 160;
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", labels[i]);
    draw(canvas, pixels);
    row.append(
      ["00", "08", "14", "15", "23"][i] + " s",
      canvas,
      ["Start", "Urgent", "Resume", "Newer task", "Last second"][i],
    );
    el("samples").append(row);
  });
}
samples().catch(
  () =>
    (el("samples").textContent =
      "Readback unavailable. Open the raw pixels above."),
);
