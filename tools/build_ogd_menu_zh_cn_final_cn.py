#!/usr/bin/env python3
"""Build and release-sign the final Simplified Chinese .cn APK."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

import patch_ogd_menu_zh_cn_default_inter as menu_variant

REPO = Path(__file__).resolve().parents[1]
STEAM_LIBRARY = REPO / "build/ogd-menu-zh-cn-final-cn/libgrimdawn_steam.so"
DEFAULT_APK = REPO / "build/ogd-menu-zh-cn-final-cn/open-grimdawn-cn-release.apk"
KEYSTORE = REPO / "build/android/open-grimdawn-cn-release.p12"
PASSWORD_FILE = REPO / "build/android/open-grimdawn-cn-release.password"
KEY_ALIAS = "open-grimdawn-cn"
PASSWORD_ENV = "OGD_CN_RELEASE_KEYSTORE_PASSWORD"


def build_apk(output: Path, sdk: Path | None) -> None:
    if not KEYSTORE.is_file() or not PASSWORD_FILE.is_file():
        raise FileNotFoundError(
            "Create the local release key first with "
            "tools/create_ogd_release_keystore_cn.py"
        )
    password = PASSWORD_FILE.read_text(encoding="utf-8").strip()
    if not password:
        raise ValueError(f"Release keystore password file is empty: {PASSWORD_FILE}")

    menu_variant.patch_library(menu_variant.DEFAULT_INPUT, STEAM_LIBRARY)

    env = os.environ.copy()
    env[PASSWORD_ENV] = password
    command = [
        sys.executable,
        str(REPO / "tools/build_apk_ogd_menu_zh_cn.py"),
        "--library",
        str(REPO / "arm64-v8a/libgrimdawn.so"),
        "--steam-library",
        str(STEAM_LIBRARY),
        "--cjk-font",
        str(REPO / "fonts/ogd-menu-cjk-zh-cn-audio-full.otf"),
        "--cjk-font-license",
        str(REPO / "licenses/NotoSansCJK-OFL.txt"),
        "--application-id-suffix",
        ".cn",
        "--app-name",
        "恐怖黎明OGD",
        "--version-code",
        "48",
        "--version-name",
        "1.0.45.1",
        "--output",
        str(output),
        "--keystore",
        str(KEYSTORE),
        "--key-alias",
        KEY_ALIAS,
        "--password-env",
        PASSWORD_ENV,
    ]
    if sdk is not None:
        command.extend(("--sdk", str(sdk)))
    subprocess.run(command, cwd=REPO, env=env, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, help="Android SDK root")
    parser.add_argument("--output", type=Path, default=DEFAULT_APK)
    args = parser.parse_args()
    build_apk(args.output.resolve(), args.sdk)


if __name__ == "__main__":
    main()
