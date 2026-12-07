#!/usr/bin/env python3
"""Génère les visuels SVG du profil GitHub dans assets/.

    python tools/build_assets.py            # tout
    python tools/build_assets.py signal     # seulement l'activité GitHub (utilisé par l'Action)

Le texte est converti en tracés (glyphes Space Grotesk et JetBrains Mono, licence OFL,
dans tools/fonts) : le rendu est identique sur tous les écrans, sans police à charger.
"""
import datetime as dt
import json
import math
import os
import random
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = Path(__file__).resolve().parent / "fonts"
USER = "ernestjesutinafaton-maker"

C = dict(
    bg="#000000", panel="#0a0a0a", line="#232323", ink="#fafafa", muted="#a3a3a3",
    dim="#666666", cyan="#ffffff", blue="#4d8dff", teal="#00e5ff", amber="#ffb800",
    coral="#ff2d3d", lime="#b8ff00", green="#2cff7a", grey="#c8c8c8", pink="#ff4fd8",
)
HOT = C["coral"]  # la couleur « signature » : rouge très lumineux

BASE_CSS = (
    "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.2}}"
    "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
    "@keyframes flick{0%,100%{opacity:.25}50%{opacity:1}}"
    "@keyframes glow{0%,100%{opacity:0}50%{opacity:.9}}"
    "@keyframes dash{to{stroke-dashoffset:-40}}"
    ".pulse{animation:pulse 2.2s ease-in-out infinite}"
    ".blink{animation:blink 1.1s infinite}"
    ".flick{animation:flick 3.2s ease-in-out infinite}"
    ".dash{animation:dash 2.4s linear infinite}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


# --------------------------------------------------------------------------- texte

class Font:
    _cache = {}
    FILES = {"sg": "SpaceGrotesk.ttf", "jb": "JetBrainsMono.ttf", "bn": "BebasNeue.ttf", "st": "ShareTechMono.ttf"}

    def __init__(self, family, wght):
        tt = TTFont(FONTS / self.FILES[family])
        self.tt = instancer.instantiateVariableFont(tt, {"wght": wght}) if "fvar" in tt else tt
        self.gs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self.upm = self.tt["head"].unitsPerEm
        self.key = f"{family}{wght}"
        self.paths = {}

    @classmethod
    def get(cls, family, wght):
        if (family, wght) not in cls._cache:
            cls._cache[(family, wght)] = Font(family, wght)
        return cls._cache[(family, wght)]

    def gname(self, ch):
        g = self.cmap.get(ord(ch))
        if g is None:
            print(f"  glyphe absent {ch!r} ({self.key})", file=sys.stderr)
            g = self.cmap[ord("?")]
        return g

    def adv(self, ch):
        return self.hmtx[self.gname(ch)][0]

    def path(self, g):
        if g not in self.paths:
            pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.0f}")
            self.gs[g].draw(pen)
            self.paths[g] = pen.getCommands()
        return self.paths[g]

    def width(self, s, size, ls=0):
        return sum(self.adv(c) for c in s) * size / self.upm + ls * max(len(s) - 1, 0)


def tw(s, size=16, font="sg", wght=400, ls=0):
    """Largeur d'un texte en pixels."""
    return Font.get(font, wght).width(s, size, ls)


GLOW_DEFS = (
    '<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2.5" result="b"/>'
    '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    '<filter id="glow2" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="7" result="b"/>'
    '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
)


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.defs, self.body, self.css, self.glyphs = [GLOW_DEFS], [], [], {}

    def add(self, *parts):
        self.body.extend(parts)

    def text(self, x, y, s, size=16, font="sg", wght=400, fill=None, anchor="start",
             ls=0, attrs="", ret=False):
        f = Font.get(font, wght)
        w = f.width(s, size, ls)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        k = size / f.upm
        uses, cx = [], 0.0
        for ch in s:
            g = f.gname(ch)
            if not ch.isspace():
                gid = re.sub(r"[^A-Za-z0-9_-]", "_", f"{f.key}-{g}")
                if gid not in self.glyphs:
                    self.glyphs[gid] = f.path(g)
                if self.glyphs[gid]:
                    uses.append(f'<use href="#{gid}" x="{cx:.0f}"/>')
            cx += f.adv(ch) + ls / k
        fill_attr = f' fill="{fill}"' if fill else ""
        markup = (f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})"'
                  f'{fill_attr} {attrs}>{"".join(uses)}</g>')
        if ret:
            return markup
        self.add(markup)
        return w

    def save(self, name):
        glyphs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.items())
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">'
            f"<title>{escape(self.title)}</title><style>{BASE_CSS}{''.join(self.css)}</style>"
            f"<defs>{glyphs}{''.join(self.defs)}</defs>{''.join(self.body)}</svg>\n"
        )
        out = ASSETS / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(svg, encoding="utf-8")
        print(f"  {name:<28} {len(svg) / 1024:6.1f} Ko")


# --------------------------------------------------------------------------- briques

def frame(s, x, y, w, h, r=18, glow=None):
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{C["panel"]}"/>')
    if glow:
        gid = f"fg{len(s.defs)}"
        s.defs.append(
            f'<radialGradient id="{gid}" cx="{glow[0]}" cy="{glow[1]}" r="{glow[2]}">'
            f'<stop offset="0" stop-color="{glow[3]}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{glow[3]}" stop-opacity="0"/></radialGradient>')
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#{gid})"/>')
    s.add(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{r}" '
          f'fill="none" stroke="{C["line"]}"/>')


