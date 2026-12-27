#!/usr/bin/env python3
"""One colour theme for a whole document, and a check of the finished page.

  doctheme list [--all]                      palettes that work in documents (all 348 with --all)
  doctheme make <number> [--to css|json|matplotlib|mermaid]
                                             the theme of a palette; every text and line colour has enough contrast
  doctheme check <file.html|file.svg> ...    render it in light and dark; find text that is hard to read, labels that
                                             leave their box or the drawing, and labels on top of each other
  doctheme check --hook                      the same as a PostToolUse hook (path from stdin, exit code 2 on a finding)

list and make need only Python. check needs Playwright with Chromium, or Google Chrome.
"""

import argparse
import json
import math
import os
import sys

with open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "palettes.json"), encoding="utf-8") as _f:
    BOOK = json.load(_f)
TEXT, GRAPHIC, APART = 4.5, 3.0, 10.0  # WCAG 1.4.3, WCAG 1.4.11, OKLab distance x 100 between two series


# --- colour -----------------------------------------------------------------------------------------------------------
def linear(hex_):
    v = [int(hex_[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]


def contrast(a, b):
    y = sorted(sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), linear(x))) for x in (a, b))
    return (y[1] + 0.05) / (y[0] + 0.05)


def oklab(rgb):
    r, g, b = rgb
    m = [
        0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
        0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
        0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b,
    ]
    x, y, z = (math.copysign(abs(c) ** (1 / 3), c) for c in m)
    return (
        0.2104542553 * x + 0.7936177850 * y - 0.0040720468 * z,
        1.9779984951 * x - 2.4285922050 * y + 0.4505937099 * z,
        0.0259040371 * x + 0.7827717662 * y - 0.8086757660 * z,
    )


def lch(hex_):
    L, a, b = oklab(linear(hex_))
    return L, math.hypot(a, b), math.atan2(b, a)


def to_hex(L, C, h):
    """The colour as hex; the chroma is lowered until the screen can show it."""
    while True:
        a, b = C * math.cos(h), C * math.sin(h)
        x = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
        y = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
        z = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        rgb = (
            4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
            -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
            -0.0041960863 * x - 0.7034186147 * y + 1.7076147010 * z,
        )
        if C <= 0 or all(-0.0005 <= c <= 1.0005 for c in rgb):
            v = [min(1, max(0, c)) for c in rgb]
            v = [12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in v]
            return "#" + "".join("%02x" % round(255 * c) for c in v)
        C = max(0, C - 0.004)


def readable(hex_, grounds, ratio, dark):
    """The colour itself, or the nearest lighter or darker one with this contrast on every ground."""
    L, C, h = lch(hex_)
    out = hex_
    while min(contrast(out, g) for g in grounds) < ratio and 0 < L < 1:
        L += 0.005 if dark else -0.005
        out = to_hex(min(1, max(0, L)), C, h)
    return out


# Machado, Oliveira and Fernandes 2009, severity 1.0
SIGHT = {
    "normal": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
}


def distance(a, b):
    """How far apart two colours look, for normal sight and for red-green colour blindness: the smallest of the three."""
    d = []
    for m in SIGHT.values():
        p, q = (oklab([sum(w * c for w, c in zip(row, linear(x))) for row in m]) for x in (a, b))
        d.append(100 * math.dist(p, q))
    return min(d)


# --- the theme --------------------------------------------------------------------------------------------------------
def theme(number):
    colours = [BOOK["colors"][n] for n in BOOK["palettes"][str(number)]]
    first = max(colours, key=lambda c: lch(c)[1])  # the strongest colour is the accent and series 1
    colours = [first] + [c for c in colours if c != first]
    hue = lch(first)[2]
    out = {}
    for mode, dark in (("light", False), ("dark", True)):
        t = {
            "paper": to_hex(0.19 if dark else 0.982, 0.008, hue),
            "surface": to_hex(0.24 if dark else 0.955, 0.012, hue),
            "ink": to_hex(0.94 if dark else 0.23, 0.012, hue),
            "line": to_hex(0.36 if dark else 0.87, 0.015, hue),
        }
        ground = (t["paper"], t["surface"])
        t["muted"] = readable(to_hex(0.55, 0.02, hue), ground, TEXT + 0.5, dark)
        t["edge"] = readable(to_hex(0.55, 0.03, hue), ground, GRAPHIC + 0.2, dark)
        t["accent"] = readable(first, ground, TEXT + 0.1, dark)
        t["on-accent"] = max((t["paper"], t["ink"]), key=lambda c: contrast(c, t["accent"]))
        for i, c in enumerate(colours, 1):
            _, C, h = lch(c)
            t["s%d" % i] = readable(c, ground, GRAPHIC + 0.1, dark)
            t["f%d" % i] = to_hex(0.33 if dark else 0.92, min(C, 0.05), h)
        out[mode] = t
    return out


