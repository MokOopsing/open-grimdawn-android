# OGD 简体中文菜单：首次启动默认使用 Inter 槽位

本变体保留当前“音频”和完整“震动模式”中文文案，并将**没有 `ui_font` 配置时**的默认字体设为 Inter 槽位（索引 3）。该槽位由本变体继续使用现有 CJK 菜单字体，因此首次启动即可显示中文。

补丁先为 OGD 菜单的初始设置对象写入 `ui_font = 3`，随后仍正常读取 `scaling.ini`。用户已有的 `ui_font` 设置（包括显式选择原版字体 `0`）不会被覆盖。现有 APK、原始 C++ 源码和通用 APK 构建脚本均不修改。

## 构建

```sh
python3 tools/patch_ogd_menu_zh_cn_default_inter.py

python3 tools/build_apk_ogd_menu_zh_cn.py \
  --library arm64-v8a/libgrimdawn.so \
  --steam-library build/ogd-menu-zh-cn-default-inter/libgrimdawn_steam.so \
  --cjk-font fonts/ogd-menu-cjk-zh-cn-audio-full.otf \
  --cjk-font-license licenses/NotoSansCJK-OFL.txt \
  --application-id-suffix .mks.defaultinter \
  --output build/ogd-menu-zh-cn-default-inter/open-grimdawn-mks-default-inter.apk \
  --debug-sign
```

该 APK 使用独立包名 `org.opengrimdawn.android.mks.defaultinter`，可与已有测试版本并存。测试应使用没有 `ui_font` 设置的全新配置；若所选游戏目录的 `scaling.ini` 已明确写入 `ui_font = 0`，程序会尊重该设置。