def pill(s, x, y, label, color, anchor="start", pulse=True):
    w = 34 + tw(label, 12, "jb", 700, 1.5)
    if anchor == "end":
        x -= w
    s.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="26" rx="13" fill="{color}" '
          f'fill-opacity=".1" stroke="{color}" stroke-opacity=".45"/>')
    s.add(f'<circle cx="{x + 15}" cy="{y + 13}" r="4" fill="{color}"'
          f' filter="url(#glow)"{" class=\"pulse\"" if pulse else ""}/>')
    s.text(x + 26, y + 17.5, label, 12, "jb", 700, color, ls=1.5)
    return w


def grad(s, gid, stops, x2=1, y2=0, units=""):
    st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    s.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}"{units}>{st}</linearGradient>')


def molecule(s, cx, cy, seed, color, scale=1.0):
    """Petite molécule décorative (atomes reliés)."""
    rnd = random.Random(seed)
    pts = [(cx, cy)]
    for _ in range(3):
        a = rnd.uniform(0, 2 * math.pi)
        bx, by = pts[rnd.randrange(len(pts))]
        pts.append((bx + math.cos(a) * 18 * scale, by + math.sin(a) * 18 * scale))
    for i in range(1, len(pts)):
        px, py = min(pts[:i], key=lambda p: math.dist(p, pts[i]))
        s.add(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{pts[i][0]:.1f}" y2="{pts[i][1]:.1f}" '
              f'stroke="{color}" stroke-opacity=".45" stroke-width="1.5"/>')
    for i, (px, py) in enumerate(pts):
        s.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{4.5 if i == 0 else 3}" fill="{C["panel"]}" '
              f'stroke="{color}" stroke-width="1.5"/>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="2" fill="{color}" class="pulse"/>')


# --------------------------------------------------------------------------- bannière

def banner():
    W, H = 1200, 480
    s = Svg(W, H, "Ernest Afaton, développeur web, mobile et systèmes, passionné de science et d'IA")
    s.defs.append('<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
                  f'<circle cx="2" cy="2" r="1" fill="{C["line"]}"/></pattern>')
    s.defs.append(f'<radialGradient id="halo" cx="880" cy="240" r="420" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="0" stop-color="{HOT}" stop-opacity=".16"/>'
                  f'<stop offset=".5" stop-color="#ffffff" stop-opacity=".035"/>'
                  f'<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>')
    grad(s, "nameg", [(0, "#ffffff"), (1, "#6e6e6e")])
    s.add(f'<rect width="{W}" height="{H}" rx="22" fill="{C["bg"]}"/>',
          f'<rect width="{W}" height="{H}" rx="22" fill="url(#dots)" opacity=".7"/>',
          f'<rect width="{W}" height="{H}" rx="22" fill="url(#halo)"/>',
          f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="none" stroke="{C["line"]}"/>')

    # graduations, comme sur un graphique scientifique
    for x in range(60, W - 59, 20):
        big = x % 100 == 0
        for y0, d in ((0, 1), (H, -1)):
            s.add(f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y0 + d * (10 if big else 5)}" '
                  f'stroke="{C["dim"]}" stroke-opacity="{.7 if big else .35}"/>')
    s.text(60, 44, "ERNEST.LAB", 13, "jb", 700, C["ink"], ls=3)
    s.text(60 + tw("ERNEST.LAB", 13, "jb", 700, 3) + 10, 44, "/ profil", 13, "jb", 400, C["dim"])
    s.text(W - 60, 44, "45.76°N · 4.84°E · LYON", 12, "jb", 400, C["dim"], "end", ls=1)

    # bloc texte
    s.text(60, 132, "DÉVELOPPEUR · SCIENCE · IA", 14, "jb", 700, HOT, ls=3, attrs='filter="url(#glow)"')
    s.text(56, 226, "Ernest", 100, "sg", 700, C["ink"], ls=-2)
    s.defs.append('<mask id="mname">' + s.text(56, 322, "Afaton", 100, "sg", 700, "#fff", ls=-2, ret=True) + "</mask>")
    s.add('<rect x="40" y="230" width="420" height="110" fill="url(#nameg)" mask="url(#mname)"/>')
    s.text(60, 372, "Développeur web, mobile & systèmes", 23, "sg", 400, C["ink"])
    s.text(60, 402, "Bachelor Informatique B2 · EPSI Lyon · BTS SIO SLAM 2027", 14, "jb", 400, C["muted"])
    pill(s, 60, 424, "DISPONIBLE · STAGE DE 4 À 5 SEMAINES", C["green"])

    # orbites (atome) derrière le réseau
    cx, cy = 870, 240
    for i, (rx, ry, rot, dur) in enumerate(((300, 86, -14, 9), (250, 118, 24, 12))):
        orbit = f"M{cx - rx},{cy} a{rx},{ry} 0 1,0 {2 * rx},0 a{rx},{ry} 0 1,0 {-2 * rx},0"
        s.add(f'<g transform="rotate({rot} {cx} {cy})">'
              f'<path d="{orbit}" fill="none" stroke="#ffffff" stroke-opacity=".18" stroke-dasharray="2 7"/>'
              f'<circle r="7" fill="{HOT}" fill-opacity=".35" filter="url(#glow)"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{orbit}"/></circle>'
              f'<circle r="3" fill="{HOT}" filter="url(#glow)"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{orbit}"/></circle></g>')

    # réseau de neurones
    xs, counts, gap = [700, 810, 920, 1030], [4, 5, 5, 3], 60
    layers = [[(x, cy + (j - (n - 1) / 2) * gap) for j in range(n)] for x, n in zip(xs, counts)]
    for a, b in zip(layers, layers[1:]):
        for p in a:
            for q in b:
                s.add(f'<line x1="{p[0]}" y1="{p[1]:.0f}" x2="{q[0]}" y2="{q[1]:.0f}" '
                      f'stroke="#ffffff" stroke-opacity=".08"/>')
    rnd = random.Random(7)
    for i in range(7):
        pts = [layer[rnd.randrange(len(layer))] for layer in layers]
        d = "M" + " L".join(f"{x},{y:.0f}" for x, y in pts)
        s.add(f'<path d="{d}" fill="none" stroke="#ffffff" stroke-opacity=".3" stroke-width="1.2"/>')
        s.add(f'<g filter="url(#glow)"><circle r="7" fill="{HOT}" fill-opacity=".4"/><circle r="2.8" fill="{HOT}"/>'
              f'<animateMotion dur="3.2s" begin="-{i * .46:.2f}s" repeatCount="indefinite" path="{d}"/></g>')
    for li, layer in enumerate(layers):
        for j, (x, y) in enumerate(layer):
            s.add(f'<circle cx="{x}" cy="{y:.0f}" r="10" fill="{C["bg"]}" stroke="#ffffff" stroke-opacity=".75" stroke-width="1.5"/>'
                  f'<circle cx="{x}" cy="{y:.0f}" r="4" fill="#ffffff" class="flick" '
                  f'style="animation-delay:{(li * 0.55 + j * 0.37) % 3.2:.2f}s"/>')
    for (x, y), label in zip(layers[0], ("curiosité", "rigueur", "café", "science")):
        s.text(x - 22, y + 4.5, label, 13, "jb", 400, C["muted"], "end")
    for k, ((x, y), label) in enumerate(zip(layers[-1], ("web · mobile", "systèmes", "IA"))):
        s.text(x + 22, y - 3, label, 13, "jb", 700, C["ink"])
        width = (88, 70, 104)[k]
        s.add(f'<rect x="{x + 22}" y="{y + 5:.0f}" width="{width}" height="4" rx="2" fill="{C["line"]}"/>'
              f'<rect x="{x + 22}" y="{y + 5:.0f}" width="0" height="4" rx="2" fill="url(#nameg)">'
              f'<animate attributeName="width" values="0;{width};{width}" keyTimes="0;.4;1" dur="4s" '
              f'begin="{k * .3}s" repeatCount="indefinite"/></rect>')
    s.text(860, 430, "y = σ(Wx + b)", 15, "jb", 400, HOT, "middle", attrs='filter="url(#glow)"')
    s.text(W - 60, 458, "fig. 1 — réseau de neurones, 4 couches", 11, "jb", 400, C["dim"], "end")
    s.save("banner.svg")


