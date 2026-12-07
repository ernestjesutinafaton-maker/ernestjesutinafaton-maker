#!/usr/bin/env python3
"""Maquette du profil « personnages » : noir et blanc, une zone vive avec halo.

    python tools/build_maquette.py

Écrit dans maquette/assets/. Les personnages de cette maquette sont des silhouettes
ORIGINALES (stand-in) : elles montrent l'effet (noir et blanc, un détail vif, halo) ;
elles seront remplacées par les images choisies pour chaque projet.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_assets as ba  # noqa: E402
from build_assets import C, Svg, tw  # noqa: E402

OUT = ba.ROOT / "maquette" / "assets"
ba.ASSETS = OUT

BG, PANEL, LINE = "#000000", "#080808", "#1f1f1f"
INK, MUTED, DIM = "#fafafa", "#9a9a9a", "#5e5e5e"
RED, AMBER, LIME, BLUE, PINK, CYAN, GREEN = (
    "#ff2a3a", "#ffb000", "#b6ff00", "#3d7bff", "#ff4fd0", "#00e5ff", "#2cff7a")
GLOW = 'filter="url(#glow)"'


# --------------------------------------------------------------------------- personnage (stand-in)

def character(s, x, y, k, color, variant, uid):
    """Buste en noir et blanc, avec un seul détail vif (l'œil) et son halo. Boîte 200 x 260."""
    s.defs.append(
        f'<radialGradient id="h{uid}" cx="120" cy="108" r="150" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{color}" stop-opacity=".5"/><stop offset=".3" stop-color="{color}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="f{uid}" x1="56" y1="0" x2="150" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="#f4f4f4"/><stop offset=".5" stop-color="#8d8d8d"/><stop offset=".85" stop-color="#101010"/></linearGradient>'
        f'<linearGradient id="b{uid}" x1="0" y1="180" x2="200" y2="180" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="#cfcfcf"/><stop offset=".45" stop-color="#2a2a2a"/><stop offset="1" stop-color="#050505"/></linearGradient>')
    rim = 'stroke="#ffffff" stroke-opacity=".8" stroke-width="1.3" stroke-linejoin="round"'
    g = [f'<g transform="translate({x} {y}) scale({k})">',
         f'<circle cx="120" cy="108" r="150" fill="url(#h{uid})"/>']
    # épaules
    g.append(f'<path d="M-6,262 C4,206 50,188 100,184 C152,188 196,206 206,262 Z" fill="url(#b{uid})" {rim}/>')
    g.append('<path d="M82,184 L100,214 L118,184" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.2"/>')
    g.append('<rect x="84" y="150" width="32" height="40" fill="#161616"/>')
    ex, ey = (122, 112)
    if variant == 0:  # cheveux pointus, frange sur l'œil gauche
        g.append(f'<ellipse cx="100" cy="112" rx="47" ry="57" fill="url(#f{uid})" {rim}/>')
        g.append(f'<path d="M48,108 L38,72 L58,86 L54,44 L76,68 L84,26 L100,60 L118,22 L124,62 L148,40 L146,78 L166,70 L152,108 '
                 f'C150,82 122,72 100,74 C76,74 52,88 48,108 Z" fill="#050505" {rim}/>')
        g.append(f'<path d="M50,104 C62,92 82,94 94,118 L84,112 L88,132 L72,110 L70,124 L58,106 Z" fill="#050505" {rim}/>')
        g.append('<path d="M96,148 Q106,152 116,148" fill="none" stroke="#000" stroke-width="2" stroke-linecap="round"/>')
    elif variant == 1:  # capuche, masque, bandeau
        g.append(f'<path d="M26,214 C14,112 48,34 100,30 C152,34 186,112 174,214 Z" fill="#060606" {rim}/>')
        g.append(f'<ellipse cx="100" cy="116" rx="38" ry="44" fill="url(#f{uid})"/>')
        g.append('<path d="M62,86 L138,86 L136,100 L64,100 Z" fill="#bdbdbd" stroke="#fff" stroke-opacity=".8"/>'
                 '<path d="M92,93 h16" stroke="#000" stroke-width="2.4" stroke-linecap="round"/>')
        g.append('<path d="M62,124 Q100,160 138,124 L134,160 Q100,188 66,160 Z" fill="#dcdcdc" stroke="#000" stroke-opacity=".6"/>'
                 '<path d="M80,140 Q100,152 120,140 M82,152 Q100,164 118,152" fill="none" stroke="#6c6c6c" stroke-width="1.2"/>')
        ex, ey = (116, 112)
    else:  # cheveux longs
        g.append(f'<path d="M54,104 C38,150 44,210 26,252 L64,252 C66,196 70,150 76,112 Z" fill="#050505" {rim}/>')
        g.append(f'<path d="M146,104 C162,150 156,210 174,252 L136,252 C134,196 130,150 124,112 Z" fill="#050505" {rim}/>')
        g.append(f'<ellipse cx="100" cy="112" rx="44" ry="55" fill="url(#f{uid})" {rim}/>')
        g.append(f'<path d="M50,110 C46,48 154,48 150,110 C134,76 90,72 72,98 C66,108 60,112 50,110 Z" fill="#050505" {rim}/>')
        g.append('<path d="M66,92 C60,120 64,140 60,168 M84,76 C74,100 76,120 72,150" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1"/>')
        g.append('<path d="M96,150 Q106,153 116,150" fill="none" stroke="#000" stroke-width="2" stroke-linecap="round"/>')
    # œil gauche : éteint
    g.append(f'<path d="M72,{ey} Q84,{ey - 7} 96,{ey} Q84,{ey + 5} 72,{ey} Z" fill="#050505" opacity=".85"/>')
    # œil vif : halo, éclat, pupille, traînée de lumière
    g.append(f'<circle cx="{ex}" cy="{ey}" r="30" fill="{color}" fill-opacity=".55" filter="url(#glow2)" class="pulse"/>')
    g.append(f'<path d="M{ex - 60},{ey} L{ex + 60},{ey}" stroke="{color}" stroke-opacity=".7" stroke-width="1.2" filter="url(#glow)"/>')
    g.append(f'<path d="M{ex - 16},{ey} Q{ex},{ey - 11} {ex + 16},{ey} Q{ex},{ey + 9} {ex - 16},{ey} Z" fill="{color}" filter="url(#glow)"/>')
    g.append(f'<circle cx="{ex}" cy="{ey}" r="5.2" fill="#050505"/><circle cx="{ex - 2}" cy="{ey - 2}" r="1.6" fill="#fff"/>')
    g.append("</g>")
    s.add("".join(g))


def halftone(s, x, y, w, h, uid):
    """Trame de manga, plus dense vers le bas."""
    s.defs.append(
        f'<pattern id="ht{uid}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(28)">'
        f'<circle cx="3.5" cy="3.5" r="1.25" fill="#fff"/></pattern>'
        f'<linearGradient id="hm{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity=".9"/></linearGradient>'
        f'<mask id="hk{uid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#hm{uid})"/></mask>')
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#ht{uid})" opacity=".13" mask="url(#hk{uid})"/>')


def sparks(s, x, y, w, h, color, seed, n=9):
    rnd = random.Random(seed)
    for i in range(n):
        px, py = x + rnd.random() * w, y + rnd.random() * h
        r = rnd.choice((1.2, 1.6, 2.2))
        s.add(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{r}" fill="{color}" {GLOW} class="flick" '
              f'style="animation-delay:{rnd.random() * 3:.2f}s"/>')


def pill(s, x, y, label, color, anchor="start"):
    w = 30 + tw(label, 12, "st", 400, 1.5)
    if anchor == "end":
        x -= w
    s.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="24" rx="12" fill="{color}" fill-opacity=".08" '
          f'stroke="{color}" stroke-opacity=".55"/><circle cx="{x + 13}" cy="{y + 12}" r="3.6" fill="{color}" {GLOW} class="pulse"/>')
    s.text(x + 24, y + 16, label, 12, "st", 400, color, ls=1.5)


