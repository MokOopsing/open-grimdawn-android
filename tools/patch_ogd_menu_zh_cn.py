#!/usr/bin/env python3
"""Patch the pinned Steam ARM64 library with fixed Simplified Chinese menu labels."""

import argparse
import hashlib
import struct
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = REPO / "arm64-v8a/libgrimdawn_steam.so"
DEFAULT_OUTPUT = REPO / "build/ogd-menu-zh-cn-independent/libgrimdawn_steam.so"
EXPECTED_SHA256 = "9bab8ae570dca911ee2c150c528a78bab677f28f620480f8e448876dcd2f1ef5"

TRANSLATIONS = {
    "Menu  [L3+R3]": "菜单[L3+R3]",
    "Display & Graphics": "显示和图形",
    "Performance & Driver": "性能和驱动",
    "Controls & Camera": "控制和镜头",
    "Audio": "音",
    "System & DLC": "系统&DLC",
    "Resume Game": "继续",
    "Launcher & Setup": "启动与设置",
    "Saved scaling.ini": "已保存",
    "Quick Profiles": "快速预设",
    "Low (30 FPS / Mali)": "低耗(30FPS/Mali)",
    "Battery (40 FPS)": "省电(40FPS)",
    "Balanced (60 FPS)": "均衡(60FPS)",
    "Max (120 Hz)": "极限120Hz",
    "Typography": "字体",
    "Original (Grim Dawn)": "原版",
    "Alegreya Sans (Recommended)": "Alegreya Sans(推荐)",
    "Atkinson Hyperlegible": "Atkinson易读",
    "UI Font": "字体",
    "Menu updates live; restart game to apply to all in-game text.": "菜单即时生效；重启应用。",
    "Upscaling & Image": "缩放与画面",
    "Render Resolution": "分辨率",
    "Native (%dx%d)": "原生(%dx%d)",
    "Restart required to apply new render resolution.": "重启后应用新分辨率",
    "Apply Resolution & Restart": "应用分辨率并重启",
    "Upscaler": "升频",
    "None (Native)": "原生",
    "SGSR v1 (Spatial)": "SGSR v1(空间)",
    "FSR 1.0 (EASU + RCAS)": "FSR1.0(EASU/RCAS)",
    "SGSR v2 (Temporal)": "SGSR v2(时域)",
    "Pairs automatically when Render Resolution is below Native.": "低于原生分辨率时自动启用",
    "OLED Grading": "OLED色彩",
    "Off (Original Gamma)": "关闭(原伽马)",
    "OLED Rich (Deband + Deep Blacks)": "OLED浓郁(去色带)",
    "Filmic ACES (High Contrast)": "Filmic ACES(高对比)",
    "Gothic Contrast (Cool Shadows)": "哥特对比(冷色阴影)",
    "Warm Torchlight (Golden Fire)": "暖烛光(金色火焰)",
    "Vibrant ARPG (Punchy Loot & Spells)": "鲜艳ARPG(强力特效)",
    "Grimdark Noir (Desaturated)": "暗黑灰调",
    "Colorblind Filter": "色盲滤镜",
    "Protanopia (Red-Weak)": "红色盲",
    "Deuteranopia (Green-Weak)": "绿色盲",
    "Tritanopia (Blue-Weak)": "蓝黄色盲",
    "Anisotropic Filtering": "各向异性过滤",
    "Game Default": "游戏默认",
    "8x Forced": "强制8x",
    "16x Forced": "16x强制",
    "RCAS Sharpening": "RCAS锐化",
    "Pre-UI Subpixel Edge AA": "界面边缘抗锯齿",
    "Emissive Bloom": "辉光",
    "2x Shadow Map Resolution (Next Launch)": "2倍阴影贴图(重启生效)",
    "Frame Pacing & Overlay": "帧率与显示",
    "FPS Cap": "帧率",
    "Uncapped (Display Max)": "不限(屏幕上限)",
    "Present Mode": "呈现模式",
    "FIFO (Standard VSync)": "FIFO(VSync)",
    "Mailbox (Low Latency)": "Mailbox(低延迟)",
    "Performance Overlay": "性能显示",
    "FPS Only": "仅FPS",
    "Full Telemetry (FPS, ms, Bat, Temp, RAM, CPU)": "完整监控(FPS/ms/电量/温度/RAM/CPU)",
    "Game Speed": "速度",
    "1.0x (Normal)": "1.0x(正常)",
    "1.25x (Brisk)": "1.25x(轻快)",
    "1.5x (Fast)": "1.5x(快)",
    "2.0x (Turbo)": "2.0x(极速)",
    "Auto-locks to 1.0x during LAN multiplayer.": "联机时锁定1.0x",
    "DPS Meter": "DPS",
    "Combat Only": "仅战斗",
    "Always Visible": "始终显示",
    "Reset DPS Peak": "重置峰值",
    "Hide Top-Corner Menu Pill (Use L3+R3)": "隐藏菜单提示(L3+R3)",
    "Texture Compatibility": "纹理兼容",
    "Force Software BC1-BC5 Decode (Mali Test)": "软件解码BC1-BC5(Mali)",
    "Half-Res Software BC Textures (4x Less RAM)": "半分辨率BC纹理(省内存)",
    "Software BCn fallback engages automatically when hardware BC is absent.": "缺少硬件BC时自动软件解码",
    "Camera & Dash Smoothing": "镜头与冲刺平滑",
    "Off (Raw Engine Camera)": "关闭(原镜头)",
    "Standard (Smooth Dash & Movement)": "标准(平滑冲刺/移动)",
    "Extra Smooth (Softer Damping)": "更柔和(加强缓动)",
    "Virtual Mouse Mode": "虚拟鼠标",
    "Virtual Mouse Shortcut": "鼠标快捷键",
    "R3 Tap (Default)": "R3点击(默认)",
    "Select + R3 (Frees R3 for Skill Bar)": "Select+R3(释放技能键)",
    "Off (Menu Only - Frees R3)": "关闭(仅菜单,释放R3)",
    "Overlay Cursor (Fixes Steam Disappearing Cursor)": "显示光标(修复Steam光标消失)",
    "On-Screen Touch Controls": "触屏控制",
    "Touch Controls Mode": "触控模式",
    "Auto (Hide When Gamepad Used)": "自动(手柄时隐藏)",
    "Always On": "常开",
    "Touch Long-Press = Right-Click (Assign Skills / Equip)": "长按触屏=右键(分配技能/装备)",
    "Touch Controls Opacity": "触屏透明度",
    "Touch Controls Size": "触屏大小",
    "Edit Touch Layout": "编辑布局",
    "Reset Layout": "重置布局",
    "Tip: Tap Hide Pad / RMB / Hover (top-left) or long-press any skill slot to assign skills. Hover lets you inspect classes, skills & items without clicking. In Gamepad UI, open Skills and press Y to bind skills.": "提示：点左上角按键/右键/悬停切换模式；长按技能栏分配技能。悬停可查看职业、技能和物品。手柄界面进入技能页按Y绑定。",
    "Controller Rumble / Haptics": "手柄震动",
    "Hits Only (Incoming & Outgoing)": "受击/攻击时震动",
    "Combat & Actions (Recommended)": "战斗/操作(推荐)",
    "Low (45%)": "低(45%)",
    "Medium (75%)": "中(75%)",
    "High (100%)": "高(100%)",
    "Test Rumble": "试震",
    "Type Text (Open Android Keyboard)": "输入文字(打开键盘)",
    "Auto-Cast Skill Slot": "自动施法槽",
    "Auto-Cast Button": "施法按键",
    "Repeat Interval": "重复间隔",
    "Re-presses one skill button automatically for upkeep buffs (e.g. Blood of Dreeg, Word of Renewal). Pauses in menus and Virtual Mouse mode.": "自动重复施放技能以维持增益；菜单或虚拟鼠标开启时暂停。",
    "Controller Shortcuts": "手柄快捷键",
    "L3 + R3          : Toggle This Menu": "L3+R3:打开/关闭菜单",
    "%-16s : Toggle Virtual Mouse Cursor": "%-16s:切换虚拟鼠标",
    "Left Stick       : Move / Navigate Menus": "左摇杆:移动/导航",
    "D-Pad / Face     : Skills, Inventory & Dialogue": "方向键/按键:技能/背包/对话",
    "Sound Profile": "音效预设",
    "Original (Flat)": "原声(平直)",
    "Handheld Speakers (Odin 3)": "掌机扬声器(Odin3)",
    "Headphones / IEM (Wide Spatial)": "耳机(宽声场)",
    "Night Mode (Low-Volume Clarity)": "夜间(低音量增强)",
    "NPC Dialogue Boost": "NPC对白增强",
    "Ambient Ducking During Dialogue": "对白时压低环境音",
    "3D Environmental Rolloff": "3D环境衰减",
    "Reset Audio Defaults": "重置音频",
    "Active Vulkan Driver: %s": "当前驱动:%s",
    "Driver Info: %s": "驱动:%s",
    "Vulkan Driver (Restart)": "Vulkan驱动(重启)",
    "System Default": "系统默认",
    "Pending change: tap Apply & Restart Game to switch Vulkan driver.": "待切换：点击应用并重启以更换Vulkan驱动。",
    "Download Latest Turnip": "下载最新Turnip",
    "Apply & Restart Game": "应用并重启",
    "Import .zip (Setup)": "导入.zip(设置)",
    "Refresh Driver List": "刷新驱动列表",
    "Safe Vulkan Mode (No Pipeline Cache - Restart)": "安全Vulkan(禁用管线缓存,需重启)",
    "Uncheck for better Mali/stock-driver FPS if stable, then tap Apply & Restart Game.": "稳定时关闭可提高Mali帧率，点击应用并重启。",
    "Shader Cache & Precompilation": "着色器预编译",
    "Pipelines: %u  |  Recipes: %u (%u shaders)  |  Cache: %zu KB": "管线:%u|配方:%u(%u着色器)|缓存:%zuKB",
    "Precompile Shaders on Startup (per-driver Vulkan cache)": "启动预编译着色器(按驱动缓存)",
    "Precompile Shaders": "预编译着色器",
    "Renderer Telemetry": "渲染器状态",
    "GPU: %s": "GPU:%s",
    "Frame Rate: %.1f FPS (%.2f ms)   |   Draws/Frame: %d": "帧率%.1fFPS(%.2fms)|每帧绘制:%d",
    "Textures: %s   |   Swapchain: %s": "纹理:%s|交换链:%s",
    "Hardware BC1-BC7": "硬件BC1-BC7",
    "Software RGBA8 Fallback": "软件RGBA8回退",
    "Vulkan Driver: %s": "Vulkan驱动:%s",
    "Installed Data & Expansions (Steam / GOG)": "已装游戏数据与扩展(Steam/GOG)",
    "Grim Dawn Base Game (database/database.arz)": "Grim Dawn本体",
    "[OK]  Crucible DLC (%s)": "熔炉DLC(%s)",
    "[--]  Crucible DLC (survivalmode)": "熔炉DLC(survivalmode)",
    "Ashes of Malmouth (gdx1)": "苦痛神域(gdx1)",
    "Forgotten Gods (gdx2)": "遗忘诸神(gdx2)",
    "Fangs of Asterkarn (gdx3)": "阿斯特卡恩(gdx3)",
    "Manage / Install Files (Steam & GOG)": "管理/安装文件(Steam/GOG)",
    "Crash / Diagnostic Report": "崩溃诊断报告",
    "Save scaling.ini": "保存配置",
    "A: Select   ·   B / Start: Close   ·   L1 / R1: Section   ·   Tap outside to close": "A选择 · B/Start关闭 · L1/R1切换 · 点外侧关闭",
    "Show Pad": "显示",
    "Hide Pad": "隐藏",
    "Hover": "悬",
    "Hover *": "悬*",
    "Selected: %s (%.0f%%)": "已选:%s(%.0f%%)",
    "Size -": "缩小",
    "Size +": "放大",
    "Tap to select, drag to move": "点击选择，拖动移动",
    "Save & Done": "保存",
    "Reset All": "重置",
    "Cancel": "取消",
}