# --------------------------------------------------------------------------- boutons

def buttons():
    data = [
        ("portfolio", "Portfolio", "site · blog · jeu 3D", "globe"),
        ("linkedin", "LinkedIn", "in/ernest-afaton", "in"),
        ("email", "E-mail", "écrire un message", "mail"),
        ("cv", "CV", "PDF · une page", "doc"),
    ]
    for key, label, sub, icon in data:
        W = max(232, int(86 + max(tw(label, 19, "sg", 700), tw(sub, 12, "jb")) + 40))
        H = 60
        s = Svg(W, H, f"{label} : {sub}")
        s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="{C["panel"]}" stroke="{C["line"]}"/>',
              f'<rect x="10" y="10" width="40" height="40" rx="10" fill="{C["cyan"]}" fill-opacity=".1" '
              f'stroke="{C["cyan"]}" stroke-opacity=".35"/>')
        st = f'fill="none" stroke="{C["cyan"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
        if icon == "globe":
            s.add(f'<circle cx="30" cy="30" r="10" {st}/><ellipse cx="30" cy="30" rx="4.5" ry="10" {st}/>'
                  f'<line x1="20" y1="30" x2="40" y2="30" {st}/>')
        elif icon == "in":
            s.text(30, 36.5, "in", 19, "sg", 700, C["cyan"], "middle")
        elif icon == "mail":
            s.add(f'<rect x="19" y="22" width="22" height="16" rx="2.5" {st}/><path d="M20 24 L30 31 L40 24" {st}/>')
        else:
            s.add(f'<path d="M23 19 h10 l6 6 v16 h-16 z M33 19 v6 h6" {st}/>'
                  f'<line x1="27" y1="30" x2="35" y2="30" {st}/><line x1="27" y1="35" x2="33" y2="35" {st}/>')
        s.text(64, 28, label, 19, "sg", 700, C["ink"])
        s.text(64, 46, sub, 12, "jb", 400, C["muted"])
        s.text(W - 18, 36, "↗", 18, "jb", 400, C["ink"], "end")
        s.save(f"btn-{key}.svg")


# --------------------------------------------------------------------------- stage recherché

