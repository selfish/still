// Time is seconds in a rehearsal, milliseconds in the exported flow.
function pick(events, time, quiet = false) {
  return events
    .filter(
      (e) => (!quiet || e.rank === 5) && (e.clear == null || time < e.clear),
    )
    .filter((e) => e.at <= time && time < e.until)
    .sort((a, b) => b.rank - a.rank || b.at - a.at || b.seq - a.seq)[0];
}

function scenario(rows) {
  const colors = ["#86daff", "#ffa66e", "#f6dd7b", "#b6a2ff", "#92e2ae"];
  if (!Array.isArray(rows) || rows.length < 2 || rows.length > 5)
    throw Error("Use two to five signals.");
  return rows.map((row, i) => {
    if (!Array.isArray(row) || ![4, 5, 6].includes(row.length))
      throw Error("Invalid signal.");
    const [text, at, life, rank, clear = null, stamp] = row;
    if (row.length === 6 && (!Array.isArray(stamp) || stamp.length !== 2 ||
        typeof stamp[0] !== 'string' || !/^[01]{49}$/.test(stamp[0]) || !stamp[0].includes('1') ||
        !['#ffab66','#88e3a5','#68d8fa','#caa3ff','#ff8693'].includes(stamp[1])))
      throw Error('Invalid Studio stamp.');
    if (stamp && typeof text === 'string' && text.length > 6)
      throw Error(`Signal ${i + 1}: use up to 6 characters beside a stamp.`);
    if (
      typeof text !== "string" ||
      !/^[A-Z0-9 :]{1,7}$/.test(text) ||
      !text.trim()
    )
      throw Error(
        `Signal ${i + 1}: use 1–7 letters, digits, spaces or a colon.`,
      );
    if (
      ![at, life, rank].every(Number.isInteger) ||
      at < 0 ||
      at > 60 ||
      life < 1 ||
      life > 60 ||
      rank < 1 ||
      rank > 5
    )
      throw Error(
        `Signal ${i + 1}: start at 0–60 seconds, show for 1–60 seconds, priority 1–5.`,
      );
    if (
      clear !== null &&
      (!Number.isInteger(clear) || clear <= at || clear >= at + life)
    )
      throw Error(
        `Signal ${i + 1}: clear after ${at}s and before expiry at ${at + life}s, or leave blank.`,
      );
    return {
      text,
      at,
      life,
      until: at + life,
      rank,
      clear,
      seq: i,
      color: stamp?.[1] ?? colors[i],
      icon: stamp?.[0],
    };
  });
}

function quietWindow(pair) {
  if (
    !Array.isArray(pair) ||
    pair.length !== 2 ||
    !pair.every(Number.isInteger) ||
    pair[0] < 0 ||
    pair[1] <= pair[0] ||
    pair[1] > 120
  )
    throw Error("Quiet needs a start and a later end (0–120 seconds).");
  return pair;
}
function compare(events, quiet = null) {
  const order = events.slice().sort((a, b) => a.at - b.at || a.seq - b.seq);
  let end = 0;
  const queued = order.map((e) => {
    const start = Math.max(end, e.at);
    end = start + e.life;
    return { ...e, start, end };
  });
  if (quiet) end = Math.max(end, quietWindow(quiet)[1]);
  const tracks = [[], [], []];
  for (let t = 0; t < end; t++) {
    const last = order.filter((e) => e.at <= t).at(-1);
    const states = [
      queued.find((e) => e.start <= t && t < e.end),
      last && t < last.until ? last : undefined,
      pick(events, t, quiet && quiet[0] <= t && t < quiet[1]),
    ];
    states.forEach((e, i) => {
      if (!e) return;
      const prev = tracks[i].at(-1);
      if (prev && prev.seq === e.seq && prev.end === t) prev.end++;
      else tracks[i].push({ ...e, start: t, end: t + 1 });
    });
  }
  return { tracks, end, quiet };
}

