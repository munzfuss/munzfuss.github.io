"""Full weight of the damaged crozier Hvid (Erik VII, Galster 3) from its photo.

Kept beside its figure for docs/research/danish_standard_chronology_1396_1541.md §2n.1a (2026-12-16).
Input: page image of Märcher 2018 (Denar til daler) s. 360, fig. 6.6, rendered with
`kb.py image denar-til-daler-2018 360 --dpi 300`. Per face: threshold the silhouette on
the white page, fill holes, fit a circle to the boundary by least squares, then refit
iteratively dropping boundary points more than 1 % inside the circle (the chips).
Missing area = pi r^2 / silhouette area - 1. Writes the figure with both faces.

usage: .venv/bin/python docs/research/figures/erik7_hvid_galster3_full_weight_fit.py <page.png> <out.jpg>
"""
import sys
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

BOXES = {'obv': (120, 120, 1290, 1260), 'rev': (1290, 120, 2430, 1260)}  # px at 300 dpi


def fit(x, y):
    a = np.c_[2 * x, 2 * y, np.ones_like(x)]
    c = np.linalg.lstsq(a, x ** 2 + y ** 2, rcond=None)[0]
    return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)


def face(img, thr=235):
    m = img.point(lambda v: 255 if v < thr else 0).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    inv = m.point(lambda v: 0 if v else 255).convert('RGB')
    for corner in ((0, 0), (inv.width - 1, inv.height - 1)):
        ImageDraw.floodfill(inv, corner, (255, 0, 0))
    q = np.asarray(inv)
    f = ~((q[..., 0] == 255) & (q[..., 1] == 0))
    edge = f & ~(np.roll(f, 1, 0) & np.roll(f, -1, 0) & np.roll(f, 1, 1) & np.roll(f, -1, 1))
    by, bx = np.nonzero(edge)
    bx, by = bx.astype(float), by.astype(float)
    x0, y0, r = fit(bx, by)
    for tol in (0.05, 0.03, 0.02, 0.015, 0.01):
        sel = np.hypot(bx - x0, by - y0) - r > -tol * r
        x0, y0, r = fit(bx[sel], by[sel])
    return f.sum(), (x0, y0, r), edge


def main(page, out):
    src = Image.open(page).convert('L')
    tiles = []
    for name, box in BOXES.items():
        crop = src.crop(box)
        for thr in (225, 235, 242):
            area, (x0, y0, r), _ = face(crop, thr)
            print(f'{name} thr {thr}: missing {np.pi * r * r / area - 1:.2%}, full weight {1.15 * np.pi * r * r / area:.3f} g')
        area, (x0, y0, r), edge = face(crop)
        o = crop.convert('RGB')
        ImageDraw.Draw(o).ellipse((x0 - r, y0 - r, x0 + r, y0 + r), outline=(220, 0, 0), width=5)
        for yy, xx in zip(*np.nonzero(edge)):
            o.putpixel((int(xx), int(yy)), (0, 190, 0))
        tiles.append(o.resize((o.width // 2, o.height // 2)))
    w = sum(t.width for t in tiles)
    fig = Image.new('RGB', (w, tiles[0].height), 'white')
    x = 0
    for t in tiles:
        fig.paste(t, (x, 0))
        x += t.width
    fig.save(out, quality=88)


if __name__ == '__main__':
    main(*sys.argv[1:3])
