/* Damped spring layout, adapted from Paperraven's citation-network page
 * (src/paperraven/network.py, https://github.com/aaronclauset/paperraven).
 * Copyright (c) 2026, Aaron Clauset. BSD 3-Clause License: redistribution and use in source
 * and binary forms, with or without modification, are permitted provided that the copyright
 * notice, this list of conditions and the disclaimer are retained. THIS SOFTWARE IS PROVIDED
 * "AS IS", WITHOUT WARRANTY OF ANY KIND. Full license: the LICENSE file of that repository.
 *
 * Changes for Charting Boulder: the simulation is a factory that takes the node radius and
 * constants, so the same code bakes the layout at build time (Node) and runs during a drag in
 * the page. Edges are springs with a natural length, nodes repel and are held loosely to the
 * centre, every velocity is damped, and a cooling factor brings the picture to rest. It starts
 * from a fixed sunflower spiral and runs a fixed number of steps, never a time. The bake may
 * raise the final settling budget (opt.settle), so the page starts truly at rest.
 *
 * Anchoring (Charting Boulder, D21): with opt.anchor > 0, each node with a reference position
 * (n.ax, n.ay) also feels a spring toward it, scaled by warmth like the other forces, and
 * settle() starts from the references instead of the spiral. Laying out the union graph once
 * and anchoring every filtered view to it keeps nodes in place across thresholds (a
 * foresighted layout, Diehl and Gorg 2002, with an anchoring force).
 */
function makeSim(nodes, edges, radius, opt) {
  "use strict";
  opt = opt || {};
  var LINK = opt.link || 46, CHARGE = opt.charge || -110, CENTRE = opt.centre || 0.05,
      DAMPING = 0.4, COLLIDE = 0.7, ALPHA_MIN = 0.001, ANCHOR = opt.anchor || 0,
      COOLING = 1 - Math.pow(ALPHA_MIN, 1 / 300), DRAG_ALPHA = 0.2;
  var degree = nodes.map(function () { return 0; });
  edges.forEach(function (e) { degree[e[0]]++; degree[e[1]]++; });
  var linked = nodes.filter(function (n, i) { return degree[i] > 0; });
  var springs = edges.map(function (e) {
    var ds = degree[e[0]], dt = degree[e[1]];
    // Charting Boulder: an optional third entry is the edge weight; with opt.wref, heavier
    // edges pull harder (capped at twice Paperraven's strength).
    var k = (opt.wref && e.length > 2) ? Math.min(2, e[2] / opt.wref) : 1;
    return {s: nodes[e[0]], t: nodes[e[1]], strength: k / Math.min(ds, dt), bias: ds / (ds + dt)};
  });
  var sim = {alpha: 1, alphaTarget: 0, ALPHA_MIN: ALPHA_MIN, DRAG_ALPHA: DRAG_ALPHA};
  sim.spiral = function () {
    linked.forEach(function (n, i) {
      var r = 12 * Math.sqrt(0.5 + i), a = i * Math.PI * (3 - Math.sqrt(5));
      n.x = r * Math.cos(a); n.y = r * Math.sin(a);
    });
  };
  nodes.forEach(function (n) { n.vx = 0; n.vy = 0; n.fx = null; n.fy = null; });
  sim.tick = function () {
    var alpha = sim.alpha = sim.alpha + (sim.alphaTarget - sim.alpha) * COOLING;
    springs.forEach(function (l) {
      var dx = l.t.x + l.t.vx - l.s.x - l.s.vx, dy = l.t.y + l.t.vy - l.s.y - l.s.vy;
      var d = Math.sqrt(dx * dx + dy * dy) || 1e-6, f = (d - LINK) / d * alpha * l.strength;
      dx *= f; dy *= f;
      l.t.vx -= dx * l.bias; l.t.vy -= dy * l.bias;
      l.s.vx += dx * (1 - l.bias); l.s.vy += dy * (1 - l.bias);
    });
    for (var i = 0; i < linked.length; i++) {
      var a = linked[i], ra = radius(a);
      for (var j = i + 1; j < linked.length; j++) {
        var b = linked[j], dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy;
        if (d2 < 1) { dx = 0.5; dy = 0.5; d2 = 1; }
        var w = CHARGE * alpha / d2;
        a.vx += dx * w; a.vy += dy * w; b.vx -= dx * w; b.vy -= dy * w;
        var rr = ra + radius(b) + 1.5;
        if (d2 < rr * rr) {
          var d = Math.sqrt(d2), push = (rr - d) / d * COLLIDE * 0.5;
          a.vx -= dx * push; a.vy -= dy * push; b.vx += dx * push; b.vy += dy * push;
        }
      }
    }
    var moved = 0;
    linked.forEach(function (n) {
      n.vx -= n.x * CENTRE * alpha; n.vy -= n.y * CENTRE * alpha;
      if (ANCHOR && n.ax !== undefined) { n.vx -= (n.x - n.ax) * ANCHOR * alpha; n.vy -= (n.y - n.ay) * ANCHOR * alpha; }
      if (n.fx !== null) { n.x = n.fx; n.y = n.fy; n.vx = 0; n.vy = 0; return; }
      n.vx *= 1 - DAMPING; n.vy *= 1 - DAMPING;
      n.x += n.vx; n.y += n.vy;
      moved = Math.max(moved, Math.abs(n.vx) + Math.abs(n.vy));
    });
    return moved;
  };
  sim.settle = function () {  // the full cooling, then rest at the drag's warmth
    if (ANCHOR) { nodes.forEach(function (n) { if (n.ax !== undefined) { n.x = n.ax; n.y = n.ay; } }); sim.alpha = opt.startAlpha || 0.3; }
    else { sim.spiral(); sim.alpha = 1; }
    while (sim.alpha > ALPHA_MIN) { sim.tick(); }
    // Paperraven caps this budget for in-browser speed; a build-time bake can afford opt.settle.
    var budget = opt.settle || Math.min(3000, Math.floor(2e8 / Math.max(1, linked.length * linked.length)));
    for (var k = 0; k < budget; k++) { sim.alpha = DRAG_ALPHA; if (sim.tick() < 0.002) { break; } }
    sim.alpha = ALPHA_MIN;
    nodes.forEach(function (n) { n.vx = 0; n.vy = 0; });
    // As in Paperraven, nodes with no edge sit in a strip below the network, in input order.
    var alone = nodes.filter(function (n, i) { return degree[i] === 0 && !(ANCHOR && n.ax !== undefined); });  // anchored isolates keep their place
    if (alone.length) {
      var minX = Infinity, maxX = -Infinity, maxY = -Infinity;
      linked.forEach(function (n) { var r = radius(n); minX = Math.min(minX, n.x - r); maxX = Math.max(maxX, n.x + r); maxY = Math.max(maxY, n.y + r); });
      if (!linked.length) { minX = 0; maxX = 400; maxY = 0; }
      var step = 2.4 * Math.max.apply(null, alone.map(radius)), perRow = Math.max(1, Math.floor((maxX - minX) / step));
      alone.forEach(function (n, i) { n.x = minX + step / 2 + (i % perRow) * step; n.y = maxY + 40 + Math.floor(i / perRow) * step; });
    }
    sim.alone = alone.length;
  };
  return sim;
}
function nodeRadius(n) { return n.t === "c" ? 6 + 0.55 * Math.sqrt(n.donors) * 1.6 : (n.n >= 2 ? 3 : 2.2); }
if (typeof module !== "undefined") { module.exports = {makeSim: makeSim, nodeRadius: nodeRadius}; }