// Runs inside a Node-RED Function node. No credentials, broker, or external modules.
function arbitrate(msg, node, context, rules, prefix, choose) {
  if (msg.retain || typeof msg.payload !== "boolean") return;
  const rule = rules.find((r) => msg.topic === "signal/" + (r.seq + 1));
  if (!rule && msg.topic !== "quiet") return;
  const now = Date.now();
  const events = (context.get("events") || []).filter(
    (e) => (!rule || e.seq !== rule.seq) && now < e.until,
  );
  if (!rule) context.set("quiet", msg.payload);
  else if (msg.payload)
    events.push({ ...rule, at: now, until: now + 1000 * rule.life });
  context.set("events", events);
  function refresh() {
    const t = Date.now();
    const next = choose(context.get("events") || [], t, context.get("quiet"));
    const old = context.get("shown");
    if (!next && !old) return;
    if (old && next && old.seq === next.seq && old.until === next.until) return;
    context.set("shown", next || null);
    const topic = prefix + "/cmd/notify";
    if (!next) {
      if (old.until > t)
        node.send({
          topic: topic + "/dismiss/still",
          payload: "",
          retain: false,
        });
      return;
    }
    node.send({
      topic,
      retain: false,
      payload: JSON.stringify({
        name: "still",
        text: next.text,
        textColor: next.color,
        stack: false,
        durationMs: next.until - t,
      }),
    });
    // An earlier timer can fire after a replacement. Always read current state.
    setTimeout(refresh, Math.max(1, next.until - Date.now()));
  }
  refresh();
}

function makeFlow(events, prefix) {
  if (!/^[a-zA-Z0-9_-]{1,48}$/.test(prefix))
    throw Error(
      "Use one MQTT prefix: letters, digits, _ or -, up to 48 characters.",
    );
  const z = "still_preview";
  const inputs = events.map((e, i) => ({
    id: "still_in_" + i,
    z,
    type: "inject",
    name: `${i + 1} · ${e.text}`,
    props: [{ p: "payload" }, { p: "topic", vt: "str" }],
    topic: "signal/" + (i + 1),
    payload: "true",
    payloadType: "bool",
    once: false,
    repeat: "",
    crontab: "",
    x: 130,
    y: 80 + i * 60,
    wires: [["still_pick"]],
  }));
  const clears = inputs.map((input, i) => ({
    ...input,
    id: "still_clear_" + i,
    name: `Clear ${i + 1} · ${events[i].text}`,
    payload: "false",
    y: input.y + 30,
  }));
  const switches = [true, false].map((on, i) => ({
    ...inputs[0],
    id: "still_quiet_" + i,
    name: on ? "Quiet on" : "Quiet off",
    topic: "quiet",
    payload: String(on),
    y: 100 + events.length * 60 + i * 40,
  }));
  const rules = events.map(({ text, life, rank, color, seq }) => ({
    text,
    life,
    rank,
    color,
    seq,
  }));
  const func = `${pick}\n${arbitrate}\narbitrate(msg,node,context,${JSON.stringify(rules)},${JSON.stringify(prefix)},pick);`;
  return [
    {
      id: z,
      type: "tab",
      label: "Still · rehearsal",
      disabled: false,
      info: "Manual inject buttons → debug only. To integrate, feed signal/1 etc. with boolean true (start) or false (clear). Use fresh events only.",
    },
    ...inputs,
    ...clears,
    ...switches,
    {
      id: "still_pick",
      z,
      type: "function",
      name: "Still · current signal",
      func,
      outputs: 1,
      initialize:
        "context.set('events',[]); context.set('shown',null); context.set('quiet',false);",
      finalize: "",
      libs: [],
      x: 420,
      y: 140,
      wires: [["still_out"]],
    },
    {
      id: "still_out",
      z,
      type: "debug",
      name: "AWTRIX NG · inspect only",
      active: true,
      tosidebar: true,
      console: false,
      complete: "true",
      targetType: "full",
      x: 730,
      y: 140,
      wires: [],
    },
  ];
}
if (typeof module !== "undefined")
  module.exports = { scenario, compare, pick, makeFlow };
