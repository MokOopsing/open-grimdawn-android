#!/usr/bin/env python3
"""Build an isolated OGD menu patch with the full Audio-tab label."""

import argparse
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

import patch_ogd_menu_zh_cn as base

REPO = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = base.DEFAULT_INPUT
DEFAULT_OUTPUT = REPO / "build/ogd-menu-zh-cn-audio/libgrimdawn_steam.so"
AUDIO_LABEL = "音频"
EXTRA_TRANSLATIONS = {
    "Rumble Mode": "震动",
    "Rumble Strength": "震动强度",
}
TRANSLATIONS = {
    **base.TRANSLATIONS,
    "Audio": AUDIO_LABEL,
    **EXTRA_TRANSLATIONS,
}

PT_LOAD = 1
PF_X = 1
SHT_RELA = 4
SHT_REL = 9
SHT_ANDROID_RELR = 0x6FFFFF00


def _virtual_address_for_file_offset(image: base.ElfImage, offset: int) -> int:
    for header in image.program_headers:
        if header[0] != PT_LOAD:
            continue
        file_start, virtual_start, file_size = header[2], header[3], header[5]
        if file_start <= offset < file_start + file_size:
            return virtual_start + offset - file_start
    raise ValueError(f"File offset is not inside a load segment: 0x{offset:x}")


def _file_offsets_for_virtual_address(
    image: base.ElfImage, address: int, size: int = 1
) -> list[int]:
    offsets = []
    for header in image.program_headers:
        if header[0] != PT_LOAD:
            continue
        file_offset, virtual_address, file_size = header[2], header[3], header[5]
        if virtual_address <= address and address + size <= virtual_address + file_size:
            offsets.append(file_offset + address - virtual_address)
    return offsets


def _relr_locations(image: base.ElfImage) -> set[int]:
    section = image.sections.get(".relr.dyn")
    if section is None or section[1] != SHT_ANDROID_RELR or section[5] % 8:
        raise ValueError("Expected the pinned ELF's Android RELR table")
    locations = set()
    cursor = 0
    for offset in range(section[4], section[4] + section[5], 8):
        entry = struct.unpack_from("<Q", image.data, offset)[0]
        if entry & 1 == 0:
            if entry % 8:
                raise ValueError(f"Unaligned RELR address: 0x{entry:x}")
            cursor = entry
            locations.add(cursor)
            cursor += 8
            continue
        bitmap = entry >> 1
        for bit in range(63):
            if bitmap & (1 << bit):
                locations.add(cursor + bit * 8)
        cursor += 63 * 8
    return locations


def _find_audio_pointer(image: base.ElfImage) -> tuple[int, int]:
    rodata = image.sections.get(".rodata")
    if rodata is None:
        raise ValueError("Pinned ELF has no .rodata section")
    literal = b"Audio\0"
    start, end = rodata[4], rodata[4] + rodata[5]
    matches = []
    cursor = start
    while True:
        offset = image.data.find(literal, cursor, end)
        if offset < 0:
            break
        matches.append(offset)
        cursor = offset + 1
    if len(matches) != 1:
        raise ValueError(f"Expected one Audio literal, found {len(matches)}")

    audio_address = _virtual_address_for_file_offset(image, matches[0])
    pointer_bytes = struct.pack("<Q", audio_address)
    pointer_offsets = []
    cursor = 0
    while True:
        offset = image.data.find(pointer_bytes, cursor)
        if offset < 0:
            break
        pointer_offsets.append(offset)
        cursor = offset + 1
    if len(pointer_offsets) != 1 or pointer_offsets[0] % 8:
        raise ValueError(
            f"Expected one aligned pointer to Audio, found {len(pointer_offsets)}"
        )

    pointer_offset = pointer_offsets[0]
    pointer_address = _virtual_address_for_file_offset(image, pointer_offset)
    pointer_section = next(
        (
            name
            for name, section in image.sections.items()
            if section[4] <= pointer_offset < section[4] + section[5]
        ),
        None,
    )
    if pointer_section != ".data.rel.ro":
        raise ValueError(
            f"Audio pointer is in unexpected section: {pointer_section!r}"
        )
    if pointer_address not in _relr_locations(image):
        raise ValueError("Audio pointer is not covered by the pinned ELF's RELR table")

    for section in image.raw_sections:
        if section[1] not in (SHT_RELA, SHT_REL):
            continue
        entry_size = section[9] or (24 if section[1] == SHT_RELA else 16)
        for offset in range(section[4], section[4] + section[5], entry_size):
            relocation_address = struct.unpack_from("<Q", image.data, offset)[0]
            if relocation_address == pointer_address:
                raise ValueError("Audio pointer has an additional REL/RELA relocation")
    return pointer_offset, audio_address


