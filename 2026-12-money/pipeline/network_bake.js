// Bake the layout: node pipeline/network_bake.js <in.json> <out.json>. Same code as the page.
const fs = require("fs"), {makeSim, nodeRadius} = require("./network_layout.js"), {noverlap} = require("./network_noverlap.js");
const d = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const t0 = Date.now();
const sim = makeSim(d.nodes, d.links, nodeRadius, d.layout);
sim.settle();
const nov = d.layout && d.layout.noverlap ? noverlap(d.nodes, nodeRadius, d.layout.noverlap) : null;  // no-overlap pass, so no node hides under another
d.nodes.forEach(n => { n.x = Math.round(n.x * 10) / 10; n.y = Math.round(n.y * 10) / 10; delete n.vx; delete n.vy; delete n.fx; delete n.fy; });
fs.writeFileSync(process.argv[3], JSON.stringify(d));
console.log(`baked ${d.nodes.length} nodes in ${Date.now() - t0} ms` + (nov ? `; noverlap ${JSON.stringify(nov)}` : ""));