def stage():
    W, H = 1200, 300
    s = Svg(W, H, "Stage recherché : 4 à 5 semaines, en développement ou en systèmes et réseaux, à Lyon. "
                  "Contact : ernestjesutinafaton@gmail.com")
    frame(s, 0, 0, W, H, 20, ("85%", "50%", "45%", C["green"]))
    s.text(40, 46, "PROTOCOLE · STAGE RECHERCHÉ", 13, "jb", 700, C["cyan"], ls=3)
    s.text(40, 112, "Stage de 4 à 5 semaines", 50, "sg", 700, C["ink"], ls=-1)
    s.text(40, 150, "en développement ou en systèmes & réseaux", 22, "sg", 400, C["muted"])
    fields = [("DURÉE", "4 à 5 semaines"), ("DOMAINE", "Dev · Systèmes & réseaux"),
              ("LIEU", "Lyon"), ("CONTACT", "ernestjesutinafaton@gmail.com")]
    for i, (k, v) in enumerate(fields):
        x, y = 40 + (i % 2) * 330, 200 + (i // 2) * 58
        s.add(f'<line x1="{x}" y1="{y - 18}" x2="{x + 300}" y2="{y - 18}" stroke="{C["line"]}"/>')
        s.text(x, y, k, 11, "jb", 700, C["dim"], ls=2)
        s.text(x, y + 24, v, 18, "sg", 500, C["cyan"] if k == "CONTACT" else C["ink"])

    # oscilloscope : le signal « disponible »
    ox, oy, ow, oh = 760, 40, 400, 220
    s.add(f'<rect x="{ox}" y="{oy}" width="{ow}" height="{oh}" rx="12" fill="{C["bg"]}" stroke="{C["line"]}"/>')
    for gx in range(ox + 40, ox + ow, 40):
        s.add(f'<line x1="{gx}" y1="{oy}" x2="{gx}" y2="{oy + oh}" stroke="{C["line"]}" stroke-opacity=".6"/>')
    for gy in range(oy + 40, oy + oh, 40):
        s.add(f'<line x1="{ox}" y1="{gy}" x2="{ox + ow}" y2="{gy}" stroke="{C["line"]}" stroke-opacity=".6"/>')
    s.defs.append(f'<clipPath id="osc"><rect x="{ox}" y="{oy}" width="{ow}" height="{oh}" rx="12"/></clipPath>')
    mid, per = oy + oh / 2 + 10, 100
    pts = []
    for i in range(0, 2 * ow + per + 1, 4):
        t = i / per * 2 * math.pi
        pts.append(f"{ox - per + i},{mid - 46 * math.sin(t) * (0.75 + 0.25 * math.sin(t / 3)):.1f}")
    wave = "M" + " L".join(pts)
    s.add(f'<g clip-path="url(#osc)"><g><path d="{wave}" fill="none" stroke="{C["green"]}" stroke-opacity=".25" stroke-width="7"/>'
          f'<path d="{wave}" fill="none" stroke="{C["green"]}" stroke-width="2"/>'
          f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{-per * 3} 0" dur="3s" repeatCount="indefinite"/></g></g>')
    s.text(ox + 18, oy + 30, "CH1 · DISPONIBILITÉ", 11, "jb", 700, C["green"], ls=1.5)
    s.text(ox + ow - 18, oy + 30, "100 %", 11, "jb", 700, C["green"], "end", ls=1.5)
    pill(s, ox + 18, oy + oh - 42, "SIGNAL STABLE · DÈS MAINTENANT", C["green"])
    s.save("stage.svg")


# --------------------------------------------------------------------------- titres

def title(key, num, label):
    W, H = 1200, 76
    s = Svg(W, H, label)
    frame(s, 0, 0, W, H, 16)
    grad(s, "bar", [(0, "#ffffff"), (1, HOT)], 0, 1)
    s.add('<rect x="24" y="22" width="4" height="32" rx="2" fill="url(#bar)"/>')
    s.text(44, 47, num, 14, "jb", 700, HOT, attrs='filter="url(#glow)"')
    end = 84 + s.text(84, 48, label.upper(), 26, "sg", 700, C["ink"], ls=2)
    x0, x1 = end + 40, W - 120
    rnd = random.Random(key)
    grad(s, "spec", [(0, "#4a4a4a"), (.6, "#ffffff"), (1, HOT)])
    bars = []
    for i, x in enumerate(range(int(x0), x1, 6)):
        env = math.sin(math.pi * (x - x0) / (x1 - x0)) ** .6
        h = 3 + 26 * env * rnd.random()
        bars.append(f'<rect x="{x}" y="{38 - h / 2:.1f}" width="3" height="{h:.1f}" rx="1.5"/>')
    s.add(f'<g fill="url(#spec)" opacity=".75">{"".join(bars)}</g>')
    s.text(W - 28, 43, f"FIG. {num}", 11, "jb", 400, C["dim"], "end", ls=2)
    s.save(f"title-{key}.svg")


# --------------------------------------------------------------------------- projets

STATUS = {"EN LIGNE": C["green"], "EN TEST": C["amber"], "PUBLIÉ": C["green"],
          "LIVRÉ": C["blue"], "EN CONCEPTION": C["pink"]}


def featured():
    W, H = 1200, 340
    s = Svg(W, H, "Expérience 01, ÉcoPay, SaaS en test : gestion et encaissement des frais de scolarité "
                  "des écoles privées d'Afrique de l'Ouest par Mobile Money. 7 pays, 5 testeurs actifs.")
    frame(s, 0, 0, W, H, 20, ("78%", "50%", "40%", HOT))
    w = s.text(40, 50, "EXP-01", 13, "jb", 700, C["dim"], ls=2)
    s.text(40 + w + 14, 50, "[SAAS · FINTECH]", 13, "jb", 700, C["cyan"], ls=1)
    pill(s, 40 + w + 14 + tw("[SAAS · FINTECH]", 13, "jb", 700, 1) + 16, 32, "EN TEST", STATUS["EN TEST"])
    s.text(38, 120, "ÉcoPay", 62, "sg", 700, C["ink"], ls=-1.5)
    s.text(40, 160, "Gestion et encaissement des frais de scolarité pour les", 18, "sg", 400, C["muted"])
    s.text(40, 186, "écoles privées d'Afrique de l'Ouest, par Mobile Money.", 18, "sg", 400, C["muted"])
    for i, (big, cap) in enumerate((("7", "pays visés"), ("5", "testeurs actifs"), ("2", "passerelles de paiement"))):
        x = 40 + i * 190
        s.text(x, 248, big, 46, "sg", 700, HOT, attrs='filter="url(#glow)"')
        s.text(x, 272, cap, 12, "jb", 400, C["muted"])
    x = 40
    for chip in ("Next.js", "TypeScript", "Supabase", "PostgreSQL", "FedaPay", "CinetPay"):
        cw = tw(chip, 12, "jb") + 20
        s.add(f'<rect x="{x}" y="294" width="{cw:.1f}" height="24" rx="6" fill="{C["line"]}" fill-opacity=".6"/>')
        s.text(x + 10, 310, chip, 12, "jb", 400, C["ink"])
        x += cw + 8
    s.text(W - 40, 312, "ecopay-services.vercel.app ↗", 12, "jb", 400, C["cyan"], "end")

    # 7 pays reliés à la plateforme : les paiements convergent
    hx, hy = 950, 150
    sats = [(hx + 170 * math.cos(a), hy + 105 * math.sin(a))
            for a in (2 * math.pi * k / 7 - math.pi / 2 for k in range(7))]
    s.add(f'<ellipse cx="{hx}" cy="{hy}" rx="170" ry="105" fill="none" stroke="{C["blue"]}" stroke-opacity=".25" stroke-dasharray="2 6"/>')
    for k, (sx, sy) in enumerate(sats):
        d = f"M{sx:.0f},{sy:.0f} L{hx},{hy}"
        s.add(f'<path d="{d}" stroke="#ffffff" stroke-opacity=".25" stroke-dasharray="3 5" class="dash"/>')
        s.add(f'<g filter="url(#glow)"><circle r="6" fill="{HOT}" fill-opacity=".35"/><circle r="2.6" fill="{HOT}"/>'
              f'<animateMotion dur="2.6s" begin="-{k * .37:.2f}s" repeatCount="indefinite" path="{d}"/></g>')
        s.add(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="11" fill="{C["panel"]}" stroke="#ffffff" stroke-opacity=".8" stroke-width="1.5"/>'
              f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="4" fill="#ffffff" class="flick" style="animation-delay:{k * .45:.2f}s"/>')
    s.add(f'<circle cx="{hx}" cy="{hy}" r="40" fill="{HOT}" fill-opacity=".1" stroke="{HOT}" stroke-opacity=".8" filter="url(#glow)"/>'
          f'<circle cx="{hx}" cy="{hy}" r="40" fill="none" stroke="{HOT}" stroke-opacity=".5">'
          f'<animate attributeName="r" values="40;62" dur="2.6s" repeatCount="indefinite"/>'
          f'<animate attributeName="stroke-opacity" values=".5;0" dur="2.6s" repeatCount="indefinite"/></circle>')
    s.text(hx, hy + 7, "₣", 24, "sg", 700, "#ffffff", "middle")
    s.text(hx, 286, "fig. 2 — 7 pays reliés · paiement Mobile Money", 11, "jb", 400, C["dim"], "middle")
    s.save("exp-ecopay.svg")


CARDS = [
    ("boutik", "02", "MOBILE · HORS LIGNE", "EN TEST", "Boutik",
     ["Caisse, stock et ventes à crédit pour les commerces,", "sur Android, iPhone et ordinateur."],
     "4 commerces", "testeurs · synchro hors connexion", "boutik-services.vercel.app ↗", C["amber"]),
    ("metrics", "03", "IA", "EN LIGNE", "Metrics AI",
     ["Tuteur IA pour la création de contenus."],
     "Claude API", "Next.js · FastAPI · Three.js", "metrics-services.vercel.app ↗", C["lime"]),
    ("cascade", "04", "JEU · CSS", "EN LIGNE", "Cascade Arena",
     ["Apprendre le CSS en jouant : défis visuels,", "arène contre des bots, classement Elo."],
     "1 050 niveaux", "25 cours · Firebase", "cascade-arena.web.app ↗", C["cyan"]),
    ("readme", "05", "CLI · NPM", "PUBLIÉ", "readme-start",
     ["Génère un README.md complet à partir", "des fichiers d'un projet."],
     "12 écosystèmes", "zéro dépendance · publié sur npm", "readme-start ↗", C["blue"]),
    ("monde", "06", "PORTFOLIO · 3D", "EN LIGNE", "Le Monde d'Ernest",
     ["Portfolio et blog en français et en anglais,", "avec une version jeu : une île 3D à explorer."],
     "5 boss", "C# Blazor · Three.js · xUnit", "ernestjesutinafaton-maker.github.io ↗", C["teal"]),
    ("stage-mydil", "07", "STAGE · INFRA", "LIVRÉ", "InfraHub & NAS",
     ["Plateforme de tickets avec rôles et escalade, et", "un NAS auto-hébergé déployé seul (stage MyDil)."],
     "99,9 %", "de disponibilité mesurée · NAS", "MyDil · avril – juin 2026", C["coral"]),
]


def card(key, num, tag, status, name, desc, metric, cap, link, accent):
    W, H = 590, 270
    s = Svg(W, H, f"Expérience {num}, {name}, {tag.lower()}, {status.lower()} : {' '.join(desc)} {metric}, {cap}.")
    frame(s, 0, 0, W, H, 18, ("100%", "0%", "60%", accent))
    w = s.text(28, 42, f"EXP-{num}", 12, "jb", 700, C["dim"], ls=2)
    s.text(28 + w + 12, 42, f"[{tag}]", 12, "jb", 700, accent, ls=1)
    pill(s, W - 28, 24, status, STATUS[status], "end")
    s.text(27, 98, name, 34, "sg", 700, C["ink"], ls=-.5)
    for i, line in enumerate(desc):
        s.text(28, 130 + i * 22, line, 15.5, "sg", 400, C["muted"])
    s.add(f'<line x1="28" y1="184" x2="{W - 28}" y2="184" stroke="{C["line"]}"/>')
    s.text(28, 226, metric, 32, "sg", 700, accent, attrs='filter="url(#glow)"')
    s.text(28, 248, cap, 11.5, "jb", 400, C["muted"])
    s.text(W - 28, 248, link, 11.5, "jb", 400, C["cyan"] if "↗" in link else C["dim"], "end")
    molecule(s, W - 70, 216, key, accent, .9)
    s.save(f"exp-{key}.svg")


# --------------------------------------------------------------------------- tableau périodique

FAMILIES = {
    "ia": ("IA & IoT", C["lime"]),
    "lang": ("Langages", C["cyan"]),
    "web": ("Web & mobile", C["blue"]),
    "data": ("Données", C["amber"]),
    "sys": ("Systèmes & réseaux", C["coral"]),
    "tools": ("Outils", C["grey"]),
    "meth": ("Méthodes & tests", C["pink"]),
}
ELEMENTS = [
    ("ia", "Cl", "Claude API"), ("ia", "Mc", "MCP"), ("ia", "Rp", "Raspberry"), ("ia", "Ar", "Arduino"),
    ("lang", "Ht", "HTML"), ("lang", "Cs", "CSS"), ("lang", "Js", "JavaScript"), ("lang", "Ts", "TypeScript"),
    ("lang", "C#", "C#"), ("lang", "Ph", "PHP"), ("lang", "Py", "Python"), ("lang", "Jv", "Java"),
    ("lang", "Sh", "Bash"), ("lang", "Ps", "PowerShell"),
    ("web", "Bz", "Blazor"), ("web", "Re", "React"), ("web", "Nx", "Next.js"), ("web", "Ng", "Angular"),
    ("web", "Vu", "Vue"), ("web", "Sf", "Symfony"), ("web", "Lv", "Laravel"), ("web", "No", "Node.js"),
    ("web", "Ex", "Express"), ("web", "Ns", "NestJS"), ("web", "Fl", "Flask"), ("web", "Dj", "Django"),
    ("web", "Fa", "FastAPI"), ("web", "Tw", "Tailwind"), ("web", "Th", "Three.js"), ("web", "Vi", "Vite"),
    ("web", "Rn", "React Nat."), ("web", "Xp", "Expo"), ("web", "Ta", "Tauri"),
    ("data", "Pg", "PostgreSQL"), ("data", "My", "MySQL"), ("data", "Sq", "SQLite"),
    ("data", "Sb", "Supabase"), ("data", "Fb", "Firebase"), ("data", "Pw", "PowerSync"),
    ("sys", "Lx", "Linux"), ("sys", "Wn", "Windows"), ("sys", "Dk", "Docker"), ("sys", "Ad", "Active Dir"),
    ("sys", "Ci", "Cisco"), ("sys", "Vr", "VRRP"), ("sys", "Sd", "Squid"), ("sys", "Gl", "GLPI"),
    ("sys", "Tl", "Tailscale"), ("sys", "Om", "OMV"), ("sys", "Nc", "Nextcloud"),
    ("tools", "Gt", "Git"), ("tools", "Ga", "GH Actions"), ("tools", "Vc", "Vercel"),
]
F_BLOCK = [("meth", "Sc", "Scrum"), ("meth", "Um", "UML"), ("meth", "Gp", "GH Projects"),
           ("meth", "Vt", "Vitest"), ("meth", "Pu", "PHPUnit"), ("meth", "3D", "Impr. 3D")]


def periodic():
    TW, TH, G = 60, 70, 4
    x0 = (1200 - (18 * TW + 17 * G)) // 2
    y0 = 28
    slots = [(0, 0), (0, 17)] + [(r, c) for r in (1, 2) for c in (0, 1, *range(12, 18))] \
        + [(r, c) for r in (3, 4) for c in range(18)]
    assert len(slots) == len(ELEMENTS) + 1, (len(slots), len(ELEMENTS))
    W, H = 1200, y0 + 5 * (TH + G) + 28 + TH + 70
    names = ", ".join(n for _, _, n in ELEMENTS + F_BLOCK)
    s = Svg(W, H, f"Tableau périodique de mes compétences : {names}.")
    frame(s, 0, 0, W, H, 20)

    def tile(x, y, num, sym, name, color, delay, me=False):
        s.add(f'<rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="6" fill="{color}" '
              f'fill-opacity="{.16 if me else .05}" stroke="{color}" stroke-opacity="{.95 if me else .5}"/>')
        s.add(f'<rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="6" fill="none" stroke="{color}" '
              f'stroke-width="2" opacity="0" style="animation:glow 9s ease-in-out {delay:.2f}s infinite"/>')
        s.text(x + 6, y + 14, str(num), 9, "jb", 400, C["muted"])
        s.text(x + TW / 2, y + 45, sym, 22, "sg", 700, color, "middle", attrs='filter="url(#glow)"')
        s.text(x + TW / 2, y + 61, name, 8.5, "jb", 400, C["ink"], "middle")

    def pos(r, c):
        return x0 + c * (TW + G), y0 + r * (TH + G)

    tile(*pos(0, 0), 1, "Er", "Ernest", "#ffffff", 0, me=True)
    for i, ((r, c), (fam, sym, name)) in enumerate(zip(slots[1:], ELEMENTS)):
        x, y = pos(r, c)
        tile(x, y, i + 2, sym, name, FAMILIES[fam][1], (c * .18 + r * .25) % 9)
    fy = y0 + 5 * (TH + G) + 28
    s.text(pos(0, 2)[0] + TW - 6, fy + 41, "*", 18, "jb", 700, C["pink"], "end")
    for k, (fam, sym, name) in enumerate(F_BLOCK):
        x = pos(0, 3 + k)[0]
        tile(x, fy, len(ELEMENTS) + 2 + k, sym, name, FAMILIES[fam][1], (k * .18 + 1.5) % 9)

    # case-légende agrandie (élément 1) et familles, dans le creux du tableau
    kx, ky = pos(0, 2)[0] + 12, y0 + 4
    kw, kh = 3 * TW + 2 * G - 24, 2 * TH + G + 70
    s.add(f'<rect x="{kx}" y="{ky}" width="{kw}" height="{kh}" rx="10" fill="#ffffff" fill-opacity=".05" '
          f'stroke="#ffffff" stroke-opacity=".6"/>')
    s.text(kx + 12, ky + 24, "1", 13, "jb", 700, C["muted"])
    s.text(kx + kw - 12, ky + 24, "dév.", 11, "jb", 400, C["muted"], "end")
    s.text(kx + kw / 2, ky + 108, "Er", 64, "sg", 700, C["ink"], "middle")
    s.text(kx + kw / 2, ky + 140, "Ernest", 15, "sg", 500, C["ink"], "middle")
    s.text(kx + kw / 2, ky + 160, "curieux · stable", 10, "jb", 400, C["muted"], "middle")
    s.text(kx + kw / 2, ky + 186, "élément 1 du tableau", 10, "jb", 400, C["dim"], "middle")
    lx, ly = pos(0, 6)[0] + 6, y0 + 18
    s.text(lx, ly, "FAMILLES", 11, "jb", 700, C["dim"], ls=2)
    counts = {}
    for fam, _, _ in ELEMENTS + F_BLOCK:
        counts[fam] = counts.get(fam, 0) + 1
    for i, (fam, (label, color)) in enumerate(FAMILIES.items()):
        col, row = i % 2, i // 2
        x, y = lx + col * 190, ly + 34 + row * 34
        s.add(f'<rect x="{x}" y="{y - 12}" width="14" height="14" rx="3" fill="{color}" fill-opacity=".25" stroke="{color}"/>')
        s.text(x + 24, y, label, 14, "sg", 500, C["ink"])
        s.text(x + 24, y + 15, f"{counts[fam]} élément{'s' if counts[fam] > 1 else ''}", 10, "jb", 400, C["muted"])
    s.text(W - 30, H - 22, f"fig. 3 — {len(ELEMENTS) + len(F_BLOCK) + 1} éléments · * méthodes & tests",
           11, "jb", 400, C["dim"], "end")
    s.save("periodic.svg")


# --------------------------------------------------------------------------- activité GitHub

def token():
    for var in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(var):
            return os.environ[var]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def api(url, tok, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={
        "Authorization": f"Bearer {tok}", "User-Agent": "profile-assets", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


EVENT_LABELS = {"PushEvent": ("PUSH", C["cyan"]), "CreateEvent": ("NOUVEAU", C["green"]),
                "PullRequestEvent": ("PR", C["blue"]), "ReleaseEvent": ("VERSION", C["amber"]),
                "WatchEvent": ("ÉTOILE", C["amber"]), "IssuesEvent": ("TICKET", C["pink"]),
                "ForkEvent": ("FORK", C["teal"])}


def describe(ev):
    p, t = ev.get("payload", {}), ev["type"]
    if t == "PushEvent":
        return (p.get("ref") or "").replace("refs/heads/", "")
    if t == "CreateEvent":
        return f'{ {"branch": "branche", "tag": "tag", "repository": "dépôt"}.get(p.get("ref_type"), p.get("ref_type", ""))} {p.get("ref") or ""}'.strip()
    if t == "PullRequestEvent":
        pr = p.get("pull_request", {})
        state = "fusionnée" if pr.get("merged") else {"opened": "ouverte", "closed": "fermée"}.get(p.get("action"), p.get("action", ""))
        return f'#{pr.get("number", "")} {state}'
    if t == "ReleaseEvent":
        return p.get("release", {}).get("tag_name", "")
    return ""


def signal():
    tok = token()
    if not tok:
        print("  signal.svg : pas de jeton GitHub, visuel conservé", file=sys.stderr)
        return
    try:
        q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{'
             'totalContributions weeks{contributionDays{date contributionCount}}}}}}')
        cal = api("https://api.github.com/graphql", tok, {"query": q, "variables": {"u": USER}})
        cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        events = api(f"https://api.github.com/users/{USER}/events/public?per_page=50", tok)
    except Exception as e:
        print(f"  signal.svg : API GitHub indisponible ({e}), visuel conservé", file=sys.stderr)
        return

    weeks = cal["weeks"]
    total = cal["totalContributions"]
    rows = [ev for ev in events if ev["type"] in EVENT_LABELS
            and ev["repo"]["name"].startswith(USER + "/")][:4]
    CELL, GAP = 16, 4
    gx, gy = 40, 108
    W = 1200
    H = gy + 7 * (CELL + GAP) + 50 + 32 * max(len(rows), 1) + 40
    s = Svg(W, H, f"Activité GitHub : {total} contributions sur les 12 derniers mois, et derniers événements publics")
    frame(s, 0, 0, W, H, 20, ("50%", "30%", "60%", C["cyan"]))
    w = s.text(40, 66, f"{total:,}".replace(",", " "), 46, "sg", 700, C["ink"])
    s.text(40 + w + 14, 64, "contributions · 12 derniers mois", 13, "jb", 400, C["muted"])
    s.text(W - 40, 64, f"MAJ {dt.date.today():%d.%m.%Y}", 12, "jb", 700, C["dim"], "end", ls=2)

    counts = sorted(d["contributionCount"] for w_ in weeks for d in w_["contributionDays"] if d["contributionCount"])
    qs = [counts[int(len(counts) * f)] for f in (.25, .5, .75)] if counts else [1, 2, 3]
    shades = ["#121212", "#3a3a3a", "#7a7a7a", "#c6c6c6", "#ffffff"]
    months = "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()
    cells, last_month = [], None
    width = len(weeks) * (CELL + GAP)
    gx = (W - width) // 2
    for i, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            day = dt.date.fromisoformat(d["date"])
            n = d["contributionCount"]
            lvl = 0 if n == 0 else 1 + sum(n > q for q in qs)
            row = (day.weekday() + 1) % 7
            cells.append(f'<rect x="{gx + i * (CELL + GAP)}" y="{gy + row * (CELL + GAP)}" width="{CELL}" '
                         f'height="{CELL}" rx="4" fill="{shades[lvl]}"/>')
            if day.day <= 7 and row == 0 and day.month != last_month:
                last_month = day.month
                s.text(gx + i * (CELL + GAP), gy - 12, months[day.month - 1], 11, "jb", 400, C["muted"])
    s.add("".join(cells))
    gh_ = 7 * (CELL + GAP) - GAP
    s.defs.append(f'<clipPath id="hm"><rect x="{gx}" y="{gy}" width="{width}" height="{gh_}"/></clipPath>')
    s.defs.append(f'<linearGradient id="scan"><stop offset="0" stop-color="{HOT}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{HOT}" stop-opacity=".5"/></linearGradient>')
    s.add(f'<g clip-path="url(#hm)"><rect y="{gy}" width="80" height="{gh_}" fill="url(#scan)">'
          f'<animate attributeName="x" from="{gx - 80}" to="{gx + width}" dur="7s" repeatCount="indefinite"/></rect></g>')

    lx = W - 40 - 5 * 22 - 60
    s.text(lx - 8, gy + gh_ + 28, "moins", 10, "jb", 400, C["dim"], "end")
    for k, sh in enumerate(shades):
        s.add(f'<rect x="{lx + k * 22}" y="{gy + gh_ + 17}" width="14" height="14" rx="3" fill="{sh}"/>')
    s.text(lx + 5 * 22 + 2, gy + gh_ + 28, "plus", 10, "jb", 400, C["dim"])

    y = gy + gh_ + 70
    s.text(40, y - 20, "DERNIERS ÉVÉNEMENTS", 11, "jb", 700, C["dim"], ls=2)
    for ev in rows:
        label, color = EVENT_LABELS[ev["type"]]
        when = dt.datetime.fromisoformat(ev["created_at"].replace("Z", "+00:00"))
        repo = ev["repo"]["name"].split("/", 1)[1] if ev["repo"]["name"].startswith(USER + "/") else ev["repo"]["name"]
        s.add(f'<line x1="40" y1="{y - 18}" x2="{W - 40}" y2="{y - 18}" stroke="{C["line"]}"/>')
        s.text(40, y, f"{when:%d.%m}", 12, "jb", 400, C["muted"])
        s.add(f'<circle cx="112" cy="{y - 4}" r="4" fill="{color}"/>')
        s.text(126, y, label, 12, "jb", 700, color, ls=1)
        s.text(250, y, repo[:40], 12, "jb", 400, C["ink"])
        s.text(W - 40, y, describe(ev)[:48], 12, "jb", 400, C["muted"], "end")
        y += 32
    s.save("signal.svg")


# --------------------------------------------------------------------------- pied de page

def footer():
    W, H = 1200, 110
    s = Svg(W, H, "Fin de la transmission. Merci de votre visite.")
    msg = "> fin de la transmission · merci de votre visite"
    w = tw(msg, 15, "jb")
    x = (W - w) / 2
    s.text(x, 60, msg, 15, "jb", 400, C["ink"])
    s.add(f'<rect x="{x + w + 6:.1f}" y="45" width="9" height="19" fill="{HOT}" class="blink"/>')
    orbit = "M560,92 a40,8 0 1,0 80,0 a40,8 0 1,0 -80,0"
    s.add(f'<path d="{orbit}" fill="none" stroke="#ffffff" stroke-opacity=".3" stroke-dasharray="2 4"/>'
          f'<circle cx="600" cy="92" r="3.5" fill="#ffffff"/>'
          f'<circle r="2.2" fill="{HOT}" filter="url(#glow)"><animateMotion dur="3s" repeatCount="indefinite" path="{orbit}"/></circle>')
    s.save("footer.svg")


def main():
    only = sys.argv[1:]
    jobs = {
        "banner": banner, "buttons": buttons, "stage": stage, "featured": featured,
        "cards": lambda: [card(*c) for c in CARDS], "periodic": periodic, "footer": footer,
        "titles": lambda: [title("experiences", "01", "Expériences"),
                           title("tableau", "02", "Tableau périodique"),
                           title("signal", "03", "Signal")],
        "signal": signal,
    }
    for name, job in jobs.items():
        if not only or name in only:
            job()


if __name__ == "__main__":
    main()
