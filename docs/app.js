const $ = id => document.getElementById(id);
const NAMES = ["HP", "Attack", "Defense", "Sp. Atk", "Sp. Def", "Speed"];
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
let all = [], deck = [], at = 0, mine = 0, rules = 0, hinted = false;

const button = (text, cls, go) => { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.className = cls; b.onclick = go; return b; };

function start() { deck = Study.draw(all); at = mine = rules = 0; ask(); }

function ask() {
  const m = deck[at]; hinted = false;
  $("bars").setAttribute("aria-label", NAMES.map((n, i) => `${n} ${m.stats[i]}`).join(", "));
  if (!$("bars").children.length) $("bars").innerHTML = NAMES.map(n => `<div class="row"><span>${n}</span><span class="track"><i style="width:0"></i></span><b></b></div>`).join("");
  requestAnimationFrame(() => [...$("bars").children].forEach((r, i) => { r.querySelector("i").style.width = Math.min(100, m.stats[i] / 1.8) + "%"; r.querySelector("b").textContent = m.stats[i]; }));
  $("catch").hidden = true;
  $("verdict").innerHTML = `<h3>Pokémon ${at + 1} of ${deck.length}</h3><p>What do you think?</p>`;
  $("acts").replaceChildren(button("Legendary", "", () => answer(true)), button("Not Legendary", "alt", () => answer(false)),
    button("Show catch rate", "quiet", e => { hinted = true; $("catch").textContent = `Catch rate: ${m.catchRate}. Lower means harder to catch.`; $("catch").hidden = false; e.target.remove(); }));
  tell();
}

function answer(said) {
  const m = deck[at], r = Study.rule(m), ok = said === m.legendary, rok = r === m.legendary;
  mine += ok; rules += rok; at++;
  const kind = m.legendary ? "Legendary or Mythical" : "not Legendary";
  $("verdict").innerHTML = `<h3></h3><p>${ok ? "You were right" : "You were wrong"}. Its total is ${m.total}, so the rule said ${r ? "Legendary" : "not Legendary"} and was ${rok ? "right" : "wrong"}.</p>`;
  $("verdict").querySelector("h3").textContent = `${m.name} is ${kind}`;
  tell();
  const next = at < deck.length ? button("Next Pokémon", "", ask) : button("See the result", "", finish);
  $("acts").replaceChildren(next); next.focus({ preventScroll: true });
}

function finish() {
  const line = mine > rules ? "You beat the rule." : mine === rules ? "You drew with the rule." : "The rule won this time.";
  $("verdict").innerHTML = `<h3>${line}</h3><p>You got ${mine} of ${deck.length}. The rule got ${rules}. It only asks one thing: is the total ${Study.CUTOFF} or more?</p>`;
  const b = button("Play again", "", start); $("acts").replaceChildren(b); b.focus({ preventScroll: true });
}
const tell = () => { $("score").textContent = at ? `You ${mine}, rule ${rules}` : ""; };

// The picture of all species
const LOW = 170, HIGH = 730, STEP = 10;
let cols = [], picked = null;
function columns() {
  cols = Array.from({ length: (HIGH - LOW) / STEP }, () => []);
  for (const m of all) cols[Math.floor((m.total - LOW) / STEP)].push(m);
  cols.forEach(c => c.sort((a, b) => b.legendary - a.legendary));
}
function paint() {
  const c = $("dots"), w = c.clientWidth, h = c.clientHeight, d = devicePixelRatio || 1, g = c.getContext("2d");
  c.width = w * d; c.height = h * d; g.scale(d, d);
  const cut = +$("cut").value, cw = w / cols.length, tall = Math.max(...cols.map(x => x.length)), base = h - 26;
  const step = Math.min(cw, (base - 12) / tall);
  if (picked !== null) { g.fillStyle = "#143029"; g.globalAlpha = .09; g.fillRect(picked * cw, 0, cw, base); g.globalAlpha = 1; }
  cols.forEach((list, i) => list.forEach((m, k) => {
    const right = LOW + i * STEP >= cut;
    g.globalAlpha = right || m.legendary ? 1 : .55; g.fillStyle = css(m.legendary ? "--gold" : "--other");
    g.beginPath(); g.roundRect((i + .1) * cw, base - (k + .92) * step, cw * .8, Math.max(1.5, step * .8), 2); g.fill();
  }));
  g.globalAlpha = 1; g.fillStyle = css("--ink"); g.strokeStyle = css("--ink"); g.lineWidth = 2;
  const x = (cut - LOW) / STEP * cw; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, base + 4); g.stroke();
  g.font = "14px 'Atkinson Hyperlegible',sans-serif"; g.textAlign = "center";
  for (const t of [200, 300, 400, 500, 600, 700]) g.fillText(t, (t - LOW) / STEP * cw, h - 6);
}
function count() {
  const cut = +$("cut").value, r = Study.count(all, cut), n = r.hit + r.missed;
  $("cutv").textContent = cut;
  $("count").innerHTML = `This line finds <b>${r.hit} of ${n}</b> Legendaries, with ${r.wrong} false alarm${r.wrong === 1 ? "" : "s"}. F1-score ${r.f1.toFixed(2)}.`;
  paint();
}
$("cut").oninput = count;
$("dots").onclick = e => {
  const box = $("dots").getBoundingClientRect(), i = Math.min(cols.length - 1, Math.max(0, Math.floor((e.clientX - box.left) / box.width * cols.length)));
  picked = i;
  const list = cols[i], t = LOW + i * STEP;
  const say = (title, some) => some.length ? `${title}: ${some.slice(0, 8).map(m => m.name).join(", ")}${some.length > 8 ? ` and ${some.length - 8} more` : ""}. ` : "";
  $("who").textContent = `Total ${t} to ${t + 9}. ` + (list.length ? say("Legendary", list.filter(m => m.legendary)) + say("Not Legendary", list.filter(m => !m.legendary)) : "Nobody is here.");
  paint();
};
new ResizeObserver(() => cols.length && paint()).observe($("dots"));

fetch("data.json").then(r => r.json()).then(rows => { all = rows.map(Study.read); columns(); count(); start(); })
  .catch(() => { $("verdict").innerHTML = "<h3>The data didn't load</h3><p>Check your connection and reload the page.</p>"; });
