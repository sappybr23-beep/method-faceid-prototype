#!/usr/bin/env python3
"""Build a standalone index.html from src.dc.html (the Claude canvas artboard).

The canvas format uses {{holes}}, <sc-if>, <sc-for>, onClick="{{fn}}" and a
DCLogic class. A ~70-line runtime below interprets the same markup in any
browser, so the prototype works as a plain static page (GitHub Pages).
"""
import re, pathlib

root = pathlib.Path(__file__).parent
src = (root / "src.dc.html").read_text(encoding="utf-8")

helmet = re.search(r"<helmet>(.*?)</helmet>", src, re.S).group(1)
body = re.search(r"<x-dc>(.*?)</x-dc>", src, re.S).group(1)
body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S)
logic = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', src, re.S).group(1)

RUNTIME = r"""
class DCLogic {
  constructor(props) { this.props = props || {}; this.state = {}; }
  setState(p) {
    Object.assign(this.state, typeof p === 'function' ? p(this.state) : p);
    if (!this.__q) { this.__q = true; Promise.resolve().then(() => { this.__q = false; this.__render(); }); }
  }
  forceUpdate() { this.__render(); }
}
(function () {
  const HOLE = /\{\{\s*([^}]+?)\s*\}\}/g;
  const WHOLE = /^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/;
  function get(path, scope) {
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (/^-?\d+(\.\d+)?$/.test(path)) return Number(path);
    let v = scope;
    for (const k of path.split('.')) { if (v == null) return undefined; v = v[k]; }
    return v;
  }
  function proc(node, scope, out) {
    if (node.nodeType === 3) {
      out.push(document.createTextNode(node.nodeValue.replace(HOLE, (_, p) => { const v = get(p, scope); return v == null ? '' : String(v); })));
      return;
    }
    if (node.nodeType !== 1) return;
    const tag = node.localName;
    if (tag === 'sc-if') {
      const m = WHOLE.exec(node.getAttribute('value') || '');
      if (m && get(m[1], scope)) node.childNodes.forEach((c) => proc(c, scope, out));
      return;
    }
    if (tag === 'sc-for') {
      const m = WHOLE.exec(node.getAttribute('list') || '');
      const list = (m && get(m[1], scope)) || [];
      const as = node.getAttribute('as') || 'item';
      list.forEach((item, i) => {
        const s = Object.create(scope); s[as] = item; s.$index = i;
        node.childNodes.forEach((c) => proc(c, s, out));
      });
      return;
    }
    const el = node.cloneNode(false);
    for (const a of Array.from(el.attributes)) {
      if (a.name.startsWith('hint-')) { el.removeAttribute(a.name); continue; }
      const m = WHOLE.exec(a.value);
      if (/^on[a-z]+$/i.test(a.name)) {
        el.removeAttribute(a.name);
        const fn = m && get(m[1], scope);
        if (typeof fn === 'function') el.addEventListener(a.name.slice(2).toLowerCase(), fn);
        continue;
      }
      if (m) { const v = get(m[1], scope); el.setAttribute(a.name, v == null ? '' : String(v)); }
      else if (a.value.indexOf('{{') >= 0) el.setAttribute(a.name, a.value.replace(HOLE, (_, p) => { const v = get(p, scope); return v == null ? '' : String(v); }));
    }
    const kids = node.localName === 'template' ? node.content.childNodes : node.childNodes;
    kids.forEach((c) => { const sub = []; proc(c, scope, sub); sub.forEach((n) => el.appendChild(n)); });
    out.push(el);
  }
  const tpl = document.getElementById('tpl').content;
  const mount = document.getElementById('app');
  const comp = new Component({});
  comp.__render = function () {
    const vals = comp.renderVals();
    const out = [];
    tpl.childNodes.forEach((c) => proc(c, vals, out));
    mount.replaceChildren(...out);
  };
  comp.__render();
  if (comp.componentDidMount) comp.componentDidMount();
  function fit() {
    const k = Math.min(window.innerWidth / 1280, window.innerHeight / 940, 1.25);
    mount.style.transform = 'scale(' + k + ')';
    mount.style.left = Math.max(0, (window.innerWidth - 1280 * k) / 2) + 'px';
    mount.style.top = Math.max(0, (window.innerHeight - 940 * k) / 2) + 'px';
  }
  window.addEventListener('resize', fit); fit();
})();
"""

html = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Метод — прототип входа по биометрии</title>
{helmet.strip()}
<style>
html,body{{height:100%;overflow:hidden;background:#e9e9ee}}
#app{{position:absolute;width:1280px;height:940px;transform-origin:0 0}}
</style>
</head>
<body>
<div id="app"></div>
<template id="tpl">{body}</template>
<script>
{RUNTIME.split("(function () {",1)[0]}
{logic.strip()}
(function () {{{RUNTIME.split("(function () {",1)[1]}
</script>
</body>
</html>
"""
(root / "index.html").write_text(html, encoding="utf-8")
print("index.html", len(html))