def failures(t):
    """What a theme breaks: (pair, ratio, needed). Empty for every palette of the book (see the tests)."""
    n = [k[1:] for k in t if k[0] == "s" and k[1:].isdigit()]
    need = [(a, b, TEXT) for a in ("ink", "muted", "accent") for b in ("paper", "surface")]
    need += [("on-accent", "accent", TEXT)] + [("ink", "f" + i, TEXT) for i in n]
    need += [(a, b, GRAPHIC) for a in ["edge"] + ["s" + i for i in n] for b in ("paper", "surface")]
    return [(a + " on " + b, round(contrast(t[a], t[b]), 2), r) for a, b, r in need if contrast(t[a], t[b]) < r]


def series(t):
    return [t[k] for k in sorted(t) if k[0] == "s" and k[1:].isdigit()]


def closest(t):
    s = series(t)
    return min(distance(a, b) for i, a in enumerate(s) for b in s[:i])


def shift(number):
    """How far the series had to move from the printed colours, light mode: 0 is unchanged."""
    book = [BOOK["colors"][n] for n in BOOK["palettes"][str(number)]]
    now = series(theme(number)["light"])
    return sum(min(100 * math.dist(oklab(linear(b)), oklab(linear(s))) for s in now) for b in book) / len(book)


def good(number):
    """For charts and diagrams: the series stay apart in both modes, also for red-green colour blindness."""
    return min(closest(m) for m in theme(number).values()) >= APART


def show(number):
    return "%4s  %s" % (number, ", ".join(BOOK["palettes"][str(number)]))


