#!/usr/bin/env python3
"""Generate responsive, web-optimized image variants.

Reads every supported image in raw-images/ and writes AVIF, WebP and JPEG
versions at several widths into ready-images/. Source images are never
upscaled. Run with: python3 resize_images.py
"""

import argparse
from pathlib import Path

from PIL import Image, ImageOps

# --- Configuration ---------------------------------------------------------
ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw-images"
OUT_DIR = ROOT / "ready-images"

WIDTHS = [400, 800, 1400, 2200]

# Quality profiles, selected via a CLI flag (see README.md).
PROFILES = {
    "low":  {"jpeg": 75,  "webp": 75,  "avif": 50,  "lossless": False},
    "mid":  {"jpeg": 80,  "webp": 80,  "avif": 55,  "lossless": False},
    "high": {"jpeg": 85,  "webp": 82,  "avif": 60,  "lossless": False},
    "none": {"jpeg": 100, "webp": 100, "avif": 100, "lossless": True},
}
DEFAULT_PROFILE = "mid"

INPUT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".tiff", ".bmp", ".gif"}

# Used only in the generated <picture> snippet.
URL_PREFIX = "/ready-images"  # where the files live relative to your site root
SIZES_ATTR = "(max-width: 800px) 100vw, (max-width: 1400px) 80vw, 1400px"
# ---------------------------------------------------------------------------


def human_size(num_bytes):
    kb = num_bytes / 1024
    return f"{kb:.0f} KB" if kb < 1024 else f"{kb / 1024:.1f} MB"


def has_alpha(img):
    return img.mode in ("RGBA", "LA") or (
        img.mode == "P" and "transparency" in img.info
    )


def process_image(path, cfg):
    """Resize one source image into every width x format. Returns metadata."""
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)  # honor EXIF rotation, then drop metadata

    orig_w, orig_h = img.size
    transparent = has_alpha(img)
    base = img.convert("RGBA") if transparent else img.convert("RGB")

    stem = path.stem
    # Cap at the original width (never upscale) and drop duplicate widths.
    widths = sorted({min(w, orig_w) for w in WIDTHS})

    print(f"\n{path.name}  ({orig_w}x{orig_h}{', alpha' if transparent else ''})")

    for w in widths:
        h = round(orig_h * w / orig_w)
        resized = base.resize((w, h), Image.Resampling.LANCZOS)

        avif_path = OUT_DIR / f"{stem}-{w}.avif"
        webp_path = OUT_DIR / f"{stem}-{w}.webp"
        if cfg["lossless"]:
            resized.save(avif_path, format="AVIF", quality=100)
            resized.save(webp_path, format="WEBP", lossless=True,
                         quality=100, method=6)
        else:
            resized.save(avif_path, format="AVIF", quality=cfg["avif"])
            resized.save(webp_path, format="WEBP", quality=cfg["webp"], method=6)

        if transparent:
            jpeg_src = Image.new("RGB", resized.size, (255, 255, 255))
            jpeg_src.paste(resized, mask=resized.split()[-1])  # flatten onto white
        else:
            jpeg_src = resized
        jpeg_path = OUT_DIR / f"{stem}-{w}.jpg"
        jpeg_src.save(
            jpeg_path,
            format="JPEG",
            quality=cfg["jpeg"],
            subsampling=0 if cfg["lossless"] else -1,  # 4:4:4 vs codec default
            progressive=True,
            optimize=True,
        )

        for p in (avif_path, webp_path, jpeg_path):
            print(f"  {p.name:<30} {human_size(p.stat().st_size)}")

    return {"stem": stem, "widths": widths, "orig_w": orig_w, "orig_h": orig_h}


def picture_snippet(meta):
    """Build a drop-in responsive <picture> element for one image."""
    stem, widths = meta["stem"], meta["widths"]
    largest = widths[-1]
    height = round(meta["orig_h"] * largest / meta["orig_w"])

    def srcset(ext):
        return ", ".join(f"{URL_PREFIX}/{stem}-{w}.{ext} {w}w" for w in widths)

    return (
        "<picture>\n"
        f'  <source type="image/avif" srcset="{srcset("avif")}" sizes="{SIZES_ATTR}">\n'
        f'  <source type="image/webp" srcset="{srcset("webp")}" sizes="{SIZES_ATTR}">\n'
        f'  <img src="{URL_PREFIX}/{stem}-{largest}.jpg" srcset="{srcset("jpg")}"\n'
        f'       sizes="{SIZES_ATTR}" width="{largest}" height="{height}"\n'
        f'       loading="lazy" decoding="async" alt="">\n'
        "</picture>"
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate responsive AVIF/WebP/JPEG image variants "
                    "from raw-images/ into ready-images/.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--low", dest="profile", action="store_const", const="low",
                       help="smallest files (JPEG 75 / WebP 75 / AVIF 50)")
    group.add_argument("--mid", dest="profile", action="store_const", const="mid",
                       help="balanced, default (JPEG 80 / WebP 80 / AVIF 55)")
    group.add_argument("--high", dest="profile", action="store_const", const="high",
                       help="conservative quality (JPEG 85 / WebP 82 / AVIF 60)")
    group.add_argument("--no-compress", dest="profile", action="store_const",
                       const="none",
                       help="lossless WebP/AVIF + JPEG 100 (archival, large files)")
    parser.set_defaults(profile=DEFAULT_PROFILE)
    return parser.parse_args()


def main():
    args = parse_args()
    cfg = PROFILES[args.profile]

    if not RAW_DIR.is_dir():
        print(f"No raw-images/ directory found at {RAW_DIR}")
        return
    OUT_DIR.mkdir(exist_ok=True)

    label = "no-compress (lossless)" if args.profile == "none" else args.profile
    print(f"Compression profile: {label}")

    files = sorted(p for p in RAW_DIR.iterdir() if p.is_file())
    sources = [p for p in files if p.suffix.lower() in INPUT_EXTENSIONS]
    skipped = [p.name for p in files if p.suffix.lower() not in INPUT_EXTENSIONS]

    if not sources:
        print(f"No supported images found in {RAW_DIR}/")
        return

    results = []
    for path in sources:
        try:
            results.append(process_image(path, cfg))
        except Exception as exc:  # keep going if one image is corrupt
            print(f"\n{path.name}  ! failed: {exc}")

    if skipped:
        print(f"\nSkipped non-image files: {', '.join(skipped)}")

    if results:
        print("\n" + "=" * 64)
        print("Ready-to-paste responsive markup (one <picture> per image):")
        for meta in results:
            print()
            print(picture_snippet(meta))


if __name__ == "__main__":
    main()
