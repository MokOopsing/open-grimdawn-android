#!/usr/bin/env python3
"""Build a separate Chinese menu variant that defaults to the Inter font slot."""

import argparse
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

import patch_ogd_menu_zh_cn as elf_tools
import patch_ogd_menu_zh_cn_audio_full as audio_full_variant

REPO = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = audio_full_variant.DEFAULT_INPUT
DEFAULT_OUTPUT = REPO / "build/ogd-menu-zh-cn-default-inter/libgrimdawn_steam.so"

LOAD_SETTINGS = "_ZN12_GLOBAL__N_122load_settings_from_iniEv"
MENU_SETTINGS = "_ZN12_GLOBAL__N_15g_cfgE"
UI_FONT_OFFSET = 44
LOCAL_DEFAULT_STORE_OFFSET = 0x48

STORE_XZR_SW_BC_HALF_AND_UI_FONT = 0xF901167F
MOV_W11_3 = 0x5280006B
STORE_W11_UI_FONT = 0xB9022E6B


def _encode_branch(source: int, target: int) -> int:
    delta = target - source
    if delta % 4 or not -(1 << 27) <= delta < (1 << 27):
        raise ValueError(f"ARM64 branch is out of range: 0x{source:x} -> 0x{target:x}")
    return 0x14000000 | ((delta >> 2) & 0x03FFFFFF)


def _patch_default_font(image: elf_tools.ElfImage) -> None:
    load_settings, load_settings_size = image.symbol(LOAD_SETTINGS)
    site = load_settings + LOCAL_DEFAULT_STORE_OFFSET
    if site + 4 > load_settings + load_settings_size:
        raise ValueError("The expected settings initializer is outside its function")

    site_offset = image.file_offset(site, 4)
    instruction = struct.unpack_from("<I", image.data, site_offset)[0]
    if instruction != STORE_XZR_SW_BC_HALF_AND_UI_FONT:
        raise ValueError(
            f"Unexpected settings initializer at 0x{site:x}: 0x{instruction:08x}"
        )

    menu_settings, menu_settings_size = image.symbol(MENU_SETTINGS)
    if menu_settings_size < UI_FONT_OFFSET + 4:
        raise ValueError("The OGD menu settings object is smaller than expected")
    global_font_offset = image.file_offset(menu_settings + UI_FONT_OFFSET, 4)
    global_font = struct.unpack_from("<I", image.data, global_font_offset)[0]
    if global_font != 0:
        raise ValueError(f"Unexpected static ui_font default: {global_font}")
    struct.pack_into("<I", image.data, global_font_offset, 3)

    # Preserve live registers while initializing the local config before INI overrides.
    helper = struct.pack(
        "<IIII",
        STORE_XZR_SW_BC_HALF_AND_UI_FONT,
        MOV_W11_3,
        STORE_W11_UI_FONT,
        0x14000000,
    )
    helper_address = image.add_executable_segment(helper, b"")
    helper_offset = image.file_offset(helper_address + 12, 4)
    struct.pack_into(
        "<I",
        image.data,
        helper_offset,
        _encode_branch(helper_address + 12, site + 4),
    )
    struct.pack_into("<I", image.data, site_offset, _encode_branch(site, helper_address))


def patch_library(source: Path, output: Path) -> None:
    if source.resolve() == output.resolve():
        raise ValueError("Output must be different from the extracted input library")

    with TemporaryDirectory() as temporary_directory:
        intermediate = Path(temporary_directory) / "audio-full-variant.so"
        audio_full_variant.patch_library(source, intermediate)
        image = elf_tools.ElfImage(intermediate.read_bytes())

    _patch_default_font(image)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(image.data)
    print(f"Patched the first-install UI font default to Inter (index 3)")
    print(f"Wrote {output} ({output.stat().st_size} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    patch_library(args.input, args.output)


if __name__ == "__main__":
    main()
