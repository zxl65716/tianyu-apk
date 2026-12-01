# -*- coding: utf-8 -*-
"""前端健壮性补丁_patch_frontend.py (GitHub Actions 构建步骤)

为什么用"构建期打补丁"而不是直接改 www/index.html:
  index.html 有 100KB，走 API 上传代价高；本补丁只需几 KB，且幂等可反复执行。

补什么:
  「🔄 刷新今日池」按钮原来只判 r.locked 就直接 loadToday()，
  后端返回的 ok:false + error（"该时段固化池尚未生成"）被吞掉 →
  用户点了像"没反应"。补丁在页面加载完成后接管该按钮，如实提示原因。

安全性:
  只重写这一个按钮的点击行为，不改任何业务逻辑 / 不删任何既有代码 /
  只往 </body> 前插一段 <script>；已打过补丁则跳过（幂等）。
"""
import io
import os
import sys

WWW = os.path.join('www', 'index.html')
MARK = 'tyq-patch'

SNIPPET = u"""<script>
/* —— 前端健壮性补丁（patch_frontend.py 注入，勿手改）——
   1) 「刷新今日池」不再吞掉后端 ok:false / error（固化池未生成时如实告知）
   2) 网络失败时明确引导用户去点右下角齿轮核对服务器地址
   仅接管该按钮点击，不改动任何业务逻辑。 */
(function () {
  var btn = document.getElementById('btnRefresh');
  if (!btn) { console.warn('[tyq-patch] 未找到 btnRefresh，跳过'); return; }
  btn.onclick = async function () {
    if (typeof CONTENT_LOCKED !== 'undefined' && CONTENT_LOCKED) {
      alert((typeof LOCK_TIP !== 'undefined' ? LOCK_TIP : '当前订阅已到期') + "\\n请先在「💳 服务订阅」页重新订阅。");
      if (typeof showTab === 'function') showTab('sub');
      return;
    }
    this.disabled = true;
    var old = this.textContent;
    this.textContent = '生成中…';
    try {
      var r = await api('/stock_pick/run', { method: 'POST', body: JSON.stringify({ mode: 'offline', session: 'morning' }) });
      if (r && r.locked) {
        CONTENT_LOCKED = true;
        if (r.lock_tip) LOCK_TIP = r.lock_tip;
        if (typeof renderLockedAll === 'function') renderLockedAll();
        if (typeof startUnlockPoll === 'function') startUnlockPoll();
      } else if (r && r.ok === false) {
        alert('刷新未完成：\\n\\n' + (r.error || r.message || '该时段固化池尚未生成') +
              '\\n\\n（这是正常保护：不会用旧数据顶替，也不会重复推送）');
      }
      await loadToday();
    } catch (e) {
      if (e && e.unauth) {
        if (typeof showLogin === 'function') showLogin();
      } else {
        alert('刷新失败：' + (e && e.message || e) +
              '\\n\\n若是 Failed to fetch，请点右下角 ⚙ 齿轮确认服务器地址可访问。');
      }
    }
    this.disabled = false;
    this.textContent = old;
  };
  console.log('[tyq-patch] 刷新按钮已接管');
})();
</script>
"""


def main():
    if not os.path.exists(WWW):
        raise SystemExit('[FAIL] 找不到 ' + WWW)
    with io.open(WWW, encoding='utf-8') as f:
        s = f.read()

    if MARK in s:
        print('[SKIP] 前端补丁已存在，跳过')
    elif 'r.ok===false' in s or 'r.ok === false' in s:
        # 本地源码版已直接修过 btnRefresh（无需再追加接管脚本）
        print('[SKIP] 源码已自带 ok:false 处理，跳过')
    else:
        idx = s.rfind('</body>')
        if idx < 0:
            raise SystemExit('[FAIL] index.html 里找不到 </body>')
        s = s[:idx] + SNIPPET + s[idx:]
        with io.open(WWW, 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        print('[OK] 已注入前端健壮性补丁')

    # 自检：要么源码自带修复，要么补丁已注入；二者必有其一
    with io.open(WWW, encoding='utf-8') as f:
        s2 = f.read()
    has_mark = MARK in s2
    has_fix = ('r.ok === false' in s2) or ('r.ok===false' in s2)
    assert has_mark or has_fix, 'ok===false 处理既不在源码也不在补丁中'
    assert 'btnRefresh' in s2, 'btnRefresh missing'
    assert s2.count('</html>') == 1, 'html structure broken'
    print('[VERIFY] %s，页面结构完整，大小 %d bytes' %
          ('补丁已落盘' if has_mark else '源码自带修复', len(s2.encode('utf-8'))))


if __name__ == '__main__':
    main()
    sys.exit(0)
