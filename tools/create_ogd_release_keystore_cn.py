#!/usr/bin/env python3
"""Create the local release keystore used by the final .cn APK."""

import os
from pathlib import Path
import secrets
import subprocess

REPO = Path(__file__).resolve().parents[1]
KEYSTORE = REPO / "build/android/open-grimdawn-cn-release.p12"
PASSWORD_FILE = REPO / "build/android/open-grimdawn-cn-release.password"
PASSWORD_ENV = "OGD_CN_RELEASE_KEYSTORE_PASSWORD"
KEY_ALIAS = "open-grimdawn-cn"


def main() -> None:
    if KEYSTORE.exists() or PASSWORD_FILE.exists():
        raise FileExistsError(
            "Release keystore or password file already exists; refusing to overwrite it"
        )

    KEYSTORE.parent.mkdir(parents=True, exist_ok=True)
    password = secrets.token_urlsafe(32)
    descriptor = os.open(
        PASSWORD_FILE,
        os.O_CREAT | os.O_EXCL | os.O_WRONLY,
        0o600,
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as credentials:
        credentials.write(password + "\n")

    env = os.environ.copy()
    env[PASSWORD_ENV] = password
    command = [
        "keytool",
        "-genkeypair",
        "-noprompt",
        "-storetype",
        "PKCS12",
        "-keystore",
        str(KEYSTORE),
        "-alias",
        KEY_ALIAS,
        "-keyalg",
        "RSA",
        "-keysize",
        "3072",
        "-validity",
        "10000",
        "-dname",
        "CN=OpenGrimDawn CN Release, O=OpenGrimDawn, C=CN",
        "-storepass:env",
        PASSWORD_ENV,
        "-keypass:env",
        PASSWORD_ENV,
    ]
    try:
        subprocess.run(command, env=env, check=True)
        os.chmod(KEYSTORE, 0o600)
    except BaseException:
        PASSWORD_FILE.unlink(missing_ok=True)
        KEYSTORE.unlink(missing_ok=True)
        raise

    print(f"Created release keystore: {KEYSTORE}")
    print(f"Alias: {KEY_ALIAS}")
    print(f"Password saved locally with mode 0600: {PASSWORD_FILE}")
    print("Back up both files securely; losing either prevents future app updates.")


if __name__ == "__main__":
    main()
