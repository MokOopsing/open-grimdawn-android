#!/usr/bin/env python3
"""Build a separate OGD menu patch with the full 震动模式 label."""

import argparse
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

import patch_ogd_menu_zh_cn as elf_tools
import patch_ogd_menu_zh_cn_audio as audio_variant

REPO = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = audio_variant.DEFAULT_INPUT
DEFAULT_OUTPUT = REPO / "build/ogd-menu-zh-cn-audio-full/libgrimdawn_steam.so"
MODE_LABEL = "震动模式"
TRANSLATIONS = {
    **audio_variant.TRANSLATIONS,
    "Rumble Mode": MODE_LABEL,
}


def _find_literal(image: elf_tools.ElfImage, literal: str) -> tuple[int, int]:
    section = image.sections.get(".rodata")
    if section is None:
        raise ValueError("Pinned ELF has no .rodata section")
    needle = literal.encode("utf-8") + b"\0"
    start, end = section[4], section[4] + section[5]
    offsets = []
    cursor = start
    while True:
        offset = image.data.find(needle, cursor, end)
        if offset < 0:
            break
        offsets.append(offset)
        cursor = offset + 1
    if len(offsets) != 1:
        raise ValueError(f"Expected one {literal!r} literal, found {len(offsets)}")
    offset = offsets[0]
    address = next(
        (
            header[3] + offset - header[2]
            for header in image.program_headers
            if header[0] == elf_tools.PT_LOAD
            and header[2] <= offset < header[2] + header[5]
        ),
        None,
    )
    if address is None:
        raise ValueError(f"{literal!r} is not in a file-backed load segment")
    return offset, address


def _find_adrp_add(
    image: elf_tools.ElfImage, site: int, expected_target: int
) -> tuple[int, int, int]:
    offset = image.file_offset(site, 20)
    adrp = struct.unpack_from("<I", image.data, offset)[0]
    if adrp & 0x9F000000 != 0x90000000:
        raise ValueError(f"Expected ADRP at 0x{site:x}")
    immediate = elf_tools.sign_extend(
        ((adrp >> 29) & 3) | (((adrp >> 5) & 0x7FFFF) << 2), 21
    )
    page = (site & ~0xFFF) + (immediate << 12)
    base_register = adrp & 0x1F
    matches = []
    for lookahead in range(1, 5):
        add_offset = offset + lookahead * 4
        following = struct.unpack_from("<I", image.data, add_offset)[0]
        if (
            following & 0xFF000000 != 0x91000000
            or (following >> 5) & 0x1F != base_register
        ):
            continue
        shift = 12 if following & (1 << 22) else 0
        addend = ((following >> 10) & 0xFFF) << shift
        if page + addend == expected_target:
            matches.append((offset, add_offset, adrp))
    if len(matches) != 1:
        raise ValueError(
            f"Expected one ADRP+ADD pair for Rumble Mode at 0x{site:x}, "
            f"found {len(matches)}"
        )
    return matches[0]


def _retarget_adrp_add(
    image: elf_tools.ElfImage,
    site: int,
    adrp_offset: int,
    add_offset: int,
    adrp_word: int,
    target: int,
) -> None:
    page_delta = ((target & ~0xFFF) - (site & ~0xFFF)) // 0x1000
    if not -(1 << 20) <= page_delta < (1 << 20):
        raise ValueError(f"New Rumble Mode string is out of ADRP range: 0x{target:x}")
    encoded = page_delta & 0x1FFFFF
    adrp_word = (
        adrp_word & ~((3 << 29) | (0x7FFFF << 5))
    ) | ((encoded & 3) << 29) | (((encoded >> 2) & 0x7FFFF) << 5)
    struct.pack_into("<I", image.data, adrp_offset, adrp_word)

    add_word = struct.unpack_from("<I", image.data, add_offset)[0]
    low_offset = target & 0xFFF
    add_word = (add_word & ~((0xFFF << 10) | (1 << 22))) | (low_offset << 10)
    struct.pack_into("<I", image.data, add_offset, add_word)


def patch_library(source: Path, output: Path) -> None:
    if source.resolve() == output.resolve():
        raise ValueError("Output must be different from the extracted input library")
    original = elf_tools.ElfImage(source.read_bytes())
    old_literal, old_address = _find_literal(original, "Rumble Mode")
    references = audio_variant._direct_code_references(original, old_address)
    if len(references) != 1:
        raise ValueError(
            f"Expected one direct Rumble Mode reference, found {len(references)}"
        )
    reference = references[0]
    adrp_offset, add_offset, adrp_word = _find_adrp_add(
        original, reference, old_address
    )

    required = {ord(character) for character in MODE_LABEL}
    available = set(range(0x20, 0x7F))
    available.update(
        ord(character)
        for translated in audio_variant.TRANSLATIONS.values()
        for character in translated
    )
    if not required <= available:
        raise ValueError("The full rumble label requires new glyph ranges")

    with TemporaryDirectory() as temporary_directory:
        intermediate = Path(temporary_directory) / "audio-variant.so"
        audio_variant.patch_library(source, intermediate)
        image = elf_tools.ElfImage(intermediate.read_bytes())

    if (
        image.data[old_literal:old_literal + len("震动".encode("utf-8")) + 1]
        != "震动\0".encode("utf-8")
    ):
        raise ValueError("The base Audio variant did not patch Rumble Mode in place")

    label_address = image.add_executable_segment(
        b"", MODE_LABEL.encode("utf-8") + b"\0"
    )
    if image.file_offset(reference, 4) != adrp_offset:
        raise ValueError("The Rumble Mode ADRP instruction moved unexpectedly")
    _retarget_adrp_add(
        image, reference, adrp_offset, add_offset, adrp_word, label_address
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(image.data)
    print(f"Retargeted the Rumble Mode ADRP+ADD reference at 0x{reference:x}")
    print(f"Wrote {output} ({output.stat().st_size} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    patch_library(args.input, args.output)


if __name__ == "__main__":
    main()
