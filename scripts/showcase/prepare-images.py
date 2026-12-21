#!/usr/bin/env python3
"""Builds the showcase's images and property data from the demo folder.

    python3 scripts/showcase/prepare-images.py [demo dir]     (default: ~/StudentX-showcase-demo)

The demo (sx-demo-template.html + build.py, v20) is the visual spec. Its photos and
the property board's readback live OUTSIDE the repo on purpose (127 MB, and ESLint
would crawl it), so this script is the one bridge: it reads them and writes

    public/showcase/skyline.webp                 the homepage hero photo
    public/showcase/kitchen-before.webp          the homepage before/after pair,
    public/showcase/kitchen-after.webp           pre-aligned by kitchen/make_pair.py
    public/showcase/michael.webp                 the press-kit founder photo
    public/showcase/p/<num>/<nn>.webp            each property photo shown (1600 px long edge)
    public/showcase/p/<num>/<nn>-l.webp          its large copy (2400 px WIDE), srcset for big screens
    public/showcase/p/<num>/<nn>-t.webp          and its thumbnail (480 px)
    src/lib/showcase/properties.generated.json   facts + gallery order + image sizes

next.config.mjs sets images.unoptimized, so nothing resizes at request time: the sizes
written here are the sizes served. Rerun after the board changes, or after rerunning
kitchen/make_pair.py with the phone originals. Copy (the stories) is NOT written here:
it lives in src/messages/en.json like every other string.
"""
import glob
import json
import os
import pathlib
import sys

from PIL import Image, ImageOps

REPO = pathlib.Path(__file__).resolve().parents[2]
DEMO = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/StudentX-showcase-demo'))
OUT = REPO / 'public' / 'showcase'
DATA = REPO / 'src' / 'lib' / 'showcase' / 'properties.generated.json'

# The three live flats stand in for properties 101-103 (founder's naming, 2026-11-22).
NUM = {'0106001': '101', '0106002': '102', '0106003': '103'}
# 102-13/14 and 103-14/15 exist only in originals/ (new angles shot 2026-12-08).
COUNT = {'101': 23, '102': 14, '103': 15}
# Explicit gallery order, cover first — the founder's call 2026-12-08. It
# REPLACES the board's cover + hidden for that property (a photo not listed is
# not shown), because the board can only say "cover, then numeric order" and
# the new angles needed to sit beside their rooms. Properties not listed here
# still follow the board.
ORDER = {
    '101': [1, 3, 4, 5, 6, 10, 11, 12, 18, 19, 21, 22, 23],   # exactly the v2 originals
    '102': [8, 1, 13, 2, 14, 10, 7, 3, 4, 5, 6, 9],
    '103': [1, 2, 5, 14, 15, 8, 6],
    # Terrace first (the story is about it). Left out: 08's tripod, the
    # near-duplicates, appliance close-ups.
    '105': [6, 5, 1, 2, 9, 14, 24, 23, 11, 12, 20, 19, 28, 29],
}
# Properties that are not on the property board: the Athens pair (founder,
# 2026-12-21). Their facts live here, and their photos are in
# <demo>/athens/<num>-<nn>.<ext>, shown in ORDER (cover first). Athens is off the
# Map page's Thessaloniki sketch, and the Aristotle University distance doesn't
# apply, so `auth` is None and the property page drops that row.
EXTRA = {
    # 105's photos are the photographer's 1600 px deliverable (IMG_0351-0381 ->
    # 105-01..31), already JPEG-compressed: no source is wider than the 1600
    # file, so none gets a large copy.
    '105': {'neighbourhood': 'Nea Smyrni', 'size': 55, 'floor': 'Ground', 'layout': '1 bedroom, large terrace'},
}
EXTRA_CITY = 'Athens'
ATHENS = DEMO / 'athens'
# 101's photo 7 is the new toilet, in place of the live listing's old one (demo + board only).
SWAP = {('101', 7): DEMO / 'new' / '0106001_07_new.webp'}
FULL, THUMB = 1600, 480
# The property hero is a full-width 16:9 box with object-fit: cover, so a
# PORTRAIT photo is scaled to the viewport's WIDTH: on a 1440 px retina screen
# that is 2880 device px, and the 1600-long-edge file (1200 px wide) was being
# blown up 2.4x. The large copy is sized by width for that reason; phones keep
# the 1600 file via srcset (PropertyGallery).
LARGE_WIDTH = 2400
# Camera originals: <num>-<nn>.jpeg, the founder's re-exported phone photos
# (2026-12-08). They replace the copies in all/, which were downloaded from the
# live site's already-compressed variants — a third lossy generation by here.
ORIGINALS = DEMO / 'originals'


def save(im, path, long_edge=None, quality=88, width=None):
    # exif_transpose: phone JPEGs store portrait shots sideways plus an
    # Orientation tag, which WebP output would otherwise drop.
    im = ImageOps.exif_transpose(im).convert('RGB')
    if long_edge:
        im.thumbnail((long_edge, long_edge), Image.LANCZOS)
    if width and im.width > width:   # never upscale
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, 'WEBP', quality=quality, method=6)
    return im.size


def source(num, n):
    if num in EXTRA:
        hits = glob.glob(str(ATHENS / f'{num}-{n:02d}.*'))
        assert len(hits) == 1, (num, n, hits)
        return pathlib.Path(hits[0])
    if (num, n) in SWAP:
        return SWAP[(num, n)]
    original = ORIGINALS / f'{num}-{n:02d}.jpeg'
    if original.exists():
        return original
    lid = {v: k for k, v in NUM.items()}[num]
    hits = glob.glob(str(DEMO / 'all' / f'{lid}_{n:02d}.*'))
    assert len(hits) == 1, (num, n, hits)
    return pathlib.Path(hits[0])


