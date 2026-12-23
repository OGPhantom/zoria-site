/* Zoria's landing. No library, no network, never the visitor's microphone: every voice here is a written sample
   (tools/text), and every bar comes from its words (tools/build.py, `voice`). */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const still = matchMedia("(prefers-reduced-motion: reduce)"), small = matchMedia("(max-width: 680px)");
  const RISE = "cubic-bezier(.2,.9,.25,1)", SET = "cubic-bezier(.5,0,.75,.4)", WRITE = "cubic-bezier(0,0,.2,1)", FADE = "cubic-bezier(.4,0,.2,1)";
  const PITCH = 12, BAR = 62; // px between two bars, ms one bar sounds
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const out = x => 1 - (1 - x) ** 3;

  /* ---------------------------------------------------------------------------------------------- shared */

  const heights = svg => svg.dataset.h.split(",").map(Number);
  /** Draws bars: `at(i)` is the height of the i-th from the left end, 0 to 100; `shift` moves them by part of a step. */
  function draw(svg, n, at, shift = 0) {
    const k = svg.dataset.scale / 100; let d = "";
    for (let i = 0; i < n; i++) { const h = at(i); if (h) d += `M${((i + shift) * PITCH).toFixed(1)} 0v${(-h * k).toFixed(1)}`; }
    svg.firstChild.setAttribute("d", d);
  }
  /** Runs `step(ms since start)` on every frame until it returns false. Returns a function that stops it. */
  function loop(step) {
    let id, t0 = performance.now();
    const f = t => { if (step(Math.max(0, t - t0)) !== false) id = requestAnimationFrame(f); };
    id = requestAnimationFrame(f);
    return () => cancelAnimationFrame(id);
  }
  /** Splits a block into words that can be written one after another. */
  function words(el) {
    if (el.words || $(".t", el)) return (el.words ||= $$(".t", el));
    const texts = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) texts.push(walk.currentNode);
    for (const node of texts) node.replaceWith(...node.data.split(/(\s+)/).filter(Boolean).map(t => {
      if (!t.trim()) return t;
      const s = document.createElement("span"); s.className = "t"; s.textContent = t; return s;
    }));
    return (el.words = $$(".t", el));
  }
  /** Writes the block word by word inside `span` ms. */
  function write(el, span, delay = 0) {
    if (still.matches) return fade(el);
    const w = words(el);
    w.forEach((s, i) => { s.getAnimations().forEach(a => a.cancel()); s.animate([{ opacity: 0, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }],
      { duration: 160, delay: delay + span * i / w.length, easing: WRITE, fill: "backwards" }); });
    $$("mark", el).forEach(m => m.animate([{ backgroundColor: "transparent" }, {}], { duration: 250, delay: delay + span, easing: FADE, fill: "backwards" }));
  }
  /** The same, with the caret walking in front of the words. */
  function type(ty, span, delay) {
    write(ty, span, delay); if (still.matches) return;
    const caret = ty.nextElementSibling, end = caret.getBoundingClientRect(), w = words(ty).map(s => s.getBoundingClientRect()), all = delay + span;
    const to = (x, r) => `translate(${x - end.left}px, ${r.top - w[w.length - 1].top}px)`;
    caret.animate([{ transform: to(w[0].left, w[0]), easing: "steps(1, end)" }, ...w.slice(0, -1).map((r, i) => ({ transform: to(r.right + 2, r), offset: (delay + span * i / w.length) / all, easing: "steps(1, end)" })), { transform: "none" }], { duration: all });
  }
  const fade = el => el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 250, easing: FADE });
  const riseUp = (el, by, delay = 0) => el.animate([{ transform: `translateY(${by}px)` }, { transform: "none" }], { duration: 1000, delay, easing: RISE, fill: "backwards" });
  /** Hides a chapter that is still under the fold and calls `enter` when it comes on screen. With Reduce Motion it is simply there. */
  function arrive(ch, enter, share = .35) {
    if (still.matches) return;
    const target = $(".field", ch) || ch;
    if (target.getBoundingClientRect().top < innerHeight * .6) return enter();
    ch.classList.add("before");
    new IntersectionObserver((e, o) => { if (e.some(x => x.isIntersecting)) { o.disconnect(); ch.classList.remove("before"); enter(); } }, { threshold: share, rootMargin: "99999px 0px 0px" }).observe(target); // a chapter that was jumped over has arrived too
  }
  /** Tells `on` whether the element is on screen. */
  const watch = (el, on) => new IntersectionObserver(e => on(e[e.length - 1].isIntersecting), { threshold: .15 }).observe(el);
  /** A row of pills where one is pressed. */
  function choose(group, on) {
    group.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      $$("button", group).forEach(x => x.setAttribute("aria-pressed", x === b));
      on(b, +b.dataset.i);
    });
  }
  const only = (list, i, cls = "on") => list.forEach((x, k) => x.classList.toggle(cls, k === i));

  /* ------------------------------------------------------------------- 1. hero: press the sun, and it is written */
  (() => {
    const ch = $(".hero"), sun = $(".sun", ch), [right, left] = $$(".bars", ch), clock = $(".clock span", ch), note = $(".note", ch);
    const face = $(".ask b", ch), status = $("[role=status]", ch), labels = sun.dataset.labels.split("|"), ts = $$(".note .t", ch);
    const fall = k => 1 - .5 * Math.min(k, 90) / 90; // older sound stands lower, as a ridge does further away
    const ridge = heights(right), total = ridge.length, raw = ridge.map((h, i) => h / fall(i)).reverse();
    let halt = () => {}, n = total, state = "rest";
    function show(x) { // x bars have been said; the newest stands at the sun
      const whole = Math.floor(x), part = x - whole, count = Math.min(whole, 130);
      const at = i => raw[whole - 1 - i] * fall(i) * (i === 0 ? part : 1);
      draw(right, count, at, part - 1 + .5); draw(left, count, at, part - 1 + .5);
    }
    const rest = () => { const at = i => ridge[i]; draw(right, Math.min(total, 130), at); draw(left, Math.min(total, 130), at); };
    function say(x) {
      const said = ts.filter(t => +t.dataset.b <= x).length;
      ts.forEach((t, i) => { t.classList.toggle("on", i < said); t.classList.toggle("fresh", i >= said - 2 && i < said && x < total); });
      clock.textContent = "0:" + String(Math.floor(x * BAR / 1000)).padStart(2, "0");
    }
    function start() {
      halt(); state = "recording"; ch.classList.remove("saved"); ch.classList.add("recording", "written-now", "ringing");
      sun.setAttribute("aria-label", labels[1]); status.textContent = "";
      if (still.matches) { n = total; return stop(); }
      ts.forEach(t => t.classList.remove("on")); fade(note); say(0);
      halt = loop(t => { n = t / BAR; if (n >= total) { stop(); return false; } show(n); say(n); });
    }
    function stop() {
      halt(); state = "saved"; ch.classList.remove("ringing");
      const from = n;
      const end = () => { n = total; rest(); ch.classList.remove("recording"); ch.classList.add("saved"); face.textContent = ch.dataset.again; sun.setAttribute("aria-label", labels[2]); status.textContent = status.dataset.done; };
      if (from >= total || still.matches) { say(total); end(); if (still.matches) fade(note); return; }
      halt = loop(t => { const p = out(clamp(t / 700, 0, 1)); n = from + (total - from) * p; show(n); say(n); if (t >= 700) { end(); return false; } });
    }
    function again() { state = "rest"; ch.classList.remove("saved", "written-now", "recording"); face.textContent = ch.dataset.press; fade($(".pitch", ch)); fade($(".plate", ch)); sun.setAttribute("aria-label", labels[0]); }
    sun.addEventListener("click", () => state === "recording" ? stop() : start());
    watch(ch, seen => { if (!seen && state === "recording") stop(); });

    if (!still.matches && scrollY < 100) { // the line of bars wakes up around the rising sun, once
      const r = sun.offsetHeight;
      sun.animate([{ transform: `translateY(${r}px)` }, { transform: "none" }], { duration: 1100, easing: RISE, fill: "backwards" });
      loop(t => { const p = t / 1500; const at = i => ridge[i] * out(clamp(p * 1.9 - i / 90, 0, 1)); const c = Math.min(total, 130); draw(right, c, at); draw(left, c, at); return state === "rest" && p < 1; });
    }
  })();

  /* --------------------------------------------------------------------- 2. find: one word, and the note plays there */
  (() => {
    const ch = $(".find"), field = $(".field", ch), group = $(".tabs", ch), typed = $(".typed", ch), cards = $$(".card", ch), hits = $$(".hit", ch), opens = $$(".open", ch), phone = $(".phone", ch);
    const first = $("button", group); let run = 0;
    async function pick(b, i, letters = 45) {
      const mine = ++run;
      const w = b.dataset.word, card = +b.dataset.card;
      if (still.matches) { typed.textContent = w; ch.classList.add("searching"); field.className = "field " + b.dataset.hue; only(hits, i); only(opens, i); return; }
      hits.forEach(h => h.classList.remove("on"));
      cards.forEach(c => c.hidden = false); phone.classList.remove("opened"); typed.textContent = ""; await wait(260); if (mine !== run) return;
      for (let k = 1; k <= w.length; k++) { typed.textContent = w.slice(0, k); await wait(letters); if (mine !== run) return; }
      const was = new Map(cards.filter(c => !c.hidden).map(c => [c, c.getBoundingClientRect()]));
      cards.forEach((c, k) => c.hidden = k !== card);
      const now = cards[card].getBoundingClientRect(), old = was.get(cards[card]);
      cards[card].animate(old ? [{ transform: `translate(${old.left - now.left}px,${old.top - now.top}px)` }, { transform: "none" }] : [{ opacity: 0, transform: "translateY(24px)" }, { opacity: 1, transform: "none" }], { duration: 600, easing: RISE });
      field.className = "field " + b.dataset.hue;
      only(hits, i);
      setTimeout(() => { if (mine === run) { only(opens, i); void phone.offsetWidth; phone.classList.add("opened"); $(".player em", opens[i]).animate([{ left: 0 }, {}], { duration: 1100, delay: 250, easing: RISE, fill: "backwards" }); } }, 750);
    }
    choose(group, pick);
    typed.textContent = first.dataset.word; phone.classList.add("opened");
    arrive(ch, () => { riseUp(phone, phone.offsetHeight * .8); phone.classList.remove("opened"); typed.textContent = ""; cards.forEach(c => c.hidden = false); hits.forEach(h => h.classList.remove("on")); setTimeout(() => { if (!run) pick(first, 0, 90); }, 1000); });
  })();

  /* ---------------------------------------- 3. refine: the spoken words set behind the line, and rise again */
  (() => {
    if (!$(".refine")) return; // the Russian and Ukrainian pages have no such chapter
    const ch = $(".refine"), field = $(".field", ch), said = $$(".said .w", ch), results = $$(".result", ch);
    let run = 0;
    const said0 = $(".said", ch), trace = said0.cloneNode(true); trace.classList.add("trace"); trace.setAttribute("aria-hidden", "true"); said0.after(trace); const traces = $$(".w", trace); // where the words were, while they are away
    const measure = () => { const end = field.getBoundingClientRect().bottom; said.forEach(w => { w.getAnimations().forEach(a => a.cancel()); w.home = getComputedStyle(w).transform; const r = w.getBoundingClientRect(); w.fall = end - r.top + 24; w.row = Math.round((end - r.bottom) / parseFloat(getComputedStyle(w.parentElement).lineHeight)); w.x = r.left / innerWidth; });
      const top = Math.max(...said.map(w => w.row)); said.forEach(w => { w.down = w.row * 110 + w.x * 200; w.up = (top - w.row) * 110 + w.x * 200; }); }; // the lowest row sets first and rises last, so no word passes through another
    const rise = () => said.forEach((w, i) => w.animate([{ transform: `translateY(${w.fall}px)` }, { transform: w.home }], { duration: 1000, delay: w.up, easing: RISE, fill: "backwards" }));
    choose($(".tabs", ch), async (b, i) => {
      const mine = ++run;
      if (still.matches) { only(results, i); return fade(results[i]); }
      measure();
      const falls = said.map((w, k) => w.animate([{ transform: w.home }, { transform: `translateY(${w.fall}px)` }], { duration: 620, delay: w.down, easing: SET, fill: "both" }));
      traces.forEach((w, k) => w.animate([{ opacity: 0 }, { opacity: .16 }], { duration: 260, delay: said[k].down + 460, fill: "both" }));
      results.forEach(r => r.classList.remove("on"));
      await wait(480); if (mine !== run) return;
      only(results, i); write(results[i], 900);
      await wait(1500); if (mine !== run) return;
      falls.forEach(a => a.cancel()); rise(); traces.forEach((w, k) => w.animate([{ opacity: .16 }, { opacity: 0 }], { duration: 160, delay: said[k].up, fill: "both" }));
    });
    arrive(ch, () => { measure(); rise(); write(results[0], 900, 700); });
  })();

  /* ------------------------------------------------------- 4. dictate: hold the key, talk, let go, and it is typed */
  (() => {
    const ch = $(".dictate"), key = $(".key", ch), cue = $(".cue", ch), svg = $(".bars", ch), raws = $$(".raw", ch), docs = $$(".doc", ch), levels = $$(".lv i", ch);
    const voices = JSON.parse(ch.dataset.voices); let cur = 0, n = 0, t0 = 0, holding = false, auto = false, halt = () => {}, seen = false;
    const room = () => Math.ceil((svg.getBoundingClientRect().left) / (PITCH * (small.matches ? .5 : 1))) + 1;
    const show = (v, x) => { const w = Math.floor(x), p = x - w; draw(svg, Math.min(room(), w), i => (v[w - 1 - i] ?? 4) * (i === 0 ? p : 1), p - .5); };
    const rest = () => { const v = voices[cur], c = room(); draw(svg, c, i => v[(v.length * 9 - 1 - i) % v.length]); };
    function say(x) { $$(".t", raws[cur]).forEach(t => t.classList.toggle("on", +t.dataset.b <= x)); levels.forEach((l, i) => l.style.transform = `scaleY(${clamp((voices[cur][Math.floor(x) - i] ?? 8) / 100, .22, 1)})`); }
    const letGo = () => { cue.classList.remove("wait"); cue.textContent = cue.dataset.go; };
    function hold(self) {
      if (holding) return; holding = true; auto = self; t0 = performance.now(); halt();
      cur = (cur + 1) % voices.length; n = 0;
      key.classList.add("down"); ch.classList.add("holding"); cue.classList.add("wait"); cue.textContent = cue.dataset.keep;
      only(raws, cur); only(docs, cur); $(".ty", docs[cur]).style.display = "none"; say(-1);
      const v = voices[cur];
      if (still.matches) { say(1e4); letGo(); if (auto) release(); return; }
      halt = loop(t => { n = t / BAR; show(n < v.length ? v : v.concat(Array(Math.ceil(n - v.length) + 1).fill(4)), n); say(n); if (n > v.length + 1) letGo(); if (auto && n > v.length + 3) { release(); return false; } });
    }
    function release() {
      if (!holding) return; holding = false; key.classList.remove("down"); halt();
      const short = performance.now() - t0 < 350 && !auto;
      ch.classList.remove("holding"); cue.classList.remove("wait"); cue.textContent = cue.dataset.hold;
      const ty = $(".ty", docs[cur]); ty.style.display = "";
      if (short) { cur = (cur + voices.length - 1) % voices.length; only(raws, cur); only(docs, cur); cue.textContent = cue.dataset.keep; cue.classList.add("wait"); setTimeout(() => { cue.textContent = cue.dataset.hold; cue.classList.remove("wait"); }, 1400); return rest(); }
      type(ty, 400, 200);
      if (still.matches) return rest();
      const v = voices[cur], c = room(); halt = loop(t => { const p = out(clamp(t / 600, 0, 1)); draw(svg, c, i => p * v[(v.length * 9 - 1 - i) % v.length] + (1 - p) * (v[Math.floor(n) - 1 - i] ?? 0)); return t < 600; });
    }
    key.addEventListener("pointerdown", e => { if (e.button) return; key.setPointerCapture(e.pointerId); hold(false); });
    for (const x of ["pointerup", "pointercancel"]) key.addEventListener(x, release);
    key.addEventListener("contextmenu", e => e.preventDefault());
    key.addEventListener("keydown", e => { if (e.key === " " && !e.repeat) { e.preventDefault(); hold(false); } else if (e.key === " ") e.preventDefault(); });
    key.addEventListener("keyup", e => { if (e.key === " ") { e.preventDefault(); release(); } });
    key.addEventListener("click", e => { if (e.detail === 0 && !holding) hold(true); }); // Enter, or a screen reader: the whole hold plays
    addEventListener("keydown", e => { if (e.code === "MetaRight" && seen && !e.repeat) hold(false); });
    addEventListener("keyup", e => { if (e.code === "MetaRight") release(); });
    addEventListener("blur", () => { if (!auto) release(); });
    watch($(".field", ch), s => { seen = s; if (!s) release(); });
    rest(); addEventListener("resize", () => { if (!holding) rest(); });
    arrive(ch, () => { riseUp(key, key.offsetHeight + 30); raws[0].animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1 }); write(raws[0], 900, 500); type($(".ty", docs[0]), 400, 1700); const v = voices[0], c = room(); halt = loop(t => { draw(svg, c, i => v[(v.length * 9 - 1 - i) % v.length] * out(clamp((t - 300) / 500 - i / 60, 0, 1))); return t < 2600; }); });
  })();

  /* the language menu closes on a press outside it or Escape */
  const menu = $(".lang");
  if (menu) { addEventListener("pointerdown", e => { if (!menu.contains(e.target)) menu.open = false; }); addEventListener("keydown", e => { if (e.key === "Escape" && menu.open) { menu.open = false; $("summary", menu).focus(); } }); }

  /* -------------------------------------------------------------------------------- 5. calls: one side at a time */
  (() => {
    const ch = $(".calls"), rows = $$("li", ch), list = $("ol", ch), svgs = $$(".two .bars", ch).map(s => [s, heights(s)]), now = $(".now", ch);
    const turns = $$(".turn", ch).map(t => [t, +t.style.getPropertyValue("--n")]);
    const down = s => s.classList.contains("them") ? -1 : 1;
    const flags = $$("button.turn", ch), pills = $$(".tabs button", ch); // the flags on the line and the app's own pills in the window say the same thing
    flags.forEach(f => f.addEventListener("click", () => side(+ch.dataset.show === +f.dataset.i ? 0 : +f.dataset.i)));
    choose($(".tabs", ch), (b, i) => side(i));
    function side(i) {
      pills.forEach((y, k) => y.setAttribute("aria-pressed", k === i)); flags.forEach(f => f.setAttribute("aria-pressed", +f.dataset.i === i));
      list.style.minHeight = Math.max(list.offsetHeight, parseFloat(list.style.minHeight) || 0) + "px";
      const was = rows.map(r => r.hidden ? null : r.getBoundingClientRect().top);
      const step = PITCH * (small.matches ? .5 : 1), them = now.offsetLeft, mine = turns.find(([t]) => t.classList.contains("me"))[0].offsetLeft + 16 * step;
      two.style.removeProperty("--tape"); now.style.transform = i === 1 ? `translateX(${Math.min(mine, innerWidth - 60) - them}px)` : ""; // the sun goes where that voice speaks
      rows.forEach((r, k) => r.classList.toggle("playing", k === (i === 1 ? 1 : 0)));
      ch.dataset.show = i; rows.forEach(r => r.hidden = i ? !r.classList.contains(i === 1 ? "me" : "them") : r.classList.contains("later"));
      if (still.matches) return fade(list);
      rows.forEach((r, k) => { if (r.hidden) return; const d = was[k] === null ? null : was[k] - r.getBoundingClientRect().top;
        r.animate(d === null ? [{ opacity: 0 }, { opacity: 1 }] : [{ transform: `translateY(${d}px)` }, { transform: "none" }], { duration: 420, easing: RISE }); });
    }
    addEventListener("resize", () => { list.style.minHeight = ""; now.style.transform = ""; two.style.removeProperty("--tape"); });
    /* the sun is the playhead: drag it along the line, press the line, or use the arrows; the words follow */
    // Left of where it rests the sun walks along the tape; right of it the tape runs faster under it, so the end of the call is at the edge of the screen.
    const two = $(".two", ch), spoken = rows.filter(r => !r.classList.contains("later")), starts = turns.map(([t]) => t);
    const tape = () => { const from = starts[0].offsetLeft + 4, rest = now.offsetLeft, edge = innerWidth - (small.matches ? 30 : 60); return { from, rest, edge, by: (from + two.dataset.end * PITCH * (small.matches ? .5 : 1) - rest) / (edge - rest) }; };
    function seek(x) {
      const { from, rest, edge, by } = tape(), to = clamp(x, from, edge), at = to <= rest ? to : rest + (to - rest) * by, k = Math.max(0, starts.findLastIndex(s => s.offsetLeft <= at));
      if (+ch.dataset.show) side(0);
      now.style.transform = `translateX(${to - rest}px)`; two.style.setProperty("--tape", to - at + "px"); now.setAttribute("aria-valuenow", k + 1); now.setAttribute("aria-valuetext", $("p", spoken[k]).textContent);
      rows.forEach(r => r.classList.toggle("playing", r === spoken[k]));
    }
    let grip = null;
    two.addEventListener("pointerdown", e => {
      if (e.target.closest("button") || e.button) return;
      const held = e.target.closest(".now"); grip = held ? e.clientX - now.getBoundingClientRect().left : 0;
      two.setPointerCapture(e.pointerId); if (held) now.classList.add("held"); else seek(e.clientX);
    });
    two.addEventListener("pointermove", e => { if (grip !== null) { now.classList.add("held"); seek(e.clientX - grip); } });
    ["pointerup", "pointercancel"].forEach(n => two.addEventListener(n, () => { grip = null; now.classList.remove("held"); }));
    now.addEventListener("keydown", e => {
      const by = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]; if (!by) return; e.preventDefault();
      const k = clamp(+now.getAttribute("aria-valuenow") - 1 + by, 0, spoken.length - 1), t = tape(), at = starts[k].offsetLeft + 6; seek(at <= t.rest ? at : t.rest + (at - t.rest) / t.by);
    });
    arrive(ch, () => {
      const full = now.offsetLeft;
      loop(t => { const p = clamp(t / 1600, 0, 1), n = p * 220; svgs.forEach(([s, h]) => draw(s, h.length, i => down(s) * h[i] * out(clamp((n - i) / 14, 0, 1)))); return p < 1 || (svgs.forEach(([s, h]) => draw(s, h.length, i => down(s) * h[i])), false); });
      now.animate([{ transform: `translateX(${-full}px)` }, { transform: "none" }], { duration: 1100, easing: "cubic-bezier(.3,.2,.3,1)", fill: "backwards" });
    });
  })();

  /* ---------------------------------------------------------------------------------------- 6. languages */
  (() => {
    const ch = $(".languages"), rows = $$(".band p", ch);
    choose($(".tabs", ch), (b, i) => { ch.classList.toggle("english", i === 1); rows.forEach(r => { const s = $(i ? ".b" : ".a", r); if (s && $(".b", r)) write(s, 420, 60); }); });
  })();

  /* ------------------------------------------------- 7. airplane: the clouds go, the sun and the words go on */
  (() => {
    const ch = $(".airplane"), sw = $(".switch", ch), sun = $(".field > .half", ch), ts = $$(".written .t", ch), base = heights(sun), clouds = $$(".cloud", ch);
    const total = +ts[ts.length - 1].dataset.b + 12; let halt = () => {}, x = 0;
    let level = .5;
    const say = n => { // the sun is as loud as the word
      level += ((base[Math.floor(n)] ?? 5) / 100 - level) * .16; sun.style.transform = `scale(${(.74 + .5 * level).toFixed(3)})`;
      const said = ts.filter(t => +t.dataset.b <= n).length; ts.forEach((t, i) => { t.classList.toggle("next", i >= said); t.classList.toggle("tip", i === said - 1 && n < total); });
    };
    sw.addEventListener("click", () => { const on = sw.getAttribute("aria-checked") !== "true"; sw.setAttribute("aria-checked", on); ch.classList.toggle("offline", on); });
    if (still.matches) return;
    watch($(".field", ch), seen => { // written over and over while it is on screen; the finished note rests for four seconds
      halt(); if (!seen) return;
      const from = x; halt = loop(t => { x = from + t / BAR; if (x > total + 65) { x = 0; watchAgain(); return false; } say(Math.min(x, total)); });
    });
    function watchAgain() { halt = loop(t => { x = t / BAR; if (x > total + 65) { watchAgain(); return false; } say(Math.min(x, total)); }); }
    x = total * .45; say(x);
    arrive(ch, () => { riseUp(sw, sw.offsetHeight + 40); clouds.forEach((c, i) => c.animate([{ transform: "translateX(60vw)" }, { transform: "none" }], { duration: 1300 + i * 400, easing: RISE, fill: "backwards" })); });
  })();

  /* ----------------------------------------------------------------------------- 8. questions: the mark is drawn */
  (() => {
    const ch = $(".questions"), hook = $(".hook path", ch), dot = $(".half", ch);
    arrive(ch, () => { const l = hook.getTotalLength(); hook.style.strokeDasharray = l; const a = hook.animate([{ strokeDashoffset: l }, { strokeDashoffset: 0 }], { duration: 800, easing: "cubic-bezier(.4, 0, .2, 1)", fill: "backwards" }); a.onfinish = () => hook.style.strokeDasharray = "";
      dot.animate([{ transform: "translateY(110%)" }, { transform: "none" }], { duration: 700, delay: 650, easing: RISE, fill: "backwards" }); });
  })();

  /* ------------------------------------------------------------------------------- 9. closing: the sun is up */
  (() => {
    const ch = $(".closing"), sun = $(".risen", ch), svgs = $$(".at > .bars", ch).map(s => [s, heights(s)]);
    arrive(ch, () => { riseUp(sun, sun.offsetHeight * .9); loop(t => { svgs.forEach(([s, h]) => draw(s, h.length, i => h[i] * out(clamp((t - 200 - i * 9) / 500, 0, 1)))); return t < 2200; }); }, .4);
    // "Say it": back to the sun that is pressed.
    $("a", sun).addEventListener("click", e => { e.preventDefault(); scrollTo({ top: 0, behavior: still.matches ? "auto" : "smooth" }); $(".hero .sun").focus({ preventScroll: true }); });
  })();
})();
