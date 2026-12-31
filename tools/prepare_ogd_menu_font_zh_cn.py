#!/usr/bin/env python3
"""Create an stb-compatible subset font from Android's Noto Sans CJK TTC."""

import argparse
from pathlib import Path

from patch_ogd_menu_zh_cn import TRANSLATIONS

REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = REPO / "fonts/ogd-menu-cjk-zh-cn.otf"

FONT_NAMES = {
    1: "OGD Menu CJK",
    2: "Regular",
    3: "1.0",
    4: "OGD Menu CJK Regular",
    6: "OGDMenuCJK-Regular",
    16: "OGD Menu CJK",
    17: "Regular",
}


def make_subset(source: Path, output: Path) -> None:
    try:
        from fontTools.cffLib.CFF2ToCFF import convertCFF2ToCFF
        from fontTools.subset import Options, Subsetter
        from fontTools.ttLib import TTCollection
        from fontTools.varLib.instancer import instantiateVariableFont
    except ImportError as error:
        raise SystemExit(
            "Font conversion requires fontTools; install "
            f"tools/requirements-fonttools-zh-cn.txt ({error})"
        ) from error

    if source.resolve() == output.resolve():
        raise ValueError("Output must not overwrite the source font collection")

    collection = TTCollection(str(source))
    if len(collection.fonts) < 3:
        raise ValueError("Expected a Noto Sans CJK collection with a Simplified Chinese face")
    font = collection.fonts[2]
    family = font["name"].getDebugName(1)
    if family != "Noto Sans CJK SC" or "CFF2" not in font:
        raise ValueError(
            f"Expected the CFF2 Simplified Chinese face, found {family!r}"
        )

    if "fvar" in font:
        defaults = {
            axis.axisTag: axis.defaultValue
            for axis in font["fvar"].axes
        }
        instantiateVariableFont(font, defaults, inplace=True)

    codepoints = set(range(0x20, 0x7F))
    codepoints.update(
        ord(character)
        for label in TRANSLATIONS.values()
        for character in label
    )
    options = Options()
    options.hinting = False
    options.layout_features = []
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14, 16, 17]
    subsetter = Subsetter(options=options)
    subsetter.populate(unicodes=codepoints)
    subsetter.subset(font)

    cmap = font.getBestCmap()
    missing = sorted(
        codepoint
        for codepoint in codepoints
        if codepoint > 0x7F and codepoint not in cmap
    )
    if missing:
        raise ValueError(
            "Source font is missing menu codepoints: "
            + ", ".join(f"U+{codepoint:04X}" for codepoint in missing)
        )

    convertCFF2ToCFF(font)
    for record in font["name"].names:
        replacement = FONT_NAMES.get(record.nameID)
        if replacement is not None:
            record.string = replacement.encode(record.getEncoding())

    font.recalcBBoxes = False
    font.recalcTimestamp = False
    output.parent.mkdir(parents=True, exist_ok=True)
    font.save(output)
    print(
        f"Wrote {output} ({output.stat().st_size} bytes, "
        f"{len(font.getGlyphOrder())} glyphs)"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="NotoSansCJK-Regular.ttc from the device",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    make_subset(args.input, args.output)


if __name__ == "__main__":
    main()
