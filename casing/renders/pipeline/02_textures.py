#!/usr/bin/python3
"""Step 2: composite the layer masks into PBR textures for each face of the board.

Model of the board surface (thicknesses are typical JLC values, not measured):
  laminate (FR4) .......................... z = 0
  copper (1 oz outer) ..................... +35 um, its edges rounded by the mask flowing over them
  solder mask (LPI) ....................... ~25 um over laminate, ~12 um over copper (it levels)
  ENIG on exposed pads .................... +0.1 um gold over ~4 um nickel: colour only
  silkscreen (epoxy ink) .................. +15 um on top of mask, clipped back from mask openings
  reflowed solder where paste is printed .. low dome up to ~60 um (only for assembled renders)

Outputs (casing/renders/work/): {F,B}_base.png (sRGB), {F,B}_rough.png, {F,B}_metal.png,
{F,B}_normal.png (OpenGL convention, +Y up), {F,B}_height.png (16-bit, 0..100 um).
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(os.path.join(HERE, "..", "work"))
meta = json.load(open(os.path.join(WORK, "board.json")))
PPM = meta["px_per_mm"]
PW, PH = meta["raster"]
UM = PPM / 1000.0  # px per micron, horizontally
rng = np.random.default_rng(7)

FINISH = os.environ.get("PAD_FINISH", "ENIG")  # ENIG or HASL


def load(name):
    return np.asarray(Image.open(os.path.join(WORK, f"layer_{name}.png")), dtype=np.float32) / 255.0


def blur(a, um):
    return ndimage.gaussian_filter(a, sigma=max(um * UM, 0.3))


def srgb(c):
    """linear -> sRGB 8 bit"""
    c = np.clip(c, 0, 1)
    c = np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)
    return (c * 255 + 0.5).astype(np.uint8)


def lin(hexstr):
    v = np.array([int(hexstr[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def noise(scale_px, amp):
    n = rng.standard_normal((PH // 8 + 2, PW // 8 + 2)).astype(np.float32)
    n = ndimage.gaussian_filter(n, scale_px / 8)
    n /= (n.std() + 1e-6)
    return ndimage.zoom(n, 8, order=1)[:PH, :PW] * amp


# holes: drawn so the texture is empty laminate-coloured where the mesh is cut anyway
holes = Image.new("L", (PW, PH), 0)
d = ImageDraw.Draw(holes)
for h in meta["drills"]:
    r = h["d"] / 2 * PPM
    d.ellipse([h["x"] * PPM - r, h["y"] * PPM - r, h["x"] * PPM + r, h["y"] * PPM + r], fill=255)
holes = np.asarray(holes, dtype=np.float32) / 255
vias = Image.new("L", (PW, PH), 0)
d = ImageDraw.Draw(vias)
for h in meta["drills"]:
    if h["ref"] == "via":
        r = h["d"] / 2 * PPM
        d.ellipse([h["x"] * PPM - r, h["y"] * PPM - r, h["x"] * PPM + r, h["y"] * PPM + r], fill=255)
vias = np.asarray(vias, dtype=np.float32) / 255

# mask colours (linear). Black LPI mask is not pure black: it reads as very dark warm grey,
# a touch lighter and greyer where it lies on copper.
MASK_ON_FR4 = lin("#131415")
MASK_ON_CU = lin("#1b1b1b")
SILK = lin("#e6e4dc")       # white epoxy ink is slightly warm, never pure white
ENIG = np.array([0.94, 0.73, 0.40])   # gold, metallic F0 (linear)
HASL = np.array([0.80, 0.80, 0.80])
SOLDER = np.array([0.72, 0.72, 0.73])  # SAC305 after reflow, dull silver
FR4_RAW = lin("#8c8a62")

large_n = noise(1.2 * PPM, 1.0)    # mm-scale ink thickness variation
fine_n = noise(0.08 * PPM, 1.0)    # 80 um orange-peel of the mask

for side in ("F", "B"):
    cu = load(f"{side}_Cu")
    opening = load(f"{side}_Mask")
    silk = load(f"{side}_SilkS") * (1 - ndimage.binary_dilation(opening > 0.5, iterations=int(0.1 * PPM)))
    paste = load(f"{side}_Paste")
    pad = np.clip(cu * opening, 0, 1)          # exposed copper
    mask = 1 - opening
    cu_soft = blur(cu, 30)                     # mask flowing over trace edges

    # ---- height in microns
    hgt = 35 * cu_soft + mask * (25 - 13 * cu_soft) + 15 * blur(silk, 12)
    hgt += mask * (0.3 * large_n + 0.25 * fine_n)
    hgt -= 30 * blur(vias, 40) * mask          # tented via: mask sags into the hole
    solder = blur(paste * pad, 60)
    hgt = hgt + 45 * np.sqrt(np.clip(solder, 0, 1)) * pad  # reflowed solder dome on SMD pads
    hgt = np.where(holes > 0.5, 0, hgt)

    # ---- base colour
    mcol = MASK_ON_FR4[None, None, :] * (1 - cu_soft[..., None]) + MASK_ON_CU[None, None, :] * cu_soft[..., None]
    mcol = mcol * (1 + 0.015 * large_n[..., None])
    padcol = ENIG if FINISH == "ENIG" else HASL
    pcol = padcol[None, None, :] * (1 - solder[..., None]) + SOLDER[None, None, :] * solder[..., None]
    base = mcol * mask[..., None] + pcol * pad[..., None] + FR4_RAW * (opening * (1 - cu))[..., None]
    s = np.clip(blur(silk, 6), 0, 1)[..., None]
    base = base * (1 - s) + SILK * (1 + 0.03 * fine_n[..., None]) * s

    # ---- roughness / metallic
    rough = mask * (0.36 + 0.008 * large_n + 0.015 * fine_n)  # JLC black: "not too matte or too glossy"
    rough += pad * ((0.22 if FINISH == "ENIG" else 0.16) * (1 - solder) + 0.30 * solder)
    rough += opening * (1 - cu) * 0.6
    rough = rough * (1 - s[..., 0]) + 0.72 * s[..., 0]
    metal = pad * (1 - s[..., 0])

    # ---- normal map from height (tangent = +x image, bitangent = up the image)
    hpx = hgt * UM                              # height in pixels
    gy, gx = np.gradient(hpx)
    n = np.dstack([-gx, gy, np.ones_like(gx)])  # image y grows downward -> flip sign for +V
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    nrm = ((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)

    Image.fromarray(srgb(base)).save(os.path.join(WORK, f"{side}_base.png"))
    Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8)).save(os.path.join(WORK, f"{side}_rough.png"))
    Image.fromarray((np.clip(metal, 0, 1) * 255).astype(np.uint8)).save(os.path.join(WORK, f"{side}_metal.png"))
    Image.fromarray(nrm).save(os.path.join(WORK, f"{side}_normal.png"))
    Image.fromarray((np.clip(hgt, 0, 100) / 100 * 65535).astype(np.uint16)).save(os.path.join(WORK, f"{side}_height.png"))
    print("textures", side)
