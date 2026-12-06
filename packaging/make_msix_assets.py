"""Generate crisp Microsoft Store MSIX visual assets from the AnY T2 app icon."""
from __future__ import annotations

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "desktop_electron" / "build" / "appx"
SOURCE_CANDIDATES = (
    ROOT / "design" / "brand" / "any-logo-t2" / "png" / "any-logo-1024.png",
    ROOT / "roundtable_preview.png",
    ROOT / "static" / "icon-192.png",
)

# Standard MSIX visual assets + unplated taskbar targetsize variants.
# Avoid .scale-* files because electron-builder's default priconfig.xml splits
# scale qualifiers into resources.scale-*.pri, which Partner Center rejects in
# single non-bundle .msix uploads.
SQUARE_ASSETS: dict[str, int] = {
    "StoreLogo.png": 50,
    "Square44x44Logo.png": 44,
    "Square44x44Logo.targetsize-48.png": 48,
    "Square44x44Logo.targetsize-48_altform-unplated.png": 48,
    "Square44x44Logo.targetsize-256.png": 256,
    "Square44x44Logo.targetsize-256_altform-unplated.png": 256,
    "SmallTile.png": 71,
    "Square150x150Logo.png": 150,
    "LargeTile.png": 310,
}

WIDE_ASSETS: dict[str, tuple[int, int, float]] = {
    "Wide310x150Logo.png": (310, 150, 0.72),
    "SplashScreen.png": (620, 300, 0.62),
}


def _find_source() -> Path:
    for candidate in SOURCE_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Cannot locate AnY icon source PNG for MSIX asset generation.")


def _fit_centered(source: Image.Image, width: int, height: int, fill_ratio: float) -> Image.Image:
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    mark_size = max(16, int(round(min(width, height) * fill_ratio)))
    mark = source.resize((mark_size, mark_size), Image.Resampling.LANCZOS)
    x = (width - mark_size) // 2
    y = (height - mark_size) // 2
    canvas.alpha_composite(mark, (x, y))
    return canvas


def main() -> None:
    src_path = _find_source()
    source = Image.open(src_path).convert("RGBA")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    expected = set(SQUARE_ASSETS) | set(WIDE_ASSETS)
    for stale in OUT_DIR.glob("*.png"):
        if stale.name not in expected:
            stale.unlink()

    for filename, size in SQUARE_ASSETS.items():
        img = source.resize((size, size), Image.Resampling.LANCZOS)
        img.save(OUT_DIR / filename, format="PNG", optimize=True)

    for filename, (width, height, ratio) in WIDE_ASSETS.items():
        img = _fit_centered(source, width, height, ratio)
        img.save(OUT_DIR / filename, format="PNG", optimize=True)

    print(f"Generated {len(SQUARE_ASSETS) + len(WIDE_ASSETS)} MSIX visual assets in {OUT_DIR} from {src_path.name}.")


if __name__ == "__main__":
    main()
