#!/usr/bin/env python3
"""Maquette v2 : le profil avec les vrais personnages (noir et blanc, une zone vive, halo).

    python tools/build_profil.py      ->  maquette/assets/*.svg

Les images sont composées avec Pillow (fond noir, personnage, halo, fondus) puis intégrées
dans les SVG ; le texte reste en tracés vectoriels.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_assets as ba  # noqa: E402
import build_maquette as bm  # noqa: E402
import personnages as P  # noqa: E402
from build_assets import Svg, tw  # noqa: E402
from build_maquette import (AMBER, BG, BLUE, CYAN, DIM, GLOW, GREEN, INK, LIME, MUTED, PINK,  # noqa: E402
                            RED, border, frame, halftone)

TEXT = "#d6d6d6"
OUT = ba.ROOT / "assets"
ba.ASSETS = OUT
FONDS = P.SRC / "fonds"


def pill(s, x, y, label, color, anchor="start"):
    """Badge plein, couleur vive, texte noir."""
    w = 32 + tw(label, 12, "st", 400, 1.5)
    if anchor == "end":
        x -= w
    s.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="24" rx="12" fill="{color}"/>'
          f'<circle cx="{x + 13}" cy="{y + 12}" r="3.6" fill="#050505" class="pulse"/>')
    s.text(x + 25, y + 16, label, 12, "st", 400, "#050505", ls=1.5, attrs='stroke="#050505" stroke-width=".35"')


def hexrgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def glow_layer(size, center, radius, color, strength):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    return Image.fromarray((a[..., None] * np.array(hexrgb(color), dtype="float32")).clip(0, 255).astype("uint8"))


def screen(a, b):
    return ImageChops.screen(a, b)


def place(canvas, im, x, y):
    layer = Image.new("RGB", canvas.size, (0, 0, 0))
    layer.paste(im, (x, y))
    return screen(canvas, layer) if False else ImageChops.lighter(canvas, layer)


def vignette(im, power=1.6, inner=.55):
    """Dissout les bords dans le noir (pour les fonds gris ou clairs)."""
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip((1.12 - d) / (1.12 - inner), 0, 1) ** power
    return Image.fromarray((np.asarray(im, dtype="float32") * a[..., None]).clip(0, 255).astype("uint8"))


def art(key, color, size, flip=False, left=.5, bottom=0.0, glow=.55, scale=1.0, offset=(0, 0), vig=False):
    """Illustration d'un projet : personnage à droite, halo de couleur, fondu à gauche pour le texte."""
    W, H = size
    canvas = Image.new("RGB", size, (0, 0, 0))
    side = int(H * scale)
    # le halo entoure le personnage mais ne passe pas sur son visage
    cx, cy = W - side + offset[0] + side * .5, offset[1] + side * .46
    hole = Image.new("L", size, 0)
    ImageDraw.Draw(hole).ellipse((cx - side * .30, cy - side * .38, cx + side * .30, cy + side * .44), fill=255)
    keep = 1 - np.asarray(hole.filter(ImageFilter.GaussianBlur(side * .07)), dtype="float32")[..., None] / 255
    halo = np.asarray(glow_layer(size, (W * .72, H * .38), W * .62, color, glow), dtype="float32") * keep
    canvas = screen(canvas, Image.fromarray(halo.astype("uint8")))
    ch = P.character(key)
    if flip:
        ch = ImageOps.mirror(ch)
    ch = ch.resize((side, side), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.1, 80, 2))
    if vig:
        ch = vignette(ch)
    x, y = W - side + offset[0], offset[1]
    ch = P.fade(ch, left=left, bottom=bottom)
    return place(canvas, ch, x, y)


def hero_image(W=1800, H=780):
    """Lune vive derrière les montagnes (voir hero_lune.py)."""
    import hero_lune
    return hero_lune.build(W, H)


def embed(s, im, w, h, x=0, y=0, q=82):
    s.add(f'<image href="{P.to_data_uri(im, q)}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"/>')


# --------------------------------------------------------------------------- bannière

def banner():
    W, H = 1200, 520
    s = Svg(W, H, "Ernest Afaton, développeur web, mobile et systèmes. Disponible pour un stage de 4 à 5 semaines.")
    frame(s, W, H, 18)
    s.add('<g clip-path="url(#clip)">')
    embed(s, hero_image(), W, H, q=80)
    s.add("</g>")
    border(s, W, H, 18)
    s.text(56, 70, "// PROFIL", 14, "st", 400, RED, ls=4, attrs=GLOW)
    s.text(W - 40, 70, "LYON · 45.76°N 4.84°E", 12, "st", 400, DIM, "end", ls=2)
    s.text(58, 112, "DÉVELOPPEUR WEB · MOBILE · SYSTÈMES", 15, "st", 400, MUTED, ls=3)
    s.text(52, 290, "ERNEST", 210, "bn", 400, INK, ls=2)
    s.text(52, 448, "AFATON", 210, "bn", 400, "none", ls=2, attrs='stroke="#fafafa" stroke-width="4"')
    pill(s, 58, 470, "DISPONIBLE · STAGE DE 4 À 5 SEMAINES", GREEN)
    s.save("banner.svg")


# --------------------------------------------------------------------------- ÉcoPay (en vedette)

