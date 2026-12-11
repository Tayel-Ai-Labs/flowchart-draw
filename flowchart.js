/*
 * flowchart.js: draws a flowchart step by step, like a pen.
 *
 * The whole trick (the same one ListifyAI's score ring uses):
 *   1. Give a line a dash as long as the line itself:   stroke-dasharray: L
 *   2. Push that dash out of view:                       stroke-dashoffset: L   -> invisible
 *   3. Animate the offset back to zero:                  stroke-dashoffset: 0   -> it "draws"
 * L comes from path.getTotalLength(), so it works for any shape.
 *
 * Usage:
 *   drawFlowchart(svgElement, { nodes: [...], edges: [...] }, { step: 450 });
 * No dependencies.
 */
(function () {
  const NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }

  // Outline of a node as a path, so its border can be "drawn" too.
  function shapePath(n) {
    const { x, y, w, h } = n;
    const l = x - w / 2, r = x + w / 2, t = y - h / 2, b = y + h / 2;
    if (n.shape === "diamond") return `M ${x} ${t} L ${r} ${y} L ${x} ${b} L ${l} ${y} Z`;
    const rad = n.shape === "pill" ? h / 2 : 10;
    return `M ${l + rad} ${t} H ${r - rad} A ${rad} ${rad} 0 0 1 ${r} ${t + rad} V ${b - rad}
            A ${rad} ${rad} 0 0 1 ${r - rad} ${b} H ${l + rad} A ${rad} ${rad} 0 0 1 ${l} ${b - rad}
            V ${t + rad} A ${rad} ${rad} 0 0 1 ${l + rad} ${t} Z`;
  }

  // Where an edge leaves / enters a node.
  function port(n, side) {
    if (side === "bottom") return [n.x, n.y + n.h / 2];
    if (side === "top") return [n.x, n.y - n.h / 2];
    if (side === "left") return [n.x - n.w / 2, n.y];
    return [n.x + n.w / 2, n.y];
  }

  // Right-angle route between two nodes.
  function edgePath(a, b, e) {
    const from = e.from_side || (Math.abs(b.y - a.y) > Math.abs(b.x - a.x) ? (b.y > a.y ? "bottom" : "top") : (b.x > a.x ? "right" : "left"));
    const to = e.to_side || { bottom: "top", top: "bottom", right: "left", left: "right" }[from];
    const [x1, y1] = port(a, from), [x2, y2] = port(b, to);
    if (from === "bottom" || from === "top") {
      if (to === "top" || to === "bottom") {
        const my = (y1 + y2) / 2;
        return x1 === x2 ? `M ${x1} ${y1} V ${y2}` : `M ${x1} ${y1} V ${my} H ${x2} V ${y2}`;
      }
      return `M ${x1} ${y1} V ${y2} H ${x2}`;
    }
    if (to === "left" || to === "right") {
      const mx = (x1 + x2) / 2;
      return y1 === y2 ? `M ${x1} ${y1} H ${x2}` : `M ${x1} ${y1} H ${mx} V ${y2} H ${x2}`;
    }
    return `M ${x1} ${y1} H ${x2} V ${y2}`;
  }

  // Hide a path behind its own dash, ready to be drawn.
  function prime(path) {
    const len = path.getTotalLength();
    path.style.strokeDasharray = `${len} ${len}`;
    path.style.strokeDashoffset = `${len}`;
    return len;
  }

  function draw(path, ms) {
    path.style.transition = `stroke-dashoffset ${ms}ms cubic-bezier(.65,0,.35,1)`;
    path.getBoundingClientRect(); // commit the start state before changing it
    path.style.strokeDashoffset = "0";
  }

  const wait = (ms) => new Promise((r) => setTimeout(r, ms));

  async function drawFlowchart(svg, chart, opts = {}) {
    const step = opts.step ?? 450;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    svg.replaceChildren();
    const defs = el("defs", {}, svg);
    const marker = el("marker", { id: "fc-arrow", viewBox: "0 0 10 10", refX: 9, refY: 5,
      markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, defs);
    el("path", { d: "M 0 0 L 10 5 L 0 10 z", class: "fc-arrowhead" }, marker);

    const edgeLayer = el("g", { class: "fc-edges" }, svg);
    const nodeLayer = el("g", { class: "fc-nodes" }, svg);
    const byId = Object.fromEntries(chart.nodes.map((n) => [n.id, n]));

    // Build everything hidden first.
    const nodeEls = {};
    for (const n of chart.nodes) {
      const g = el("g", { class: `fc-node fc-${n.shape || "box"}`, transform: `translate(0 0)` }, nodeLayer);
      g.style.transformOrigin = `${n.x}px ${n.y}px`;
      const fill = el("path", { d: shapePath(n), class: "fc-fill" }, g);
      const outline = el("path", { d: shapePath(n), class: "fc-outline" }, g);
      // "Title\nsmaller line" -> two lines, the second muted
      const lines = n.label.split("\n");
      const firstY = n.y - (lines.length - 1) * 8;
      const label = lines.map((line, i) => {
        const t = el("text", { x: n.x, y: firstY + i * 16, class: i ? "fc-label fc-sub" : "fc-label",
                               "text-anchor": "middle", "dominant-baseline": "central" }, g);
        t.textContent = line;
        return t;
      });
      nodeEls[n.id] = { g, fill, outline, label };
    }
    const edgeEls = chart.edges.map((e) => {
      const a = byId[e.from], b = byId[e.to];
      const d = edgePath(a, b, e);
      const g = el("g", { class: "fc-edge" }, edgeLayer);
      const line = el("path", { d, class: "fc-line" }, g);
      const flow = el("circle", { r: 3.5, class: "fc-flow" }, g);
      flow.style.offsetPath = `path("${d.replace(/\s+/g, " ")}")`;
      let label = null;
      if (e.label) {
        const mid = line.getPointAtLength(line.getTotalLength() / 2);
        label = el("text", { x: mid.x + 8, y: mid.y - 6, class: "fc-edge-label" }, g);
        label.textContent = e.label;
      }
      return { e, line, flow, label };
    });

    if (reduced) {
      // Same picture, no motion.
      Object.values(nodeEls).forEach((n) => n.g.classList.add("fc-shown"));
      edgeEls.forEach((x) => { x.line.setAttribute("marker-end", "url(#fc-arrow)"); x.label?.classList.add("fc-shown"); });
      return;
    }

    Object.values(nodeEls).forEach((n) => prime(n.outline));
    edgeEls.forEach((x) => prime(x.line));

    // Walk the chart in the order the edges are listed: node, its edge, next node...
    const shown = new Set();
    async function showNode(id) {
      if (shown.has(id)) return;
      shown.add(id);
      const n = nodeEls[id];
      n.g.classList.add("fc-shown");            // CSS: fade + scale in
      draw(n.outline, step * 0.9);               // border draws itself
      await wait(step * 0.6);
    }
    await showNode(chart.edges[0]?.from ?? chart.nodes[0].id);
    for (const x of edgeEls) {
      await showNode(x.e.from);
      draw(x.line, step);
      await wait(step);
      x.line.setAttribute("marker-end", "url(#fc-arrow)"); // arrowhead only once the line arrives
      x.label?.classList.add("fc-shown");
      await showNode(x.e.to);
    }
    for (const n of chart.nodes) await showNode(n.id);
    // Finally, dots travel along every edge to show the flow.
    edgeEls.forEach((x, i) => {
      x.flow.style.animationDelay = `${(i % 4) * 0.35}s`;
      x.flow.classList.add("fc-running");
    });
  }

  window.drawFlowchart = drawFlowchart;
})();
