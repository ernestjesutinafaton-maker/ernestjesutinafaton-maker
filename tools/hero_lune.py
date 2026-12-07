from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

SRC = Path("C:/Users/Epsi/Downloads/images-profil/fonds")
def build(W=1800, H=780, moon=(.64, .47), r=92, peak_at=.46):
    """Renvoie l'image (PIL) : la lune allumée derrière les montagnes."""
    MOON_C, MOON_R = (moon[0] * W, moon[1] * H), r
    PEAK_AT = peak_at

    # --- ciel : nuages à gauche, ciel noir étoilé à droite
    sky0 = Image.open(SRC / "fond-lune-nuages.jpg").convert("L")
    a0 = np.asarray(sky0, dtype="float32")
    sw, sh = sky0.size
    box = (int(.40 * sw), int(.35 * sh), int(.62 * sw), int(.75 * sh))        # zone de la lune
    sub = a0[box[1]:box[3], box[0]:box[2]]
    ys, xs = np.nonzero(sub > 215)
    cx0, cy0 = xs.mean() + box[0], ys.mean() + box[1]
    r0 = np.sqrt(len(xs) / np.pi) * 1.04
    # disque de la lune (alpha doux) et ciel sans lune
    disc = Image.new("L", sky0.size, 0)
    ImageDraw.Draw(disc).ellipse((cx0 - r0, cy0 - r0, cx0 + r0, cy0 + r0), fill=255)
    disc = disc.filter(ImageFilter.GaussianBlur(1.2))
    sprite = sky0.crop((int(cx0 - r0 * 1.6), int(cy0 - r0 * 1.6), int(cx0 + r0 * 1.6), int(cy0 + r0 * 1.6)))
    sprite_a = disc.crop((int(cx0 - r0 * 1.6), int(cy0 - r0 * 1.6), int(cx0 + r0 * 1.6), int(cy0 + r0 * 1.6)))
    clean = sky0.copy()
    hole = Image.new("L", sky0.size, 0)
    ImageDraw.Draw(hole).ellipse((cx0 - r0 * 1.5, cy0 - r0 * 1.5, cx0 + r0 * 1.5, cy0 + r0 * 1.5), fill=255)
    clean.paste(Image.new("L", sky0.size, 8), (0, 0), hole.filter(ImageFilter.GaussianBlur(6)))

    Ws = int(W * 1.25); Hs = int(Ws * sh / sw)
    sky = clean.resize((Ws, Hs), Image.LANCZOS).crop((Ws - W, 0, Ws, H))
    sky = (np.asarray(sky, dtype="float32") / 255) * .5                          # nuages assombris
    canvas = Image.fromarray((sky * 255).astype("uint8")).convert("RGB")

    # lune : plus vive (niveaux relevés), halo lumineux
    k = 2 * MOON_R * 1.6 / (sprite.width / (2 * r0) * 2 * r0) if False else (MOON_R / r0)
    sp = sprite.resize((int(sprite.width * k), int(sprite.height * k)), Image.LANCZOS)
    spa = sprite_a.resize(sp.size, Image.LANCZOS)
    sp = ImageOps.autocontrast(sp, cutoff=1).point(lambda v: min(255, int(v * 1.12 + 22)))
    px, py = int(MOON_C[0] - sp.width / 2), int(MOON_C[1] - sp.height / 2)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((MOON_C[0] - MOON_R * 1.05, MOON_C[1] - MOON_R * 1.05, MOON_C[0] + MOON_R * 1.05, MOON_C[1] + MOON_R * 1.05), fill=255)
    g = np.asarray(glow.filter(ImageFilter.GaussianBlur(46)), dtype="float32") / 255
    c = np.asarray(canvas, dtype="float32") / 255
    c = np.clip(c + g[..., None] * .55, 0, 1)
    canvas = Image.fromarray((c * 255).astype("uint8"))
    canvas.paste(sp.convert("RGB"), (px, py), spa)

    # --- montagnes : bande élargie par miroir, crête = masque
    m = Image.open(SRC / "fond-montagnes-noir-blanc.jpg").convert("L")
    m = m.resize((W, int(W * m.height / m.width)), Image.LANCZOS)
    strip = Image.new("L", (3 * W, m.height))
    strip.paste(ImageOps.mirror(m), (0, 0)); strip.paste(m, (W, 0)); strip.paste(ImageOps.mirror(m), (2 * W, 0))
    x0 = int(1.5 * W - PEAK_AT * W)
    m = strip.crop((x0, 0, x0 + W, m.height))
    g = np.asarray(m, dtype="float32")
    bl = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), dtype="float32")
    gm = np.hypot(np.diff(bl, axis=0, prepend=bl[:1]), np.diff(bl, axis=1, prepend=bl[:, :1]))
    en = np.asarray(Image.fromarray(np.clip(gm * 8, 0, 255).astype("uint8")).filter(ImageFilter.BoxBlur(14)), dtype="float32")   # « énergie » de relief : la roche en a, la brume non
    y0 = int(m.height * .30)                          # on ignore le halo du ciel
    tops = np.array([(np.nonzero(en[y0:, x] > 20)[0][:1] + y0).tolist() or [m.height] for x in range(W)]).ravel()
    ok = tops < m.height - 1                       # colonnes sans relief détecté : on prolonge la crête voisine
    tops = np.interp(np.arange(W), np.nonzero(ok)[0], tops[ok]).astype(int)
    def roll(a, k, f):
        pd = np.pad(a, k // 2, mode="edge")
        return np.array([f(pd[i:i + k]) for i in range(len(a))])
    tops = roll(roll(tops, 61, np.min), 61, np.max)    # fermeture : bouche les trous étroits dans la crête
    tops = roll(tops, 21, np.median).astype(int) + 9      # + 9 px : l'énergie déborde un peu sur la brume
    mask = np.zeros_like(g)
    for x, t in enumerate(tops):
        mask[t:, x] = 1
    mask = np.asarray(Image.fromarray((mask * 255).astype("uint8")).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(2)), dtype="float32") / 255
    off = H - m.height + 110
    layer = Image.new("L", (W, H), 0); layer.paste(Image.fromarray((np.clip((g - 70) / 150, 0, 1) ** 1.25 * 255).astype("uint8")), (0, off))
    alpha = Image.new("L", (W, H), 0); alpha.paste(Image.fromarray((mask * 255).astype("uint8")), (0, off))
    canvas.paste(layer.convert("RGB"), (0, 0), alpha)
    return canvas