def frame(s, w, h, r=14):
    s.add(f'<rect width="{w}" height="{h}" rx="{r}" fill="{PANEL}"/>')
    s.defs.append(f'<clipPath id="clip"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>')


def border(s, w, h, r=14):
    s.add(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="none" stroke="{LINE}"/>')


# --------------------------------------------------------------------------- bannière

def banner():
    W, H = 1200, 520
    s = Svg(W, H, "Ernest Afaton, développeur web, mobile et systèmes. Disponible pour un stage de 4 à 5 semaines.")
    frame(s, W, H, 18)
    s.add('<g clip-path="url(#clip)">')
    s.defs.append(f'<radialGradient id="bgl" cx="930" cy="190" r="520" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="0" stop-color="{RED}" stop-opacity=".22"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>')
    s.add(f'<rect width="{W}" height="{H}" fill="url(#bgl)"/>')
    halftone(s, 600, 0, 600, H, "bn")
    character(s, 770, 52, 2.15, RED, 0, "hero")
    sparks(s, 680, 40, 480, 440, RED, 3, 14)
    s.add("</g>")
    border(s, W, H, 18)
    s.text(56, 70, "// PROFIL", 14, "st", 400, RED, ls=4, attrs=GLOW)
    s.text(W - 40, 70, "LYON · 45.76°N 4.84°E", 12, "st", 400, DIM, "end", ls=2)
    s.text(52, 290, "ERNEST", 210, "bn", 400, INK, ls=2)
    s.text(52, 448, "AFATON", 210, "bn", 400, "none", ls=2, attrs='stroke="#fafafa" stroke-width="2.4"')
    s.text(58, 112, "DÉVELOPPEUR WEB · MOBILE · SYSTÈMES", 15, "st", 400, MUTED, ls=3)
    pill(s, 58, 470, "DISPONIBLE · STAGE DE 4 À 5 SEMAINES", GREEN)
    s.save("banner.svg")


# --------------------------------------------------------------------------- titres

def title(key, num, label, right):
    W, H = 1200, 84
    s = Svg(W, H, label)
    w = s.text(0, 62, label, 64, "bn", 400, INK, ls=2)
    s.text(w + 14, 30, num, 14, "st", 400, RED, ls=2, attrs=GLOW)
    s.add(f'<line x1="{w + 120}" y1="46" x2="{W - 190}" y2="46" stroke="{LINE}"/>')
    s.add(f'<circle cx="{w + 120}" cy="46" r="3" fill="{RED}" {GLOW}/>')
    s.text(W, 52, right, 12, "st", 400, DIM, "end", ls=3)
    s.save(f"title-{key}.svg")


# --------------------------------------------------------------------------- projets

def featured():
    W, H = 1200, 380
    s = Svg(W, H, "ÉcoPay, SaaS en test : gestion et encaissement des frais de scolarité des écoles privées "
                  "d'Afrique de l'Ouest par Mobile Money. 7 pays, 5 testeurs actifs.")
    frame(s, W, H)
    s.add('<g clip-path="url(#clip)">')
    s.defs.append(f'<radialGradient id="bgl" cx="930" cy="150" r="460" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="0" stop-color="{RED}" stop-opacity=".22"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>')
    s.add(f'<rect width="{W}" height="{H}" fill="url(#bgl)"/>')
    halftone(s, 600, 0, 600, H, "f1")
    character(s, 800, 40, 1.7, RED, 1, "f1")
    sparks(s, 700, 30, 440, 320, RED, 11, 12)
    s.add("</g>")
    border(s, W, H)
    s.text(44, 52, "01", 14, "st", 400, RED, ls=2, attrs=GLOW)
    s.text(76, 52, "[SAAS · FINTECH]", 13, "st", 400, MUTED, ls=2)
    pill(s, 44, 64, "EN TEST", AMBER)
    s.text(40, 226, "ÉCOPAY", 150, "bn", 400, INK, ls=2)
    s.text(44, 266, "Gestion et encaissement des frais de scolarité des écoles privées", 17, "sg", 400, MUTED)
    s.text(44, 290, "d'Afrique de l'Ouest, par Mobile Money.", 17, "sg", 400, MUTED)
    for i, (big, cap) in enumerate((("7", "PAYS VISÉS"), ("5", "TESTEURS ACTIFS"), ("2", "PASSERELLES"))):
        x = 44 + i * 190
        s.text(x, 346, big, 58, "bn", 400, RED, attrs=GLOW)
        s.text(x + tw(big, 58, "bn") + 10, 346, cap, 12, "st", 400, MUTED, ls=2)
    s.text(W - 44, 56, "ecopay-services.vercel.app ↗", 12, "st", 400, INK, "end", ls=1)
    s.save("exp-ecopay.svg")


CARDS = [
    ("boutik", "02", "MOBILE", "EN TEST", AMBER, ["BOUTIK"], 0,
     ["Caisse, stock et ventes à crédit,", "hors connexion."], "4", "COMMERCES TESTEURS", "boutik-services.vercel.app ↗"),
    ("metrics", "03", "IA", "EN LIGNE", LIME, ["METRICS AI"], 2,
     ["Tuteur IA pour la création", "de contenus."], "CLAUDE API", "NEXT.JS · FASTAPI", "metrics-services.vercel.app ↗"),
    ("cascade", "04", "JEU · CSS", "EN LIGNE", BLUE, ["CASCADE ARENA"], 1,
     ["Apprendre le CSS en jouant,", "classement Elo."], "1 050", "NIVEAUX · 25 COURS", "cascade-arena.web.app ↗"),
    ("readme", "05", "CLI · NPM", "PUBLIÉ", PINK, ["README-START"], 0,
     ["Génère un README complet", "à partir d'un projet."], "12", "ÉCOSYSTÈMES · 0 DÉPENDANCE", "readme-start ↗"),
    ("monde", "06", "PORTFOLIO · 3D", "EN LIGNE", CYAN, ["LE MONDE", "D'ERNEST"], 2,
     ["Portfolio et jeu : une île 3D", "à explorer, 5 boss."], "5", "BOSS · C# BLAZOR", "ernestjesutinafaton-maker.github.io ↗"),
    ("mydil", "07", "STAGE · INFRA", "LIVRÉ", GREEN, ["INFRAHUB", "& NAS"], 1,
     ["Tickets avec rôles et un NAS", "auto-hébergé, déployé seul."], "99,9 %", "DE DISPONIBILITÉ MESURÉE", "MyDil · avril – juin 2026"),
]


def card(key, num, tag, status, color, name, variant, desc, metric, cap, link):
    W, H = 590, 360
    s = Svg(W, H, f"Projet {num}, {' '.join(name).title()}, {tag.lower()}, {status.lower()} : {' '.join(desc)} {metric} {cap.lower()}.")
    frame(s, W, H)
    s.add('<g clip-path="url(#clip)">')
    s.defs.append(f'<radialGradient id="bgl" cx="450" cy="120" r="300" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="0" stop-color="{color}" stop-opacity=".2"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
    s.add(f'<rect width="{W}" height="{H}" fill="url(#bgl)"/>')
    halftone(s, 290, 0, 300, H, key)
    character(s, 360, 78, 1.18, color, variant, key)
    sparks(s, 330, 30, 240, 280, color, sum(map(ord, key)), 7)
    s.add("</g>")
    border(s, W, H)
    s.text(28, 40, num, 13, "st", 400, color, ls=2, attrs=GLOW)
    s.text(56, 40, f"[{tag}]", 12, "st", 400, MUTED, ls=2)
    pill(s, W - 24, 24, status, color, "end")
    y = 122 if len(name) == 1 else 98
    for line in name:
        s.text(26, y + (30 if len(name) == 1 else 0), line, 70, "bn", 400, INK, ls=1)
        y += 56
    base = 178 if len(name) == 1 else 190
    base = 184
    for i, line in enumerate(desc):
        s.text(28, base + 40 + i * 20 if len(name) == 1 else base + 18 + i * 20, line, 14.5, "sg", 400, MUTED)
    s.add(f'<line x1="28" y1="262" x2="{W - 28}" y2="262" stroke="{LINE}"/>')
    s.text(28, 312, metric, 52, "bn", 400, color, attrs=GLOW)
    s.text(28, 336, cap, 11, "st", 400, MUTED, ls=2)
    s.text(28, 252, link, 11, "st", 400, INK if "↗" in link else DIM, ls=1)
    s.save(f"exp-{key}.svg")


# --------------------------------------------------------------------------- arsenal (remplace le tableau périodique)

GROUPS = [
    ("IA & IOT", LIME, "Claude API · MCP · Raspberry Pi · Arduino"),
    ("LANGAGES", CYAN, "HTML · CSS · JavaScript · TypeScript · C# · PHP · Python · Java · Bash · PowerShell"),
    ("WEB & MOBILE", BLUE, "Blazor · React · Next.js · Angular · Vue · Symfony · Laravel · Node.js · Express · NestJS · Flask · Django · FastAPI · Tailwind · Three.js · Vite · React Native · Expo · Tauri"),
    ("DONNÉES", AMBER, "PostgreSQL · MySQL · SQLite · Supabase · Firebase · PowerSync"),
    ("SYSTÈMES & RÉSEAUX", RED, "Linux · Windows · Docker · Active Directory · Cisco · VRRP · Squid · GLPI · Tailscale · OpenMediaVault · Nextcloud"),
    ("OUTILS & MÉTHODES", PINK, "Git · GitHub Actions · Vercel · Scrum · UML · Vitest · PHPUnit · impression 3D"),
]


def wrap(text, size, width):
    lines, cur = [], ""
    for part in text.split(" · "):
        trial = f"{cur} · {part}" if cur else part
        if cur and tw(trial, size, "st") > width:
            lines.append(cur)
            cur = part
        else:
            cur = trial
    return lines + [cur]


def arsenal():
    W, H = 1200, 400
    s = Svg(W, H, "Compétences : " + " ; ".join(f"{n.title()} : {t}" for n, _, t in GROUPS))
    frame(s, W, H)
    border(s, W, H)
    colw = 360
    for i, (name, color, techs) in enumerate(GROUPS):
        x = 44 + (i % 3) * (colw + 24)
        y = 70 + (i // 3) * 170
        s.add(f'<rect x="{x}" y="{y - 38}" width="4" height="34" fill="{color}" {GLOW}/>')
        s.text(x + 16, y - 8, name, 34, "bn", 400, INK, ls=1.5)
        for j, line in enumerate(wrap(techs, 13, colw - 20)):
            s.text(x + 16, y + 22 + j * 20, line, 13, "st", 400, MUTED)
    s.save("arsenal.svg")


def footer():
    W, H = 1200, 120
    s = Svg(W, H, "Merci de votre visite.")
    s.text(W / 2, 74, "MERCI DE VOTRE VISITE", 56, "bn", 400, "none", "middle", ls=6, attrs='stroke="#fafafa" stroke-opacity=".5" stroke-width="1.4"')
    s.add(f'<circle cx="{W / 2}" cy="100" r="3" fill="{RED}" {GLOW} class="pulse"/>')
    s.save("footer.svg")


if __name__ == "__main__":
    banner()
    title("projets", "01", "PROJETS", "07 PERSONNAGES")
    title("arsenal", "02", "ARSENAL", "6 FAMILLES")
    title("signal", "03", "SIGNAL", "ACTIVITÉ GITHUB")
    featured()
    for c in CARDS:
        card(*c)
    arsenal()
    footer()