ELF_HEADER = struct.Struct("<16sHHIQQQIHHHHHH")
PROGRAM_HEADER = struct.Struct("<IIQQQQQQ")
SECTION_HEADER = struct.Struct("<IIQQQQIIQQ")
SYMBOL = struct.Struct("<IBBHQQ")

PT_LOAD = 1
PF_R = 4
PF_X = 1
SHT_SYMTAB = 2
SHT_DYNSYM = 11
SHT_RELA = 4
PAGE_SIZE = 0x4000
FONT_LOADER = "_ZN11ImFontAtlas18AddFontFromFileTTFEPKcfPK12ImFontConfigPKt"
OGD_INIT = "ogd_imgui_init"
SYSTEM_FONT_PATHS: tuple[str, ...] = ()


def menu_glyph_ranges() -> tuple[int, ...]:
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


def align_up(value: int, alignment: int) -> int:
    return (value + alignment - 1) & -alignment


def sign_extend(value: int, bits: int) -> int:
    sign = 1 << (bits - 1)
    return (value & (sign - 1)) - (value & sign)


def branch_instruction(source: int, target: int, link: bool) -> int:
    delta = target - source
    if delta % 4:
        raise ValueError(f"Unaligned ARM64 branch target: 0x{target:x}")
    immediate = delta // 4
    if not -(1 << 25) <= immediate < (1 << 25):
        raise ValueError(
            f"ARM64 branch out of range: 0x{source:x} -> 0x{target:x}"
        )
    return (0x94000000 if link else 0x14000000) | (immediate & 0x03FFFFFF)


