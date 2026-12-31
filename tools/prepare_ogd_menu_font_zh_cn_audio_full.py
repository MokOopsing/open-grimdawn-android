#!/usr/bin/env python3
"""Create the CJK font subset for the full-label OGD menu variant."""

from pathlib import Path
import sys

TOOLS = str(Path(__file__).resolve().parent)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import patch_ogd_menu_zh_cn_audio_full as patch
import prepare_ogd_menu_font_zh_cn as generator

REPO = Path(__file__).resolve().parents[1]
generator.TRANSLATIONS = patch.TRANSLATIONS
generator.DEFAULT_OUTPUT = REPO / "fonts/ogd-menu-cjk-zh-cn-audio-full.otf"


if __name__ == "__main__":
    generator.main()
