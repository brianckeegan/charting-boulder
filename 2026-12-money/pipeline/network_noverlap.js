/* No-overlap pass (Charting Boulder, D25), after Gephi's Noverlap layout
 * (modules/LayoutPlugin/.../noverlap/NoverlapLayout.java, Gephi Consortium, CDDL 1.0 or GPL 3;
 * the algorithm is re-implemented here, not copied). Each node takes up a disc of radius
 * r * ratio + margin. For every overlapping pair, the overlap (plus a small overshoot) is split
 * along the line between their centres: each node moves by the share given by the other's
 * area, so a small donor dot moves more than a large campaign circle. The moves are summed,
 * scaled by speed, and applied together; repeat until no pair overlaps or maxIter steps.
 * Coincident nodes get a tiny seeded jitter so the result is the same on every run. */
function noverlap(nodes, radius, opt) {
  "use strict";
  opt = opt || {};
  var ratio = opt.ratio || 1, margin = opt.margin === undefined ? 1 : opt.margin, speed = opt.speed || 3,
      maxIter = opt.maxIter || 500, seed = opt.seed || 20261203, it = 0, collisions = -1, first = -1;
  function rand() { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var R = nodes.map(function (n) { return radius(n) * ratio + margin; });
  for (; it < maxIter && collisions !== 0; it++) {
    collisions = 0;
    var dx = nodes.map(function () { return 0; }), dy = nodes.map(function () { return 0; });
    for (var i = 0; i < nodes.length; i++) {
      var a = nodes[i];
      for (var j = i + 1; j < nodes.length; j++) {
        var b = nodes[j], xd = b.x - a.x, yd = b.y - a.y, rr = R[i] + R[j];
        if (Math.abs(xd) >= rr || Math.abs(yd) >= rr) continue;
        var dist = Math.sqrt(xd * xd + yd * yd), over = rr - dist;
        if (over <= 0) continue;
        collisions++;
        var ox, oy;
        if (dist > 0) { over += 0.05; ox = over * xd / dist; oy = over * yd / dist; }
        else { ox = 0.01 * (0.5 - rand()); oy = 0.01 * (0.5 - rand()); }
        var wa = R[i] * R[i], wb = R[j] * R[j], ra = wb / (wa + wb), rb = 1 - ra;
        dx[i] -= ra * ox; dy[i] -= ra * oy; dx[j] += rb * ox; dy[j] += rb * oy;
      }
    }
    if (first < 0) first = collisions;
    // Gephi multiplies by speed (3); a pass that moves by the full overlap at most keeps the
    // picture from jumping, so the move is speed / (speed + 2) of the summed displacement.
    var k = speed / (speed + 2);
    nodes.forEach(function (n, i) { if (n.fx === null || n.fx === undefined) { n.x += dx[i] * k; n.y += dy[i] * k; } });
  }
  return {iterations: it, overlaps_before: first, overlaps_after: collisions};
}
if (typeof module !== "undefined") { module.exports = {noverlap: noverlap}; }
