// The rule, the counting and the fair draw for the game. No page code, so Node can test it.
(function (root) {
  const CUTOFF = 580;
  const read = row => ({ name: row[0], stats: row.slice(1, 7), legendary: row[7] === 1, generation: row[8],
    catchRate: row[9], total: row.slice(1, 7).reduce((a, b) => a + b, 0) });
  const rule = (mon, cutoff = CUTOFF) => mon.total >= cutoff;

  function count(all, cutoff) {
    let hit = 0, wrong = 0, missed = 0;
    for (const m of all) {
      const said = rule(m, cutoff);
      if (said && m.legendary) hit++; else if (said) wrong++; else if (m.legendary) missed++;
    }
    return { hit, wrong, missed, f1: hit ? 2 * hit / (2 * hit + wrong + missed) : 0 };
  }

  // Half Legendary, half strong ordinary species. Weak ones would give the answer away.
  function draw(all, rounds = 10, random = Math.random) {
    const mix = list => { const a = [...list]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
    const half = rounds / 2;
    return mix([...mix(all.filter(m => m.legendary)).slice(0, half), ...mix(all.filter(m => !m.legendary && m.total >= 500)).slice(0, half)]);
  }
  root.Study = { CUTOFF, read, rule, count, draw };
  if (typeof module !== "undefined") module.exports = root.Study;
})(typeof window === "undefined" ? globalThis : window);
