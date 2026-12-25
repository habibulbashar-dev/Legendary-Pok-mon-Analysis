const assert = require("assert"), fs = require("fs"), path = require("path");
const S = require("../docs/core.js");
const all = JSON.parse(fs.readFileSync(path.join(__dirname, "../docs/data.json"))).map(S.read);
assert.equal(all.length, 1025);
assert.equal(all.filter(m => m.legendary).length, 94);
const by = Object.fromEntries(all.map(m => [m.name, m]));
assert.equal(by.Mewtwo.total, 680); assert(by.Mewtwo.legendary && by.Mew.legendary && !by.Dragonite.legendary);
const c = S.count(all, 580);
assert.equal(c.hit + c.missed, 94); assert.equal(c.f1.toFixed(3), "0.774");
for (let i = 0; i < 200; i++) {
  const d = S.draw(all);
  assert.equal(d.length, 10); assert.equal(new Set(d.map(m => m.name)).size, 10);
  assert.equal(d.filter(m => m.legendary).length, 5);
}
console.log("page rules: all passed");