class ElfImage:
    def __init__(self, data: bytes):
        self.data = bytearray(data)
        if len(data) < ELF_HEADER.size:
            raise ValueError("Input is too small to be an ELF file")
        header = ELF_HEADER.unpack_from(data)
        ident = header[0]
        if ident[:4] != b"\x7fELF" or ident[4:6] != b"\x02\x01":
            raise ValueError("Expected a little-endian ELF64 library")
        if header[2] != 183:
            raise ValueError("Expected an AArch64 ELF library")
        self.phoff, self.shoff = header[5], header[6]
        self.phentsize, self.phnum = header[9], header[10]
        self.shentsize, self.shnum, self.shstrndx = header[11:14]
        if self.phentsize != PROGRAM_HEADER.size:
            raise ValueError("Unexpected ELF program-header size")
        if self.shentsize != SECTION_HEADER.size:
            raise ValueError("Unexpected ELF section-header size")
        self.program_headers = [
            PROGRAM_HEADER.unpack_from(data, self.phoff + i * self.phentsize)
            for i in range(self.phnum)
        ]
        raw_sections = [
            SECTION_HEADER.unpack_from(data, self.shoff + i * self.shentsize)
            for i in range(self.shnum)
        ]
        self.raw_sections = raw_sections
        shstr = raw_sections[self.shstrndx]
        names = data[shstr[4]:shstr[4] + shstr[5]]
        self.sections = {}
        self.section_indices = {}
        for index, section in enumerate(raw_sections):
            name = self._cstring(names, section[0])
            if name:
                self.sections[name] = section
                self.section_indices[name] = index
        self.symbols = self._read_symbols(data, raw_sections)

    @staticmethod
    def _cstring(data: bytes, offset: int) -> str:
        if offset >= len(data):
            return ""
        end = data.find(b"\0", offset)
        if end < 0:
            return ""
        return data[offset:end].decode("utf-8", errors="strict")

    def _read_symbols(self, data: bytes, sections: list[tuple]) -> dict[str, list[tuple[int, int]]]:
        found: dict[str, list[tuple[int, int]]] = {}
        for section in sections:
            if section[1] not in (SHT_SYMTAB, SHT_DYNSYM):
                continue
            strings_section = sections[section[6]]
            strings = data[
                strings_section[4]:strings_section[4] + strings_section[5]
            ]
            entry_size = section[9] or SYMBOL.size
            if entry_size != SYMBOL.size:
                raise ValueError("Unexpected ELF symbol size")
            start, end = section[4], section[4] + section[5]
            for offset in range(start, end, entry_size):
                name_offset, _, _, _, value, size = SYMBOL.unpack_from(data, offset)
                name = self._cstring(strings, name_offset)
                if name and value:
                    found.setdefault(name, []).append((value, size))
        return found

    def symbol(self, name: str) -> tuple[int, int]:
        entries = self.symbols.get(name, [])
        unique = set(entries)
        if len(unique) != 1:
            raise ValueError(f"Expected one ELF symbol named {name}, found {len(unique)}")
        return next(iter(unique))

    def plt_symbol(self, name: str) -> int:
        relocation_section = self.sections.get(".rela.plt")
        plt_section = self.sections.get(".plt")
        if relocation_section is None or plt_section is None:
            raise ValueError("ELF has no PLT relocation table")
        if relocation_section[1] != SHT_RELA:
            raise ValueError(".rela.plt is not an ELF RELA table")
        dynsym_index = relocation_section[6]
        dynsym = self._section_by_index(dynsym_index)
        strings = self._section_by_index(dynsym[6])
        string_data = self.data[strings[4]:strings[4] + strings[5]]
        symbol_size = dynsym[9] or SYMBOL.size
        relocation_size = relocation_section[9] or 24
        matches = []
        for index, offset in enumerate(
            range(
                relocation_section[4],
                relocation_section[4] + relocation_section[5],
                relocation_size,
            )
        ):
            _, info, _ = struct.unpack_from("<QQq", self.data, offset)
            symbol_index = info >> 32
            symbol_offset = dynsym[4] + symbol_index * symbol_size
            symbol_name_offset = SYMBOL.unpack_from(self.data, symbol_offset)[0]
            symbol_name = self._cstring(string_data, symbol_name_offset)
            if symbol_name == name:
                matches.append(plt_section[3] + 32 + index * 16)
        if len(matches) != 1:
            raise ValueError(f"Expected one PLT entry for {name}, found {len(matches)}")
        return matches[0]

    def _section_by_index(self, index: int) -> tuple:
        if index < 0 or index >= len(self.raw_sections):
            raise ValueError(f"ELF section index is missing: {index}")
        return self.raw_sections[index]

    def file_offset(self, address: int, size: int = 1) -> int:
        for header in self.program_headers:
            if header[0] != PT_LOAD:
                continue
            _, _, file_offset, virtual_address, _, file_size, _, _ = header
            if virtual_address <= address and address + size <= virtual_address + file_size:
                return file_offset + address - virtual_address
        raise ValueError(f"ELF virtual address is not file-backed: 0x{address:x}")

    def find_call(self, function: tuple[int, int], target: int) -> int:
        start, size = function
        offset = self.file_offset(start, size)
        calls = []
        for position in range(offset, offset + size, 4):
            word = struct.unpack_from("<I", self.data, position)[0]
            if word & 0xFC000000 != 0x94000000:
                continue
            delta = sign_extend(word & 0x03FFFFFF, 26) << 2
            if start + position - offset + delta == target:
                calls.append(start + position - offset)
        if len(calls) != 1:
            raise ValueError(
                f"Expected one call from {OGD_INIT} to font loader, found {len(calls)}"
            )
        return calls[0]

    def replace_rodata_literal(self, original: str, translated: str) -> int:
        section = self.sections.get(".rodata")
        if section is None:
            raise ValueError("ELF has no .rodata section")
        old = original.encode("utf-8") + b"\0"
        new = translated.encode("utf-8")
        if b"\0" in new:
            raise ValueError(f"Translation contains NUL: {original}")
        if len(new) > len(old) - 1:
            raise ValueError(
                f"Translation is longer than its original storage: {original!r}"
            )
        start, end = section[4], section[4] + section[5]
        matches = []
        cursor = start
        while True:
            found = self.data.find(old, cursor, end)
            if found < 0:
                break
            matches.append(found)
            cursor = found + 1
        if not matches:
            raise ValueError(f"No .rodata copy found for {original!r}")
        patch = new + b"\0" * (len(old) - len(new))
        for match in matches:
            self.data[match:match + len(old)] = patch
        return len(matches)

    def add_executable_segment(self, code: bytes, data: bytes) -> int:
        if self.phnum >= 0xFFFF:
            raise ValueError("ELF program-header count cannot be extended")
        file_offset = align_up(len(self.data), PAGE_SIZE)
        virtual_end = max(
            h[3] + h[6] for h in self.program_headers if h[0] == PT_LOAD
        )
        virtual_address = align_up(virtual_end, PAGE_SIZE)
        new_phnum = self.phnum + 1
        table_size = new_phnum * self.phentsize
        code_address = virtual_address + table_size
        segment_size = table_size + len(code) + len(data)
        headers = list(self.program_headers)
        headers.append(
            (
                PT_LOAD,
                PF_R | PF_X,
                file_offset,
                virtual_address,
                virtual_address,
                segment_size,
                segment_size,
                PAGE_SIZE,
            )
        )
        phdr_indices = [i for i, header in enumerate(headers) if header[0] == 6]
        if len(phdr_indices) != 1:
            raise ValueError("Expected one PT_PHDR entry")
        phdr_index = phdr_indices[0]
        old_phdr = headers[phdr_index]
        headers[phdr_index] = (
            old_phdr[0],
            old_phdr[1],
            file_offset,
            virtual_address,
            virtual_address,
            table_size,
            table_size,
            old_phdr[7],
        )

        self.data.extend(b"\0" * (file_offset - len(self.data)))
        for header in headers:
            self.data.extend(PROGRAM_HEADER.pack(*header))
        self.data.extend(code)
        self.data.extend(data)
        struct.pack_into("<Q", self.data, 32, file_offset)
        struct.pack_into("<H", self.data, 56, new_phnum)
        self.phoff = file_offset
        self.phnum = new_phnum
        self.program_headers = headers
        return code_address


