"""Package libgrimdawn.so into a 16 KB page-aligned ARM64 Android APK."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import ZIP_STORED, ZipFile

REPO = Path(__file__).resolve().parents[1]
ANDROID_XML_NS = "http://schemas.android.com/apk/res/android"

ET.register_namespace("android", ANDROID_XML_NS)


def stage_manifest(
    suffix: str,
    destination: Path,
    version_code: int | None = None,
    version_name: str | None = None,
) -> Path:
    source = REPO / "android/AndroidManifest.xml"
    if not suffix and version_code is None and version_name is None:
        return source
    if suffix and not re.fullmatch(r"(?:\.[A-Za-z_][A-Za-z0-9_]*)+", suffix):
        raise ValueError(f"Invalid application ID suffix: {suffix!r}")

    tree = ET.parse(source)
    root = tree.getroot()
    original_id = root.get("package")
    if not original_id:
        raise ValueError(f"Manifest has no package name: {source}")
    if suffix:
        new_id = original_id + suffix
        root.set("package", new_id)

        authority_key = f"{{{ANDROID_XML_NS}}}authorities"
        for provider in root.findall("./application/provider"):
            authorities = provider.get(authority_key)
            if authorities and authorities.startswith(original_id + "."):
                provider.set(authority_key, new_id + authorities[len(original_id):])
    if version_code is not None:
        if version_code <= 0:
            raise ValueError("Version code must be a positive integer")
        root.set(f"{{{ANDROID_XML_NS}}}versionCode", str(version_code))
    if version_name is not None:
        if not version_name.strip():
            raise ValueError("Version name must not be empty")
        root.set(f"{{{ANDROID_XML_NS}}}versionName", version_name)

    tree.write(destination, encoding="utf-8", xml_declaration=True)
    return destination


def find_sdk(explicit: Path | None) -> Path:
    if explicit is not None:
        return explicit.resolve()
    for env in ("ANDROID_SDK_ROOT", "ANDROID_HOME"):
        val = os.environ.get(env)
        if val and Path(val).is_dir():
            return Path(val).resolve()
    default = Path.home() / "Library/Android/sdk"
    if default.is_dir():
        return default
    raise FileNotFoundError("Android SDK not found; pass --sdk or set ANDROID_SDK_ROOT")


def find_build_tools(sdk: Path) -> Path:
    bt = sdk / "build-tools"
    versions = sorted([p for p in bt.iterdir() if p.is_dir()], key=lambda p: p.name, reverse=True)
    if not versions:
        raise FileNotFoundError(f"No build-tools found under {bt}")
    return versions[0]


def find_platform_jar(sdk: Path) -> Path:
    preferred = sdk / "platforms/android-35/android.jar"
    if preferred.is_file():
        return preferred
    jars = sorted((sdk / "platforms").glob("android-*/android.jar"), reverse=True)
    if not jars:
        raise FileNotFoundError(f"No android.jar found under {sdk / 'platforms'}")
    return jars[0]


def tool_exe(folder: Path, name: str) -> Path:
    for suffix in (".bat", ".exe", ""):
        cand = folder / f"{name}{suffix}"
        if os.name == "nt" and suffix == "":
            continue
        if os.name != "nt" and suffix in (".bat", ".exe"):
            continue
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Tool {name} not found in {folder}")


def run(*argv, env=None) -> None:
    subprocess.run([str(v) for v in argv], env=env, check=True)


def find_java_home() -> Path | None:
    candidates = []
    env_jh = os.environ.get("JAVA_HOME")
    if env_jh:
        candidates.append(Path(env_jh))
    candidates += [
        Path("/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home"),
        Path("/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home"),
        Path("/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home"),
    ]
    for c in candidates:
        if (c / "bin/java").is_file() or (c / "bin/java.exe").is_file():
            return c
    return None


def java_env() -> dict[str, str]:
    env = os.environ.copy()
    jh = find_java_home()
    if jh is not None:
        env["JAVA_HOME"] = str(jh)
        env["PATH"] = f"{jh / 'bin'}{os.pathsep}{env.get('PATH', '')}"
    probe = subprocess.run(["java", "-version"], env=env, capture_output=True, text=True)
    if probe.returncode != 0:
        msg = (probe.stderr or probe.stdout).strip()
        raise RuntimeError(
            f"Signing requires a working Java runtime (JDK), but 'java -version' failed:\n{msg}"
        )
    return env


def ensure_debug_keystore(ks_path: Path, env: dict[str, str]) -> Path:
    if ks_path.is_file():
        return ks_path
    ks_path.parent.mkdir(parents=True, exist_ok=True)
    run(
        "keytool", "-genkeypair", "-keystore", ks_path,
        "-storepass", "android", "-alias", "androiddebugkey", "-keypass", "android",
        "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000",
        "-dname", "CN=Android Debug,O=Android,C=US",
        env=env,
    )
    return ks_path


def build_apk(args) -> Path:
    sdk = find_sdk(args.sdk)
    tools = find_build_tools(sdk)
    android_jar = find_platform_jar(sdk)
    aapt2 = tool_exe(tools, "aapt2")
    zipalign = tool_exe(tools, "zipalign")

    library = args.library.resolve()
    if not library.is_file():
        raise FileNotFoundError(f"Native library not found: {library}")

    if args.debug_sign:
        default_name = "open-grimdawn" + args.application_id_suffix + "-debug.apk"
    elif args.keystore:
        default_name = "open-grimdawn" + args.application_id_suffix + ".apk"
    else:
        default_name = "open-grimdawn" + args.application_id_suffix + "-unsigned.apk"
    output = (args.output or (REPO / "build/android" / default_name)).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    with TemporaryDirectory() as tmpdir:
        work = Path(tmpdir)
        manifest = stage_manifest(
            args.application_id_suffix,
            work / "AndroidManifest.xml",
            args.version_code,
            args.version_name,
        )
        assets_dir = REPO / "android/assets"
        if args.cjk_font is not None:
            cjk_font = args.cjk_font.resolve()
            if not cjk_font.is_file():
                raise FileNotFoundError(f"CJK font not found: {cjk_font}")
            staged_assets = work / "assets"
            shutil.copytree(assets_dir, staged_assets)
            staged_font = staged_assets / "fonts/inter.ttf"
            shutil.copyfile(cjk_font, staged_font)
            bundled_font = assets_dir / "fonts/inter.ttf"
            if staged_font.stat().st_size == bundled_font.stat().st_size:
                with staged_font.open("ab") as font_file:
                    font_file.write(b"\0")
            if args.cjk_font_license is not None:
                cjk_font_license = args.cjk_font_license.resolve()
                if not cjk_font_license.is_file():
                    raise FileNotFoundError(
                        f"CJK font license not found: {cjk_font_license}"
                    )
                shutil.copyfile(
                    cjk_font_license,
                    staged_assets / "fonts/NotoSansCJK-OFL.txt",
                )
            assets_dir = staged_assets
        elif args.cjk_font_license is not None:
            raise ValueError("--cjk-font-license requires --cjk-font")

        resources_dir = REPO / "android/res"
        if args.app_name is not None:
            resources_dir = work / "resources"
            shutil.copytree(REPO / "android/res", resources_dir)
            strings_xml = resources_dir / "values/strings.xml"
            strings_tree = ET.parse(strings_xml)
            app_name = strings_tree.find("./string[@name='app_name']")
            if app_name is None:
                raise ValueError(f"No app_name string in {strings_xml}")
            app_name.text = args.app_name
            strings_tree.write(strings_xml, encoding="utf-8", xml_declaration=True)

        resources = work / "resources.zip"
        run(aapt2, "compile", "--dir", resources_dir, "-o", resources)

        base = work / "base.apk"
        link_cmd = [
            aapt2, "link",
            "-I", android_jar,
            "--manifest", manifest,
            "-o", base,
        ]
        if assets_dir.is_dir():
            link_cmd.extend(["-A", assets_dir])
        link_cmd.append(resources)
        run(*link_cmd)

        java_sources = sorted((REPO / "android/src").rglob("*.java"))
        dex_file = None
        if java_sources:
            env = java_env()
            d8 = tool_exe(tools, "d8")
            jh = find_java_home()
            javac = str((jh / "bin/javac") if jh is not None else "javac")
            classes = work / "classes"
            classes.mkdir()
            run(javac, "--release", "8", "-classpath", android_jar, "-d", classes, *java_sources, env=env)
            classes_jar = work / "classes.jar"
            with ZipFile(classes_jar, "w") as cj:
                for cls in sorted(classes.rglob("*.class")):
                    cj.write(cls, cls.relative_to(classes).as_posix())
            run(d8, "--min-api", "29", "--lib", android_jar, "--output", work, classes_jar, env=env)
            dex_file = work / "classes.dex"

        unsigned = work / "unsigned.apk"
        with ZipFile(base, "r") as compiled, ZipFile(unsigned, "w") as apk:
            for entry in compiled.infolist():
                apk.writestr(entry, compiled.read(entry))
            if dex_file is not None and dex_file.is_file():
                apk.write(dex_file, "classes.dex")
            apk.write(library, "lib/arm64-v8a/libgrimdawn.so", compress_type=ZIP_STORED)
            if args.steam_library:
                steam_lib = args.steam_library.resolve()
                if steam_lib.is_file():
                    apk.write(steam_lib, "lib/arm64-v8a/libgrimdawn_steam.so", compress_type=ZIP_STORED)
            for hook_name in ("libhook_impl.so", "libmain_hook.so", "libfile_redirect_hook.so", "libgsl_alloc_hook.so"):
                hook_path = library.with_name(hook_name)
                if not hook_path.is_file():
                    raise RuntimeError(f"Missing AdrenoTools hook library: {hook_path}")
                apk.write(hook_path, f"lib/arm64-v8a/{hook_name}", compress_type=ZIP_STORED)

        aligned = work / "aligned.apk"
        run(zipalign, "-f", "-P", "16", "4", unsigned, aligned)

        if args.debug_sign or args.keystore:
            env = java_env()
            apksigner = tool_exe(tools, "apksigner")
            if args.debug_sign:
                ks = ensure_debug_keystore(REPO / "build/android/debug.keystore", env)
                run(
                    apksigner, "sign",
                    "--ks", ks,
                    "--ks-key-alias", "androiddebugkey",
                    "--ks-pass", "pass:android",
                    "--key-pass", "pass:android",
                    "--out", output,
                    aligned,
                    env=env,
                )
            else:
                cred = ["--ks-pass", f"env:{args.password_env}"] if args.password_env else []
                alias = ["--ks-key-alias", args.key_alias] if args.key_alias else []
                run(apksigner, "sign", "--ks", args.keystore, *alias, *cred, "--out", output, aligned, env=env)
            run(apksigner, "verify", output, env=env)
        else:
            output.write_bytes(aligned.read_bytes())

    return output


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sdk", type=Path, help="Android SDK root")
    ap.add_argument("--library", type=Path, default=REPO / "build/android/libgrimdawn.so")
    ap.add_argument("--steam-library", type=Path, default=REPO / "build/android/libgrimdawn_steam.so")
    ap.add_argument(
        "--cjk-font",
        type=Path,
        help="licensed TTF/OTF with Simplified Chinese glyphs; packaged as the in-game Inter font",
    )
    ap.add_argument(
        "--cjk-font-license",
        type=Path,
        help="license text to include in APK when --cjk-font is supplied",
    )
    ap.add_argument(
        "--application-id-suffix",
        default="",
        help="append a dotted suffix to the manifest application ID and provider authorities",
    )
    ap.add_argument("--version-code", type=int, help="override Android versionCode")
    ap.add_argument("--version-name", help="override Android versionName")
    ap.add_argument(
        "--app-name",
        help="override the launcher app name without editing source resources",
    )
    ap.add_argument("--output", type=Path, help="Output APK path")
    ap.add_argument("--debug-sign", action="store_true", help="Sign with local gitignored debug.keystore")
    ap.add_argument("--keystore", type=Path, help="Optional keystore path to sign APK")
    ap.add_argument("--key-alias", help="Keystore alias when signing")
    ap.add_argument("--password-env", help="Environment variable holding keystore password")
    args = ap.parse_args()
    out = build_apk(args)
    print(f"Built {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
