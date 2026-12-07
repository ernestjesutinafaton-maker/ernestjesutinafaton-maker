"""Traitement des personnages : noir et blanc contrasté, une seule zone vive, halo.

Chaque personnage garde sa couleur uniquement dans une bande de teinte (l'œil, les cheveux...),
tout le reste passe en niveaux de gris. Le halo est un flou de cette zone vive ajouté en
lumière (écran), puis un fondu vers le noir sur les bords.
"""
import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

SRC = Path("C:/Users/Epsi/Downloads/images-profil")


def _hue_mask(im, ranges, smin, vmin):
    h, s, v = [np.asarray(c, dtype=np.float32) for c in im.convert("HSV").split()]
    m = np.zeros(h.shape, dtype=bool)
    for lo, hi in ranges:  # degrés, 0-360
        lo8, hi8 = lo / 360 * 255, hi / 360 * 255
        m |= (h >= lo8) & (h <= hi8) if lo <= hi else (h >= lo8) | (h <= hi8)
    return m & (s >= smin * 255) & (v >= vmin * 255)


def _flood_bg(im, tol):
    """Masque du fond uni : remplissage depuis les 4 coins."""
    work = im.copy()
    w, h = work.size
    for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        ImageDraw.floodfill(work, xy, (255, 0, 255), thresh=tol)
    a = np.asarray(work)
    return (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)


def _color_bg(im, tol):
    """Masque du fond uni par distance à la couleur des coins (partout dans l'image)."""
    a = np.asarray(im, dtype=np.float32)
    corners = np.array([a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]).mean(0)
    return np.linalg.norm(a - corners, axis=-1) < tol


def process(name, ranges, color, smin=.35, vmin=.2, bg_tol=None, dark_bg=False,
            contrast=1.25, gain=1.35, halo=1.0, size=720, bg_grow=0, invert=False, dark_lo=70, bg_global=False, bg_halo=False, lift=1.0):
    im = Image.open(SRC / "personnages" / name).convert("RGB")
    im = ImageOps.fit(im, (size, size), Image.LANCZOS)
    bg = (_color_bg(im, bg_tol) if bg_global else _flood_bg(im, bg_tol)) if bg_tol else None
    if bg is not None and bg_grow:
        bg = np.asarray(Image.fromarray((bg * 255).astype("uint8")).filter(ImageFilter.MaxFilter(bg_grow * 2 + 1))) > 0
    mask = _hue_mask(im, ranges, smin, vmin)
    if bg is not None:
        mask &= ~bg
    m = Image.fromarray((mask * 255).astype("uint8")).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))

    gray = ImageOps.autocontrast(im.convert("L"), cutoff=1)
    gray = ImageEnhance.Contrast(gray).enhance(contrast)
    ga = np.asarray(gray, dtype=np.float32)
    if dark_bg:  # fond gris : on l'écrase vers le noir (courbe en S)
        ga = np.clip((ga - dark_lo) / (255 - dark_lo), 0, 1) ** 1.5 * 255
    if lift != 1.0:  # < 1 : éclaircit les gris sans toucher au noir
        ga = (ga / 255) ** lift * 255
    if invert:
        ga = 255 - ga
        ga = np.clip((ga - 12) / 243, 0, 1) ** 1.15 * 255
    if bg is not None:
        ga[bg] = 0
    base = np.stack([ga] * 3, -1)

    col = ImageEnhance.Color(im).enhance(1.9)
    col = ImageEnhance.Brightness(col).enhance(gain)
    ca = np.asarray(col, dtype=np.float32)
    ma = (np.asarray(m, dtype=np.float32) / 255)[..., None]
    out = base * (1 - ma) + ca * ma
    tint = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32)
    if bg is not None:
        if bg_halo:  # le fond uni devient le halo : lumineux près du personnage, noir vers les bords
            near = Image.fromarray(((~bg) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(70))
            k = (np.asarray(near, dtype=np.float32) / 255)[..., None] ** 1.1
            out[bg] = (tint * np.clip(k * 1.5, 0, 1) * .85)[bg]
        else:
            out[bg] = 0

    # halo : la zone vive floutée, ajoutée en lumière
    spot = Image.fromarray((np.asarray(m, dtype=np.float32)[..., None] / 255 * tint).clip(0, 255).astype("uint8"))
    bloom = np.zeros_like(out)
    for radius, k in ((6, .9), (18, .8), (46, .7)):
        bloom += np.asarray(spot.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) * k * halo
    out = 255 - (255 - np.clip(out, 0, 255)) * (255 - np.clip(bloom, 0, 255)) / 255
    return Image.fromarray(out.clip(0, 255).astype("uint8"))


def fade(im, left=.45, bottom=.0, top=.0):
    """Fondu vers le noir sur les bords (gauche pour le texte, bas pour la lisibilité)."""
    w, h = im.size
    x = np.linspace(0, 1, w)[None, :]
    y = np.linspace(0, 1, h)[:, None]
    a = np.clip(x / max(left, 1e-3), 0, 1) ** 1.6 if left else np.ones_like(x)
    if bottom:
        a = a * np.clip((1 - y) / bottom, 0, 1) ** 1.2
    if top:
        a = a * np.clip(y / top, 0, 1) ** 1.2
    return Image.fromarray((np.asarray(im, dtype=np.float32) * a[..., None]).clip(0, 255).astype("uint8"))


def to_data_uri(im, quality=84):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# nom du fichier -> réglages (bandes de teinte à garder vives)
CHARS = {
    "01": dict(name="personnage-01-yeux-bleus-fond-bleu.jpg", ranges=[(190, 250)], color="#2e9bff", bg_tol=60, smin=.4, vmin=.4, bg_halo=True),
    "02": dict(name="personnage-02-yeux-rouges.jpg", ranges=[(345, 360), (0, 8)], color="#ff2a3a", smin=.62, vmin=.35, dark_bg=True),
    "03": dict(name="personnage-03-yeux-verts-fond-violet.png", ranges=[(80, 170)], color="#2cff7a", bg_tol=70, smin=.35, vmin=.3),
    "04": dict(name="personnage-04-cheveux-roses-visage-blesse.jpg", ranges=[(300, 360), (0, 10)], color="#ff4fd0", smin=.07, vmin=.55),
    "05": dict(name="personnage-05-noir-et-blanc-oeil-cyan.jpg", ranges=[(165, 205)], color="#00e5ff", smin=.4, vmin=.4, invert=True),
    "06": dict(name="personnage-06-yeux-bleus-lumineux-signature-artiste.jpg", ranges=[(200, 245)], color="#3d7bff", smin=.45, vmin=.4, dark_bg=True, dark_lo=125),
    "07": dict(name="personnage-07-yeux-rouges-boucles-lumineuses.jpg", ranges=[(345, 360), (0, 12)], color="#ff2a3a", smin=.55, vmin=.6, halo=.3, gain=1.1, contrast=1.1, lift=.68),
}


def character(key, **over):
    cfg = {**CHARS[key], **over}
    return process(cfg.pop("name"), cfg.pop("ranges"), cfg.pop("color"), **cfg)