def featured():
    W, H = 1200, 380
    s = Svg(W, H, "ÉcoPay, SaaS en test : gestion et encaissement des frais de scolarité des écoles privées "
                  "d'Afrique de l'Ouest par Mobile Money. 7 pays, 5 testeurs actifs.")
    frame(s, W, H)
    s.add('<g clip-path="url(#clip)">')
    embed(s, art("07", RED, (2320, 735), left=.5, bottom=.0, glow=.62, scale=1.0, vig=False), W, H, q=88)
    s.add("</g>")
    border(s, W, H)
    s.text(44, 52, "01", 14, "st", 400, RED, ls=2, attrs=GLOW)
    s.text(76, 52, "[SAAS · FINTECH]", 13, "st", 400, RED, ls=2)
    pill(s, 44, 64, "EN TEST", AMBER)
    s.text(40, 226, "ÉCOPAY", 150, "bn", 400, INK, ls=2)
    s.text(44, 266, "Gestion et encaissement des frais de scolarité des écoles privées", 17, "sg", 400, TEXT)
    s.text(44, 290, "d'Afrique de l'Ouest, par Mobile Money.", 17, "sg", 400, TEXT)
    for i, (big, cap) in enumerate((("7", "PAYS VISÉS"), ("5", "TESTEURS ACTIFS"), ("2", "PASSERELLES"))):
        x = 44 + i * 190
        s.text(x, 346, big, 58, "bn", 400, RED, attrs=GLOW)
        s.text(x + tw(big, 58, "bn") + 10, 346, cap, 12, "st", 400, INK, ls=2)
    link = "ecopay-services.vercel.app ↗"
    lw = tw(link, 12, "jb", 400, 1) + 26
    s.add(f'<rect x="{W - 31 - lw:.1f}" y="40" width="{lw:.1f}" height="24" rx="12" fill="{RED}"/>')
    s.text(W - 44, 56, link, 12, "jb", 400, "#050505", "end", ls=1)
    s.save("exp-ecopay.svg")


# --------------------------------------------------------------------------- cartes

# clé, n°, tag, statut, couleur, nom (lignes), personnage, options d'image, description, métrique, légende, lien
CARDS = [
    ("boutik", "02", "MOBILE", "EN TEST", PINK, ["BOUTIK"], "04", {},
     ["Caisse, stock et ventes à crédit,", "hors connexion."], "4", "COMMERCES TESTEURS", "boutik-services.vercel.app ↗"),
    ("metrics", "03", "IA", "EN LIGNE", BLUE, ["METRICS AI"], "06", {"vig": True, "scale": 1.05},
     ["Tuteur IA pour la création", "de contenus."], "CLAUDE API", "NEXT.JS · FASTAPI", "metrics-services.vercel.app ↗"),
    ("cascade", "04", "JEU · CSS", "EN LIGNE", GREEN, ["CASCADE ARENA"], "03", {},
     ["Apprendre le CSS en jouant,", "classement Elo."], "1 050", "NIVEAUX · 25 COURS", "cascade-arena.web.app ↗"),
    ("readme", "05", "CLI · NPM", "PUBLIÉ", "#2e9bff", ["README-START"], "01", {},
     ["Génère un README complet", "à partir d'un projet."], "12", "ÉCOSYSTÈMES · 0 DÉPENDANCE", "readme-start ↗"),
    ("monde", "06", "PORTFOLIO · 3D", "EN LIGNE", CYAN, ["LE MONDE", "D'ERNEST"], "05", {"left": .32},
     ["Portfolio et jeu : une île 3D", "à explorer, 5 boss."], "5", "BOSS · C# BLAZOR", "ernestjesutinafaton-maker.github.io ↗"),
    ("mydil", "07", "STAGE · INFRA", "LIVRÉ", RED, ["INFRAHUB", "& NAS"], "02", {"flip": True},
     ["Tickets avec rôles et un NAS", "auto-hébergé, déployé seul."], "99,9 %", "DE DISPONIBILITÉ MESURÉE", "MyDil · avril – juin 2026"),
]


def card(key, num, tag, status, color, name, char, opts, desc, metric, cap, link):
    W, H = 590, 360
    s = Svg(W, H, f"Projet {num}, {' '.join(name).title()}, {tag.lower()}, {status.lower()} : {' '.join(desc)} {metric} {cap.lower()}.")
    frame(s, W, H)
    s.add('<g clip-path="url(#clip)">')
    embed(s, art(char, color, (1180, 720), **{"left": .55, **opts}), W, H, q=88)
    s.add("</g>")
    border(s, W, H)
    s.text(28, 40, num, 13, "st", 400, color, ls=2, attrs=GLOW)
    s.text(56, 40, f"[{tag}]", 12, "st", 400, color, ls=2)
    pill(s, W - 24, 24, status, color, "end")
    one = len(name) == 1
    ys = [128] if one else [106, 160]
    for line, y in zip(name, ys):
        s.text(26, y, line, 70 if len(line) <= 10 else 58, "bn", 400, INK, ls=1)
    d0 = 160 if one else 192
    for i, line in enumerate(desc):
        s.text(28, d0 + i * 20, line, 14.5, "sg", 400, TEXT)
    s.text(28, d0 + 46, link, 11, "jb", 400, color, ls=1)
    s.add(f'<line x1="28" y1="262" x2="{W - 28}" y2="262" stroke="#262626"/>')
    s.text(28, 312, metric, 52, "bn", 400, color, attrs=GLOW)
    s.text(28, 336, cap, 11, "st", 400, INK, ls=2)
    s.save("exp-stage-mydil.svg" if key == "mydil" else f"exp-{key}.svg")


if __name__ == "__main__":
    banner()
    featured()
    for c in CARDS:
        card(*c)
