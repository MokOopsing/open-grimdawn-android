# OGD 简体中文菜单终版（`.cn`）

终版包名为 `org.opengrimdawn.android.cn`，桌面显示名称为“恐怖黎明OGD”，版本为 `1.0.45.1`（versionCode `48`）。后续每次发布将版本名末尾数字加 1，并同步递增 versionCode。首次启动且配置中没有 `ui_font` 时，OGD 菜单默认使用带中文字符的 Inter 槽位（索引 3）；已有 `scaling.ini` 中的字体选择仍优先。终版包含完整“音频”和“震动模式”中文文案。

所有终版生成物放在 `build/ogd-menu-zh-cn-final-cn/`。签名密钥和密码单独保存在被 Git 忽略的 `build/android/` 中，权限设为仅当前用户可读写。**备份 release keystore 和密码文件；丢失后无法为已安装的终版应用签发可覆盖安装的更新。**

## 首次生成签名密钥

```sh
python3 tools/create_ogd_release_keystore_cn.py
```

该命令生成 PKCS#12 RSA release 密钥：

- Keystore：`build/android/open-grimdawn-cn-release.p12`
- 别名：`open-grimdawn-cn`
- 密码：保存在 `build/android/open-grimdawn-cn-release.password`（权限 `0600`）

密钥生成器不会覆盖已存在的密钥或密码文件。

## 构建并签名终版 APK

```sh
python3 tools/build_ogd_menu_zh_cn_final_cn.py
```

可选地通过 `--sdk /path/to/Android/sdk` 指定 Android SDK。终版文件包括：

- `build/ogd-menu-zh-cn-final-cn/open-grimdawn-cn-release.apk`
- `build/ogd-menu-zh-cn-final-cn/libgrimdawn_steam.so`

构建会基于固定的 Steam ARM64 输入重新应用菜单、字形范围和默认字体补丁，然后以 `.cn` 包名和本地 release 密钥签名。它不会覆盖此前的调试 APK 或调试密钥。