def adr_instruction(source: int, target: int, register: int) -> int:
    delta = target - source
    if not -(1 << 20) <= delta < (1 << 20):
        raise ValueError(f"ARM64 ADR out of range: 0x{source:x} -> 0x{target:x}")
    immediate = delta & 0x1FFFFF
    return (
        0x10000000
        | ((immediate & 0x3) << 29)
        | (((immediate >> 2) & 0x7FFFF) << 5)
        | register
    )


def cbz_w0_instruction(source: int, target: int) -> int:
    delta = target - source
    if delta % 4:
        raise ValueError(f"Unaligned ARM64 conditional branch: 0x{target:x}")
    immediate = delta // 4
    if not -(1 << 18) <= immediate < (1 << 18):
        raise ValueError(
            f"ARM64 conditional branch out of range: 0x{source:x} -> 0x{target:x}"
        )
    return 0x34000000 | ((immediate & 0x7FFFF) << 5)


def conditional_branch_ne(source: int, target: int) -> int:
    delta = target - source
    if delta % 4:
        raise ValueError(f"Unaligned ARM64 conditional branch: 0x{target:x}")
    immediate = delta // 4
    if not -(1 << 18) <= immediate < (1 << 18):
        raise ValueError(
            f"ARM64 conditional branch out of range: 0x{source:x} -> 0x{target:x}"
        )
    return 0x54000001 | ((immediate & 0x7FFFF) << 5)