def _direct_code_references(image: base.ElfImage, target: int) -> list[int]:
    references = []
    for header in image.program_headers:
        if header[0] != PT_LOAD or not header[1] & PF_X:
            continue
        file_offset, virtual_address, file_size = header[2], header[3], header[5]
        for relative_offset in range(0, file_size - 3, 4):
            instruction = struct.unpack_from(
                "<I", image.data, file_offset + relative_offset
            )[0]
            address = virtual_address + relative_offset
            if instruction & 0x9F000000 == 0x10000000:
                immediate = base.sign_extend(
                    ((instruction >> 29) & 3) | (((instruction >> 5) & 0x7FFFF) << 2),
                    21,
                )
                if address + immediate == target:
                    references.append(address)
            if instruction & 0x9F000000 != 0x90000000:
                continue

            immediate = base.sign_extend(
                ((instruction >> 29) & 3) | (((instruction >> 5) & 0x7FFFF) << 2),
                21,
            )
            page = (address & ~0xFFF) + (immediate << 12)
            base_register = instruction & 0x1F
            for lookahead in range(1, 5):
                next_offset = relative_offset + lookahead * 4
                if next_offset + 4 > file_size:
                    break
                following = struct.unpack_from(
                    "<I", image.data, file_offset + next_offset
                )[0]
                if (
                    following & 0xFF000000 == 0x91000000
                    and (following >> 5) & 0x1F == base_register
                ):
                    shift = 12 if following & (1 << 22) else 0
                    addend = ((following >> 10) & 0xFFF) << shift
                    if page + addend == target:
                        references.append(address)
    return references


def _glyph_ranges() -> tuple[int, ...]:
    codepoints = set(range(0x20, 0x7F))
    codepoints.update(
        ord(character)
        for translated in TRANSLATIONS.values()
        for character in translated
    )
    if any(codepoint <= 0 or codepoint > 0xFFFF for codepoint in codepoints):
        raise ValueError("Menu glyphs must fit in ImGui's 16-bit ImWchar")

    ranges: list[int] = []
    for codepoint in sorted(codepoints):
        if ranges and codepoint == ranges[-1] + 1:
            ranges[-1] = codepoint
        else:
            ranges.extend((codepoint, codepoint))
    ranges.append(0)
    return tuple(ranges)


def patch_library(source: Path, output: Path) -> None:
    if source.resolve() == output.resolve():
        raise ValueError("Output must be different from the extracted input library")
    original = base.ElfImage(source.read_bytes())
    pointer_offset, audio_address = _find_audio_pointer(original)
    direct_references = _direct_code_references(original, audio_address)
    if direct_references:
        addresses = ", ".join(f"0x{address:x}" for address in direct_references)
        raise ValueError(f"Audio also has direct code references: {addresses}")

    with TemporaryDirectory() as temporary_directory:
        intermediate = Path(temporary_directory) / "translated-base.so"
        base.patch_library(source, intermediate)
        image = base.ElfImage(intermediate.read_bytes())

    extra_labels = sum(
        image.replace_rodata_literal(original, translated)
        for original, translated in EXTRA_TRANSLATIONS.items()
    )

    old_segment = image.program_headers[-1]
    if old_segment[0] != PT_LOAD or not old_segment[1] & PF_X:
        raise ValueError("Expected the base menu patcher's appended executable segment")
    old_header_size = image.phnum * image.phentsize
    old_ranges = struct.pack(
        f"<{len(base.menu_glyph_ranges())}H", *base.menu_glyph_ranges()
    )
    old_code_size = old_segment[5] - old_header_size - len(old_ranges)
    if old_code_size <= 0:
        raise ValueError("Could not determine the base menu trampoline size")
    code_file_offset = old_segment[2] + old_header_size
    code_address = old_segment[3] + old_header_size
    old_range_address = code_address + old_code_size

    adr_sites = []
    for offset in range(0, old_code_size, 4):
        instruction = struct.unpack_from(
            "<I", image.data, code_file_offset + offset
        )[0]
        if instruction & 0x9F00001F != 0x10000003:
            continue
        immediate = base.sign_extend(
            ((instruction >> 29) & 3) | (((instruction >> 5) & 0x7FFFF) << 2),
            21,
        )
        adr_sites.append((offset, code_address + offset + immediate))
    if len(adr_sites) != 1 or adr_sites[0][1] != old_range_address:
        raise ValueError(f"Unexpected base glyph-range ADR sites: {adr_sites!r}")

    ranges = _glyph_ranges()
    range_data = struct.pack(f"<{len(ranges)}H", *ranges)
    extension_data = range_data + AUDIO_LABEL.encode("utf-8") + b"\0"
    new_range_address = image.add_executable_segment(b"", extension_data)
    audio_label_address = new_range_address + len(range_data)

    adr_offset = code_file_offset + adr_sites[0][0]
    adr_address = code_address + adr_sites[0][0]
    new_adr = base.adr_instruction(adr_address, new_range_address, register=3)
    struct.pack_into("<I", image.data, adr_offset, new_adr)
    struct.pack_into("<Q", image.data, pointer_offset, audio_label_address)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(image.data)
    print(f"Added {extra_labels} additional translated rumble labels")
    print("Redirected the Audio tab pointer to the appended 音频 string")
    print(f"Wrote {output} ({output.stat().st_size} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    patch_library(args.input, args.output)


if __name__ == "__main__":
    main()