def export(number, kind):
    t = theme(number)
    light = t["light"]
    if kind == "json":  # Word, PowerPoint and Excel want the hex without '#': strip it
        return json.dumps({"palette": int(number), "names": BOOK["palettes"][str(number)], **t}, indent=1)
    if kind == "matplotlib":
        rc = {
            "figure.facecolor": light["paper"],
            "axes.facecolor": light["paper"],
            "savefig.facecolor": light["paper"],
            "text.color": light["ink"],
            "axes.labelcolor": light["ink"],
            "axes.titlecolor": light["ink"],
            "xtick.color": light["muted"],
            "ytick.color": light["muted"],
            "axes.edgecolor": light["edge"],
            "grid.color": light["line"],
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
        return (
            "import matplotlib as mpl\nfrom cycler import cycler\n\nmpl.rcParams.update(%s)\n"
            "mpl.rcParams['axes.prop_cycle'] = cycler(color=%r)" % (json.dumps(rc, indent=4), series(light))
        )
    if kind == "mermaid":
        v = {
            "background": light["paper"],
            "primaryColor": light["f1"],
            "primaryBorderColor": light["s1"],
            "primaryTextColor": light["ink"],
            "secondaryColor": light["f2"],
            "secondaryBorderColor": light["s2"],
            "tertiaryColor": light["surface"],
            "tertiaryBorderColor": light["edge"],
            "lineColor": light["edge"],
            "textColor": light["ink"],
            "edgeLabelBackground": light["paper"],
        }
        return json.dumps({"theme": "base", "themeVariables": v}, indent=1)
    block = lambda m: " ".join("--%s: %s;" % x for x in t[m].items())  # noqa: E731
    return (
        "/* palette %s: %s */\n:root { color-scheme: light dark; %s }\n"
        "@media (prefers-color-scheme: dark) { :root { %s } }"
        % (number, ", ".join(BOOK["palettes"][str(number)]), block("light"), block("dark"))
    )


# --- the check --------------------------------------------------------------------------------------------------------
JS = r"""() => {
  const nobody = document.createElement('i');
  const rgba = s => { const m = (s || '').match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[\s,\/]+/).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const lum = c => { const v = c.slice(0, 3).map(x => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const ratio = (a, b) => { const y = [lum(a), lum(b)].sort((p, q) => q - p); return (y[0] + 0.05) / (y[1] + 0.05); };
  const shapes = 'rect,circle,ellipse,polygon,path';
  const alpha = e => { let o = 1; for (; e && e.nodeType === 1; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  // the colour behind a point, without the text itself; null when a picture or a gradient is there
  const ground = (x, y, self) => {
    const layers = []; let stack = document.elementsFromPoint(x, y);
    // a point that is scrolled away or covered: the parents of the text give its background
    if (self !== nobody && !stack.some(e => e === self || self.contains(e) || e.contains(self) && e !== document.documentElement && e !== document.body)) {
      stack = []; for (let e = self; e; e = e.parentElement) stack.push(e); }
    for (const e of stack) {
      if (e.closest('text') || (e !== self && self.contains(e))) continue;
      const cs = getComputedStyle(e);
      if (/^(img|canvas|video|image|iframe)$/i.test(e.tagName) || cs.backgroundImage !== 'none') return null;
      const svg = e instanceof SVGElement && e.tagName !== 'svg';
      if (svg && cs.fill.startsWith('url')) return null;
      const c = rgba(svg ? cs.fill : cs.backgroundColor);
      if (!c || !c[3]) continue;
      c[3] *= alpha(e) * (svg ? +cs.fillOpacity : 1); layers.push(c);
      if (c[3] > 0.99) break;
    }
    const dark = matchMedia('(prefers-color-scheme: dark)').matches && /dark/.test(getComputedStyle(document.documentElement).colorScheme);
    return layers.reverse().reduce((b, c) => over(c, b), dark ? [18, 18, 18, 1] : [255, 255, 255, 1]);
  };
  // a rectangle the reader can see: it has a border, or another colour than what is beside it
  const drawn = (r, q) => { const cs = getComputedStyle(r), c = rgba(cs.fill), line = rgba(cs.stroke);
    if (line && line[3] > 0.05 && parseFloat(cs.strokeWidth)) return true;
    if (cs.fill.startsWith('url')) return true;
    if (!c || c[3] * cs.fillOpacity < 0.05) return false;
    const y = q.top + q.height / 2, a = ground(q.left - 2, y, nobody), b = ground(q.left + 2, y, nobody);
    return !a || !b || Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) > 6; };
  const seen = e => { const cs = getComputedStyle(e); return cs.visibility === 'visible' && cs.display !== 'none' && alpha(e) > 0.05; };
  const cut = s => s.replace(/\s+/g, ' ').trim().slice(0, 50);
  const found = []; let texts = 0, skipped = 0;
  const contrast = (e, box, label, fill) => {
    const cs = getComputedStyle(e), px = parseFloat(cs.fontSize) * (e.closest('svg') && e.getScreenCTM ? e.getScreenCTM().a : 1);
    const need = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700) ? 3 : 4.5, c = rgba(fill);
    if (!c) { skipped++; return; }
    c[3] *= alpha(e); let low = 99;
    for (const f of [0.1, 0.5, 0.9]) {
      const g = ground(box.left + box.width * f, box.top + box.height / 2, e);
      if (!g) { skipped++; return; }
      low = Math.min(low, ratio(over(c, g), g));
    }
    texts++;
    if (low < need - 0.005) found.push(['contrast', label, low.toFixed(2) + ' : 1, needs ' + need]);
  };
  const walk = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) {
    const e = n.parentElement;
    if (!n.data.trim() || !e || e.closest('svg,script,style,noscript,option') || !seen(e)) continue;
    const r = document.createRange(); r.selectNodeContents(n); const box = r.getClientRects()[0];
    if (box && box.width > 1 && box.height > 1) contrast(e, box, cut(n.data), getComputedStyle(e).color);
  }
  for (const svg of document.querySelectorAll('svg')) {
    if (svg.parentElement && svg.parentElement.closest('svg')) continue;
    const S = svg.getBoundingClientRect(), labels = [];
    for (const t of svg.querySelectorAll('text')) {
      if (!t.textContent.trim() || !seen(t) || t.closest('defs')) continue;
      const b = t.getBoundingClientRect(), label = cut(t.textContent);
      if (b.width < 1) continue;
      const spans = [...t.querySelectorAll('tspan')].filter(s => s.textContent.trim() && s.getBoundingClientRect().width > 1);
      for (const s of spans.length ? spans : [t]) contrast(s, s.getBoundingClientRect(), cut(s.textContent), getComputedStyle(s).fill);
      const out = Math.max(S.left - b.left, b.right - S.right, S.top - b.top, b.bottom - S.bottom);
      if (out > 3) found.push(['outside', label, Math.round(out) + ' px outside the drawing']);
      const m = t.getScreenCTM(); if (Math.abs(m.b) > 0.01) continue;   // turned text: only contrast and the edge
      // the smallest box that holds the middle of the label
      const x = b.left + b.width / 2, y = b.top + b.height / 2, around = []; let home = null;
      for (const r of svg.querySelectorAll('rect')) {
        const q = r.getBoundingClientRect();
        if (q.width < 40 || q.height < 12 || !seen(r) || r.closest('defs')) continue;
        if (q.left < x && q.right > x && q.top < y && q.bottom > y) {
          if (!drawn(r, q)) continue;
          around.push(q); if (!home || q.width * q.height < home.width * home.height) home = q; }
      }
      // a bar on its track: the label belongs to the wider one of the same height
      for (const q of around) if (Math.abs(q.top - home.top) < 2 && Math.abs(q.height - home.height) < 2 && q.width > home.width) home = q;
      if (home && home.height > b.height * 0.9) { const o = Math.max(home.left - b.left, b.right - home.right);
        if (o > 2) found.push(['box', label, Math.round(o) + ' px wider than its box']); }
      labels.push([b, label]);
    }
    labels.forEach(([a, x], i) => labels.slice(0, i).forEach(([b, y]) => {
      const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (x !== y && w > 3 && h > 0.35 * Math.min(a.height, b.height)) found.push(['overlap', x, 'on top of "' + y + '"']);
    }));
  }
  return { found, texts, skipped };
}"""


def check(paths, width):
    from playwright.sync_api import Error, sync_playwright

    rows = []
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Error:
            browser = p.chromium.launch(channel="chrome")
        for path in paths:
            for mode in ("light", "dark"):
                page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=mode)
                page.route("**/*", lambda r: r.continue_() if r.request.url[:5] in ("file:", "data:") else r.abort())
                page.goto("file://" + os.path.abspath(path))
                page.add_style_tag(
                    content="*{transition:none!important;animation:none!important;pointer-events:auto!important}"
                ) if not path.endswith(".svg") else None
                high = page.evaluate("Math.max(document.documentElement.scrollHeight || 0, 900)")
                page.set_viewport_size({"width": width, "height": min(int(high), 30000)})  # a point must be on screen
                r = page.evaluate(JS)
                rows.append((path, mode, r))
                page.close()
        browser.close()
    return rows


