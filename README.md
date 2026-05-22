# image-resizer

Generates responsive, web-optimized image variants. Drop source images into
`raw-images/`, run the script, and get AVIF + WebP + JPEG versions at multiple
widths in `ready-images/`.

## Setup

Requires Python 3.9+ and Pillow 11.3+ (native AVIF + WebP support).

```bash
pip3 install -r requirements.txt
```

## Usage

```bash
python3 resize_images.py            # default profile: --mid
python3 resize_images.py --high
python3 resize_images.py --low
python3 resize_images.py --no-compress
```

Processes every supported image in `raw-images/`
(`.jpg .jpeg .png .webp .avif .tiff .bmp .gif`). Output goes to `ready-images/`,
overwriting any existing variant. Source images are **never upscaled** — a width
larger than the original is capped to the original.

## Compression profiles

Each profile is a set of quality values for the three output formats. AVIF's
quality scale differs from JPEG/WebP, so its numbers look lower for equivalent
visual quality. Edit the `PROFILES` dict in `resize_images.py` to fine-tune.

| Flag            | JPEG | WebP | AVIF | Use for |
|-----------------|------|------|------|---------|
| `--low`         | 75   | 75   | 50   | Smallest files; very slight detail softening on close zoom. |
| `--mid` (default) | 80 | 80   | 55   | Balanced — visually indistinguishable from the original for photos. Recommended. |
| `--high`        | 85   | 82   | 60   | Conservative; matches a typical original's quality (JPEG fallback barely shrinks). |
| `--no-compress` | 100  | lossless | lossless | Archival only. Truly lossless WebP/AVIF — files can be **larger than the source** (multiple MB). Not for web serving. |

Why JPEG barely shrinks: a source `.jpg` is already lossy-compressed, so
re-encoding it to JPEG at similar quality yields a similar size. The real
savings come from AVIF/WebP, which are far better codecs — a modern browser
downloads those, not the JPEG. The JPEG is only a fallback for old browsers.

## Output

Widths: **400 / 800 / 1400 / 2200 px**. Three formats each, named
`{source-name}-{width}.{avif|webp|jpg}` — e.g. `birthday-gift-800.webp`.

## Using the images (Next.js static export)

With `output: 'export'`, `next/image`'s optimizer is disabled and a custom
loader can only return one format — so it can't do the AVIF→WebP→JPEG fallback.
Use the native `<picture>` element instead; the script prints a ready-to-paste
snippet per image after each run.

To use it in JSX: rename `srcset` → `srcSet`, self-close `<img ... />`, and copy
`ready-images/` into your site's `public/` folder so the `/ready-images/...`
URLs resolve. Adjust `URL_PREFIX` and `SIZES_ATTR` at the top of the script to
match your layout.

## Sample image

`raw-images/` ships with a sample photo by Untung Bekti Nugroho
([Unsplash](https://unsplash.com/photos/6Aa4EeZTdqw)), used under the
[Unsplash License](https://unsplash.com/license). Delete it and add your own
images to get started.

The `ready-images/` folder is generated output and is git-ignored — run the
script to (re)create it.

## License

Released under the [MIT License](LICENSE).