def make_trampoline(
    address: int,
    font_loader: int,
    access_plt: int,
    font_paths: tuple[str, ...],
    glyph_ranges: tuple[int, ...],
) -> tuple[bytes, bytes]:
    words: list[int] = []
    fixups: list[tuple[int, str, str]] = []
    labels: dict[str, int] = {}

    def emit(word: int) -> int:
        words.append(word)
        return len(words) - 1

    def mark(label: str) -> None:
        labels[label] = len(words)

    def branch(label: str, kind: str) -> None:
        fixups.append((emit(0), kind, label))

    emit(0xD100C3FF)  # sub sp, sp, #0x30
    emit(0xA90007E0)  # stp x0, x1, [sp]
    emit(0xA9017BE2)  # stp x2, x30, [sp, #0x10]
    emit(0xFD0013E0)  # str d0, [sp, #0x20]
    emit(0xF10042FF)  # cmp x23, #0x10 (the Inter font slot)
    branch("original_path", "b.ne")
    for index, _ in enumerate(font_paths):
        fixups.append((emit(0), "adr_x0", f"path_{index}"))
        emit(0x2A1F03E1)  # mov w1, wzr (F_OK)
        fixups.append((emit(0), "bl", "access"))
        branch(f"found_{index}", "cbz")
    mark("original_path")
    emit(0xF94007E1)  # ldr x1, [sp, #0x8]
    branch("selected_path", "b")
    for index, _ in enumerate(font_paths):
        mark(f"found_{index}")
        fixups.append((emit(0), "adr_x1", f"path_{index}"))
        branch("selected_path", "b")
    mark("selected_path")
    emit(0xF90007E1)  # str x1, [sp, #0x8]
    emit(0xA94007E0)  # ldp x0, x1, [sp]
    emit(0xA9417BE2)  # ldp x2, x30, [sp, #0x10]
    emit(0xFD4013E0)  # ldr d0, [sp, #0x20]
    fixups.append((emit(0), "adr_x3", "glyph_ranges"))
    emit(0x9100C3FF)  # add sp, sp, #0x30
    fixups.append((emit(0), "b", "font_loader"))

    code = bytearray(struct.pack(f"<{len(words)}I", *words))
    range_data = struct.pack(f"<{len(glyph_ranges)}H", *glyph_ranges)
    path_data = b"".join(path.encode("utf-8") + b"\0" for path in font_paths)
    path_addresses = {}
    cursor = address + len(code) + len(range_data)
    for index, path in enumerate(font_paths):
        path_addresses[f"path_{index}"] = cursor
        cursor += len(path.encode("utf-8")) + 1

    targets = {
        "access": access_plt,
        "font_loader": font_loader,
        "glyph_ranges": address + len(code),
        **path_addresses,
    }
    kinds = {
        "adr_x0": lambda source, target: adr_instruction(source, target, 0),
        "adr_x1": lambda source, target: adr_instruction(source, target, 1),
        "adr_x3": lambda source, target: adr_instruction(source, target, 3),
        "b": lambda source, target: branch_instruction(source, target, link=False),
        "b.ne": conditional_branch_ne,
        "bl": lambda source, target: branch_instruction(source, target, link=True),
        "cbz": cbz_w0_instruction,
    }
    for index, kind, target_name in fixups:
        target = labels[target_name] * 4 + address if target_name in labels else targets[target_name]
        source = address + index * 4
        struct.pack_into("<I", code, index * 4, kinds[kind](source, target))
    return bytes(code), range_data + path_data


