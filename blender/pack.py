"""Post-processing outside Blender: card stock and finish, and webp packing."""
import glob, os, sys
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = os.environ.get('THEME', 'neon')
CACHE, OUT = os.path.join(ROOT, '.cache', THEME), os.path.join(ROOT, 'client', 'assets', THEME)


def blur(img, r):
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r)), np.float32)


def neon_cards(ink, alpha, x, y, k):
    """Dark stock, slightly lighter in the middle, with fine scanlines and glowing ink."""
    v = 1 - np.clip(np.hypot((x - .5) * 1.2, y - .5) * 1.5, 0, 1)
    v = v * .75 + .25 + ((y * 448).astype(int) // 3 % 2) * .06
    stock = v[..., None] * np.array([27, 26, 52], np.float32)
    layer = Image.fromarray((ink * alpha).astype(np.uint8))
    glow = sum(blur(layer, r * k) * v for r, v in ((4, .35), (14, .4), (36, .35)))
    return stock * (1 - alpha) + ink * alpha + glow * (1 - alpha * .8)


def grain(shape, *radii, seed=1):
    """Cloudy noise around 0 made of random dots blurred at several sizes."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    for r, k in radii:
        small = (shape[0] // max(1, int(r)) + 2, shape[1] // max(1, int(r)) + 2)
        layer = Image.fromarray(rng.normal(size=small).astype(np.float32)).resize(shape[::-1], Image.BICUBIC)
        out += np.asarray(layer) * k
    return out


def rim(x, y):
    """Distance from the card's edge, in card widths."""
    return np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y) * 1.4)


def dunes_cards(ink, alpha, x, y, k):
    """Old parchment, darker and stained towards the edges, with ink soaked into it."""
    fibre = grain(x.shape, (4 * k, .012), (14 * k, .014), (60 * k, .022), (190 * k, .026))
    worn = np.exp(-(rim(x, y) + grain(x.shape, (22 * k, .012), seed=5)) / .045) * .34
    tone = (1 + fibre - worn)[..., None]
    paper = np.array([233, 209, 164], np.float32) * tone ** np.array([1, 1.25, 1.7], np.float32)
    soaked = 1 + fibre[..., None] * 1.6
    return paper * (1 - alpha) + ink * alpha * soaked


def heist_cards(ink, alpha, x, y, k):
    """Bright stock with printed dots creeping in from two corners."""
    u, v = (x + y * 1.4) * 34, (x - y * 1.4) * 34
    screen = .5 + .25 * (np.cos(u * 2 * np.pi / 1.414) + np.cos(v * 2 * np.pi / 1.414))
    corner = np.clip(.42 - np.minimum(np.hypot(1 - x, y * 1.4), np.hypot(x, (1 - y) * 1.4)) * .75, 0, 1)
    dots = np.clip((corner - (1 - screen) + .02) * 9, 0, 1)[..., None]
    paper = np.array([247, 243, 235], np.float32) * (1 - dots) + np.array([226, 219, 210], np.float32) * dots
    return paper * (1 - alpha) + ink * alpha


def casino_cards(ink, alpha, x, y, k):
    """Smooth ivory stock."""
    tone = (1 + grain(x.shape, (90 * k, .008)) - np.exp(-rim(x, y) / .03) * .05)[..., None]
    return (np.array([250, 243, 226], np.float32) * (1 - alpha) + ink * alpha) * tone


def pastel_cards(ink, alpha, x, y, k):
    """Printed to the edge, so there is no stock to see."""
    return ink * alpha + 255 * (1 - alpha)


def cards():
    # Each theme gets the ink, where it is, the place on the card, and the scale of its pixel sizes.
    flat = np.asarray(Image.open(f'{CACHE}/cards_flat.png').convert('RGBA'), np.float32)
    h, w = flat.shape[:2]
    ch, cw = h // 7, w // 8
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    img = globals()[f'{THEME}_cards'](flat[..., :3], flat[..., 3:] / 255, x % cw / cw, y % ch / ch, cw / 320)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(f'{OUT}/cards.webp', quality=90, method=6)


def level(img):
    """How much light fell on each point. In heist a surface's colour is a code, not a tint."""
    if THEME != 'heist':
        return img.convert('L')
    light = ((np.asarray(img.convert('RGB'), np.float32) / 255) ** 2.2).sum(2)
    return Image.fromarray((np.clip(light, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


def spill(img, known):
    """Colours the unused parts of a texture like what is nearest, or they show as dark seams on pale things."""
    out = np.where(known[..., None], np.asarray(img.convert('RGB')), 0).astype(np.uint8)
    inked, mask = Image.fromarray(out), Image.fromarray(known.astype(np.uint8) * 255)
    out = out.astype(np.float32)
    for r in (64, 24, 8, 3):  # ever nearer
        share = blur(mask, r)[..., None] / 255
        use = ~known & (share[..., 0] > .1)
        out[use] = (blur(inked, r) / np.maximum(share, .1))[use]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def lights():
    for n in ('top', 'env'):
        base = Image.open(f'{CACHE}/bake_{n}_base.png').convert('RGB')
        # Samples right on the edge of a part may have been taken inside its neighbour: leave them out.
        known = np.asarray(Image.fromarray(((np.asarray(base).max(2) > 24) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))) > 0
        fill = (lambda img: spill(img, known)) if THEME == 'pastel' else lambda img: img
        fill(base).save(f'{OUT}/{n}_base.webp', quality=88, method=6)
        t, e = (level(fill(Image.open(f'{CACHE}/bake_{n}_{p}.png'))) for p in ('table', 'env'))
        Image.merge('RGB', (t, e, Image.new('L', t.size))).save(f'{OUT}/{n}_glow.webp', quality=88, method=6)


def sky():
    flat = THEME == 'heist'  # hard-edged shapes: exact copies are small, and stay sharp
    img = Image.open(f'{CACHE}/sky.png')
    if THEME == 'pastel':  # the sky itself is left open for the game to paint
        img = img.convert('RGBA')
        a = np.asarray(img, np.float32) / 255
        spread, share = blur(Image.fromarray((a[..., :3] * a[..., 3:] * 255).astype(np.uint8)), 12), blur(img.getchannel('A'), 12)[..., None]
        rgb = np.where(a[..., 3:] > .02, a[..., :3] * 255, spread / np.maximum(share, 1) * 255)  # colour the open part too, or edges get a dark line
        img = Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., 3:] * 255], 2).astype(np.uint8))
    else:
        img = img.convert('RGB')
    img.save(f'{OUT}/sky.webp', lossless=flat, quality={'dunes': 92, 'pastel': 92}.get(THEME, 82), method=6, exact=True)
    for f in glob.glob(f'{CACHE}/x_*.png'):  # cut-outs a theme animates
        Image.open(f).save(f'{OUT}/{os.path.basename(f)[2:-4]}.webp', quality=86, method=6)


for step in sys.argv[1:]:
    globals()[step]()
