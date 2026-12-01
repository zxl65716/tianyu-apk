# -*- coding: utf-8 -*-
"""允许明文HTTP_allow_cleartext (GitHub Actions 构建步骤)

为 Capacitor 生成的 Android 工程注入:
  1) android/app/src/main/res/xml/network_security_config.xml
  2) AndroidManifest.xml <application> 加 android:usesCleartextTraffic="true"
     + android:networkSecurityConfig="@xml/network_security_config"

目的: 让 APP 能直连固定公网 IP http://43.136.239.229:8765 (明文 HTTP),
      根治 trycloudflare.com 临时隧道域名反复变化导致的全模块 fetch 失败。
仅作用于 Capacitor 生成的 android/ 工程, 不改动任何 www 前端或后端逻辑。
"""
import os

XML = '''<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
  <base-config cleartextTrafficPermitted="true">
    <trust-anchors><certificates src="system" /></trust-anchors>
  </base-config>
</network-security-config>
'''

MANIFEST = 'android/app/src/main/AndroidManifest.xml'
RES_DIR = 'android/app/src/main/res/xml'
XML_PATH = os.path.join(RES_DIR, 'network_security_config.xml')


def main():
    os.makedirs(RES_DIR, exist_ok=True)
    with open(XML_PATH, 'w', encoding='utf-8') as f:
        f.write(XML)

    if not os.path.exists(MANIFEST):
        raise SystemExit('[FAIL] AndroidManifest.xml not found: ' + MANIFEST)
    s = open(MANIFEST, encoding='utf-8').read()
    if 'usesCleartextTraffic' not in s:
        if '<application' not in s:
            raise SystemExit('[FAIL] <application> tag not found')
        s = s.replace(
            '<application',
            '<application android:usesCleartextTraffic="true" '
            'android:networkSecurityConfig="@xml/network_security_config"',
            1)
        open(MANIFEST, 'w', encoding='utf-8').write(s)
        print('[OK] cleartext enabled + network_security_config.xml written')
    else:
        print('[SKIP] usesCleartextTraffic already present')

    # 自检: 改动必须真的落盘
    s2 = open(MANIFEST, encoding='utf-8').read()
    assert 'usesCleartextTraffic="true"' in s2, 'manifest patch verify failed'
    assert 'networkSecurityConfig' in s2, 'manifest nsconfig verify failed'
    assert os.path.getsize(XML_PATH) > 80, 'xml write verify failed'
    print('[VERIFY] AndroidManifest + network_security_config.xml OK')


if __name__ == '__main__':
    main()
