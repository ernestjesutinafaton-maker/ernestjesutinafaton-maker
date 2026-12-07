"""Bannière : la lune vive DERRIÈRE les montagnes, à partir de photos haute définition (CC0, Wikimedia Commons).

  - cc0-montagne-nordkette.jpg : « Snow-covered limestone summit of the Nordkette, Innsbruck »
  - cc0-pleine-lune.jpg        : « Full Moon out eclipse on Jan. 20, 2019 »
Le ciel de la photo est d'un bleu uni : on le détoure par la couleur, ce qui donne une crête nette.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = Path("C:/Users/Epsi/Downloads/images-profil/fonds")


def build(W=1800, H=780, moon=(.64, .47), r=92, top=34):
    """Renvoie l'image (PIL) ; moon = centre en proportion, r = rayon, top = décalage de la montagne."""
    mx, my = round(moon[0] * W), round(moon[1] * H)

    # ciel noir étoilé (graine fixe : même image à chaque fois)
    rng = np.random.default_rng(7)
    stars = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(stars)
    for _ in range(260):
        x, y = rng.uniform(0, W), rng.uniform(0, H * .65)
        s = rng.choice([.7, 1.0, 1.4, 2.0], p=[.5, .3, .17, .03])
        draw.ellipse((x - s, y - s, x + s, y + s), fill=int(rng.uniform(60, 210)))
    sky = np.asarray(stars.filter(ImageFilter.GaussianBlur(.4)), dtype="float32") + 3

    # halo de la lune
    halo = Image.new("L", (W, H), 0)
    ImageDraw.Draw(halo).ellipse((mx - r * 1.1, my - r * 1.1, mx + r * 1.1, my + r * 1.1), fill=255)
    sky += np.asarray(halo.filter(ImageFilter.GaussianBlur(r * .47)), dtype="float32") * .55
    canvas = Image.fromarray(np.clip(sky, 0, 255).astype("uint8"))

    # la lune, découpée de sa photo et rallumée
    photo = Image.open(SRC / "cc0-pleine-lune.jpg").convert("L")
    box = photo.point(lambda v: 255 if v > 35 else 0).filter(ImageFilter.MedianFilter(9)).getbbox()
    d = 2 * r
    disc_photo = photo.crop(box).resize((d, d), Image.LANCZOS).point(lambda v: min(255, int(v * 1.18 + 28)))
    disc = Image.new("L", (4 * d, 4 * d), 0)
    ImageDraw.Draw(disc).ellipse((6, 6, 4 * d - 7, 4 * d - 7), fill=255)
    canvas.paste(disc_photo, (mx - r, my - r), disc.resize((d, d), Image.LANCZOS))

    # la montagne : masque = tout sauf le ciel bleu relié au haut de la photo
    m = Image.open(SRC / "cc0-montagne-nordkette.jpg").convert("RGB")
    m = m.resize((W, round(W * m.height / m.width)), Image.LANCZOS)
    rgb = np.asarray(m, dtype="int16")
    blue = (rgb[..., 2] - rgb[..., 0] > 34) & (rgb[..., 2] - rgb[..., 1] > 24)
    flood = Image.new("L", (m.width, m.height + 1), 255)
    flood.paste(Image.fromarray(np.where(blue, 255, 0).astype("uint8")), (0, 1))
    ImageDraw.floodfill(flood, (0, 0), 128)
    is_sky = np.asarray(flood)[1:] == 128
    alpha = Image.fromarray(np.where(is_sky, 0, 255).astype("uint8")).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.7))

    # ambiance de nuit, plus sombre à gauche (le nom) et en bas
    g = np.asarray(m.convert("L"), dtype="float32") / 255
    g = np.clip((g - .12) / .86, 0, 1) ** 1.65 * .86
    g *= np.linspace(1, .5, m.height, dtype="float32")[:, None]
    g *= np.interp(np.linspace(0, 1, W), [0, .4, .6, 1], [.16, .2, 1, 1]).astype("float32")[None, :]
    night = Image.fromarray((g * 255).astype("uint8")).filter(ImageFilter.UnsharpMask(1.2, 70, 2))
    canvas.paste(night, (0, top), alpha)
    return canvas.convert("RGB")