def patch_library(
    source: Path, output: Path, extra_system_font_paths: tuple[str, ...] = ()
) -> None:
    if source.resolve() == output.resolve():
        raise ValueError("Output must be different from the extracted input library")
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(
            f"Unrecognized Steam library SHA-256: {digest} "
            f"(expected {EXPECTED_SHA256})"
        )
    if any(
        not path.startswith("/")
        or "\0" in path
        or not path.lower().endswith(".ttf")
        for path in extra_system_font_paths
    ):
        raise ValueError("System font paths must be absolute .ttf paths without NUL bytes")

    elf = ElfImage(data)
    ogd_init = elf.symbol(OGD_INIT)
    font_loader, _ = elf.symbol(FONT_LOADER)
    access_plt = elf.plt_symbol("access")
    callsite = elf.find_call(ogd_init, font_loader)

    patched_labels = sum(
        elf.replace_rodata_literal(original, translated)
        for original, translated in TRANSLATIONS.items()
    )

    segment_start = align_up(
        max(h[3] + h[6] for h in elf.program_headers if h[0] == PT_LOAD),
        PAGE_SIZE,
    )
    code_address = segment_start + (elf.phnum + 1) * elf.phentsize
    candidate_paths = extra_system_font_paths + SYSTEM_FONT_PATHS
    trampoline, font_data = make_trampoline(
        code_address,
        font_loader,
        access_plt,
        candidate_paths,
        menu_glyph_ranges(),
    )
    segment_address = elf.add_executable_segment(trampoline, font_data)
    if segment_address != code_address:
        raise ValueError("ELF code-segment placement changed unexpectedly")

    call_offset = elf.file_offset(callsite, 4)
    call_word = branch_instruction(callsite, segment_address, link=True)
    struct.pack_into("<I", elf.data, call_offset, call_word)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(elf.data)
    print(f"Patched {patched_labels} menu strings")
    print(f"Enabled translated menu glyph ranges at 0x{callsite:x}")
    if candidate_paths:
        print(f"Configured {len(candidate_paths)} explicit system-font candidates")
    else:
        print("No system-font substitution; use the bundled Inter font asset")
    print(f"Wrote {output} ({output.stat().st_size} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--system-font-path",
        action="append",
        default=[],
        help="explicit absolute .ttf path, only for fonts verified with this stb parser",
    )
    args = parser.parse_args()
    patch_library(
        args.input.resolve(),
        args.output.resolve(),
        tuple(args.system_font_path),
    )


if __name__ == "__main__":
    main()
