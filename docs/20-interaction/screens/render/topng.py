import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
S = 4
tiles = []
for f in sorted(glob.glob(src + '/*.pbm')):
    rows = open(f).read().split('\n')[2:66]
    im = Image.new('RGB', (128*S, 64*S), (10, 10, 10))
    d = ImageDraw.Draw(im)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == '1':
                d.rectangle([x*S, y*S, x*S+S-2, y*S+S-2], fill=(235, 238, 240))
    name = os.path.basename(f)[:-4]
    im.save(f'{dst}/{name}.png'); tiles.append((name, im))
cols = 3; pad = 24; lab = 22
W = cols*(128*S+pad)+pad; Hh = ((len(tiles)+cols-1)//cols)*(64*S+pad+lab)+pad
sheet = Image.new('RGB', (W, Hh), (29, 28, 26)); d = ImageDraw.Draw(sheet)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
except: font = None
for i, (n, im) in enumerate(tiles):
    x = pad + (i % cols)*(128*S+pad); y = pad + (i//cols)*(64*S+pad+lab)
    d.text((x, y), n, fill=(242, 240, 234), font=font)
    sheet.paste(im, (x, y+lab))
sheet.save(f'{dst}/00-all-screens.png')