def report(rows):
    bad = 0
    for path, mode, r in rows:
        bad += len(r["found"])
        print(
            "%s, %s: %d finding%s in %d texts%s"
            % (
                os.path.basename(path),
                mode,
                len(r["found"]),
                "" if len(r["found"]) == 1 else "s",
                r["texts"],
                ", %d on a picture or gradient not checked" % r["skipped"] if r["skipped"] else "",
            )
        )
        for kind, label, why in r["found"][:40]:
            print('  %-8s "%s": %s' % (kind, label, why))
    return bad


def main():
    p = argparse.ArgumentParser(prog="doctheme", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("list")
    a.add_argument("--all", action="store_true")
    a = s.add_parser("make")
    a.add_argument("number")
    a.add_argument("--to", choices=("css", "json", "matplotlib", "mermaid"), default="css")
    a = s.add_parser("check")
    a.add_argument("files", nargs="*")
    a.add_argument("--hook", action="store_true")
    a.add_argument("--width", type=int, default=1200)
    o = p.parse_args()
    if o.cmd == "list":
        if o.all:
            print("\n".join(show(n) for n in BOOK["palettes"]))
            return
        best = sorted((n for n in BOOK["palettes"] if len(BOOK["palettes"][n]) > 2 and good(n)), key=shift)
        print("Series stay apart also for red-green colour blindness; the closest to the printed colours first:")
        print("\n".join(show(n) for n in best[:12]))
    elif o.cmd == "make":
        if o.number not in BOOK["palettes"]:
            sys.exit("doctheme: no palette %s, the book has 1 to 348" % o.number)
        print(export(o.number, o.to))
        if not good(o.number):
            print("doctheme: some series of palette %s look alike; label them directly" % o.number, file=sys.stderr)
    else:
        if o.hook:
            path = (json.load(sys.stdin).get("tool_input") or {}).get("file_path") or ""
            if not path.endswith((".html", ".svg")) or not os.path.exists(path):
                return
            sys.stdout = sys.stderr  # Claude reads stderr of a hook that exits with 2
            sys.exit(2 if report(check([path], o.width)) else 0)
        if not o.files:
            sys.exit("doctheme: name a file")
        sys.exit(1 if report(check(o.files, o.width)) else 0)


if __name__ == "__main__":
    main()