def build_photos(num, order):
    photos = []
    for n in order:
        im = Image.open(source(num, n))
        w, h = save(im, OUT / 'p' / num / f'{n:02d}.webp', FULL)
        tw, th = save(im, OUT / 'p' / num / f'{n:02d}-t.webp', THUMB, 80)
        entry = {'src': f'/showcase/p/{num}/{n:02d}.webp', 'w': w, 'h': h,
                 'thumb': f'/showcase/p/{num}/{n:02d}-t.webp', 'tw': tw, 'th': th}
        # A large copy only when the source is wider than the 1600 file —
        # otherwise it would be the same pixels twice, fetched twice.
        large = OUT / 'p' / num / f'{n:02d}-l.webp'
        if ImageOps.exif_transpose(im).width > w:
            lw_, lh = save(im, large, None, 86, width=LARGE_WIDTH)
            entry.update({'large': f'/showcase/p/{num}/{n:02d}-l.webp', 'lw': lw_, 'lh': lh})
        elif large.exists():
            large.unlink()
        photos.append(entry)
    return photos


def main():
    board_dir = sorted(glob.glob(str(DEMO / 'readback*' / 'properties')))[-1]
    board = {}
    for f in sorted(glob.glob(board_dir + '/*.json')):
        d = json.load(open(f))
        board[d['num']] = d

    props = []
    for num in sorted(COUNT):
        b = board[num]
        lid = b['listingId']
        hidden = {int(h.replace(lid + '_', '')) for h in (b.get('hidden') or [])}
        shown = [n for n in range(1, COUNT[num] + 1) if n not in hidden]
        cover = int(str(b.get('cover') or '').replace(lid + '_', '') or 0)
        if cover not in shown:   # a hidden or missing cover falls back to the first photo shown
            cover = shown[0]
        order = [cover] + [n for n in shown if n != cover]   # the cover opens the gallery
        if num in ORDER:
            order = ORDER[num]
            assert len(set(order)) == len(order) and all(1 <= n <= COUNT[num] for n in order), (num, order)
            cover = order[0]
        photos = build_photos(num, order)
        props.append({
            'num': num, 'listingId': lid, 'show': b.get('show') is not False, 'city': 'Thessaloniki',
            'neighbourhood': b['neighbourhood'], 'size': b['size'], 'floor': b['floor'],
            'layout': b['layout'], 'auth': b['auth'], 'photos': photos,
        })
        print(num, 'shows', len(photos), 'photos, cover', f'{cover:02d}')

    for num in sorted(EXTRA):
        order = ORDER[num]
        assert len(set(order)) == len(order), (num, order)
        photos = build_photos(num, order)
        props.append({'num': num, 'listingId': None, 'show': True, 'city': EXTRA_CITY,
                      **EXTRA[num], 'auth': None, 'photos': photos})
        print(num, '(' + EXTRA_CITY + ') shows', len(photos), 'photos, cover', f'{order[0]:02d}')

    # The MG² photo is 103-08, 103's bathroom, in all three places (his pick, demo v14).
    mg = Image.open(source('103', 8))
    mw, mh = save(mg, OUT / 'mg2.webp', 1920, 86)

    sw, sh = save(Image.open(DEMO / 'london' / 'skyline.webp'), OUT / 'skyline.webp', None, 86)
    kb = Image.open(DEMO / 'kitchen' / 'before-aligned.jpg')
    ka = Image.open(DEMO / 'kitchen' / 'after-aligned.jpg')
    assert kb.size == ka.size, (kb.size, ka.size)
    kw, kh = save(kb, OUT / 'kitchen-before.webp', None, 86)
    save(ka, OUT / 'kitchen-after.webp', None, 86)

    # The founder photo is a transparent avatar cut-out; the press kit shows it on the
    # soft grey (#f3f3f3) tile, so it is flattened onto that, as in the demo.
    face = Image.open(DEMO / 'repo' / 'michael.webp').convert('RGBA')
    bg = Image.new('RGBA', face.size, (243, 243, 243, 255))
    bg.alpha_composite(face)
    fw, fh = save(bg, OUT / 'michael.webp', None, 84)

    # The link-preview image: the white wordmark on black, from the repo's own
    # logo (public/logo-tesla-2048w.png, iris on transparent: only its alpha is
    # used). Not the skyline: its usage rights are unchecked.
    logo = Image.open(REPO / 'public' / 'logo-tesla-2048w.png').convert('RGBA')
    lw = 720
    logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    og = Image.new('RGB', (1200, 630), (0, 0, 0))
    og.paste(Image.new('RGB', logo.size, (255, 255, 255)), ((1200 - lw) // 2, (630 - logo.height) // 2), logo.getchannel('A'))
    og.save(REPO / 'public' / 'og-showcase.png', optimize=True)

    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({
        '_generated': 'by scripts/showcase/prepare-images.py from the demo folder; do not edit by hand',
        'properties': props,
        'images': {
            'skyline': {'src': '/showcase/skyline.webp', 'w': sw, 'h': sh},
            'kitchenBefore': {'src': '/showcase/kitchen-before.webp', 'w': kw, 'h': kh},
            'kitchenAfter': {'src': '/showcase/kitchen-after.webp', 'w': kw, 'h': kh},
            'mg2': {'src': '/showcase/mg2.webp', 'w': mw, 'h': mh},
            'founder': {'src': '/showcase/michael.webp', 'w': fw, 'h': fh},
        },
    }, indent=2, ensure_ascii=False) + '\n')
    total = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file())
    print('wrote', DATA.relative_to(REPO), '| public/showcase', round(total / 1e6, 1), 'MB')


if __name__ == '__main__':
    main()
