# -*- coding: utf-8 -*-
"""构建期把 app_version.json 写入 Android Gradle 配置。

为什么必须做：Capacitor 默认 versionCode=1，若每个版本都是 1，APP 内「检查更新」
永远无法判断新旧；且没有固定 versionName，关于页也显示不对。
"""
import os
import json
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(BASE, "app_version.json")
GRADLE = os.path.join(BASE, "android", "app", "build.gradle")


def main():
    with open(CFG, encoding="utf-8") as f:
        cfg = json.load(f)
    name = str(cfg.get("version_name") or "1.3.9")
    code = int(cfg.get("version_code") or 139)
    if not os.path.exists(GRADLE):
        raise SystemExit("找不到 " + GRADLE + "（应先 npx cap add android）")
    with open(GRADLE, encoding="utf-8") as f:
        s = f.read()
    s, n1 = re.subn(r"versionCode\s+\d+", "versionCode %d" % code, s)
    s, n2 = re.subn(r'versionName\s+"[^"]*"', 'versionName "%s"' % name, s)
    if n1 == 0 or n2 == 0:
        raise SystemExit("Gradle 中未找到 versionCode/versionName，终止构建")
    with open(GRADLE, "w", encoding="utf-8") as f:
        f.write(s)
    print("[OK] Android versionName=%s versionCode=%d" % (name, code))


if __name__ == "__main__":
    main()
