"""EduExam 端到端交互测试（真实浏览器操作，基于 Edge DevTools Protocol）。

运行前：先执行 `python run.py` 启动服务（默认 18104 端口）。
用法：`python docs/e2e_test.py`
覆盖：登录、选课、学习进度、组卷考试、答题卡、标记、交卷判分、成绩报告、
      错题本、考试记录、双端切换、题库 CRUD、组卷发布、成绩分析与学员管理。
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

import websocket

URL = os.environ.get("EDUEXAM_URL", "http://127.0.0.1:18104/")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT = int(os.environ.get("EDUEXAM_CDP") or free_port())


def cdp_http(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=5) as r:
        return json.loads(r.read().decode())


def main():
    proc = subprocess.Popen(
        [EDGE, "--headless=new", "--disable-gpu", "--no-sandbox",
         f"--remote-debugging-port={PORT}", "--remote-allow-origins=*",
         "--user-data-dir=" + os.path.join(os.environ.get("TEMP", "/tmp"), "eduexam_e2e_" + str(os.getpid())),
         "--window-size=1440,900", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        tabs = None
        for _ in range(40):
            try:
                tabs = cdp_http("/json/list")
                if tabs:
                    break
            except Exception:
                time.sleep(0.25)
        if not tabs:
            raise RuntimeError("Edge CDP 未启动成功")
        ws_url = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")
        ws = websocket.create_connection(ws_url, timeout=25)
        seq = [0]

        def cmd(method, params=None):
            seq[0] += 1
            mid = seq[0]
            ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(f"{method}: {msg['error']}")
                    return msg.get("result", {})

        def js(expr):
            r = cmd("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
            if "exceptionDetails" in r:
                raise RuntimeError(f"JS 执行错误: {expr[:80]} -> {r['exceptionDetails'].get('text')}")
            return r.get("result", {}).get("value")

        def click(sel):
            ok = js(f"(function(){{var e=document.querySelector({json.dumps(sel)});if(!e)return false;e.click();return true;}})()")
            if not ok:
                raise AssertionError(f"元素不存在: {sel}")

        def count(sel):
            return int(js(f"document.querySelectorAll({json.dumps(sel)}).length") or 0)

        def text(sel):
            return str(js(f"(document.querySelector({json.dumps(sel)})||{{}}).textContent||''") or '')

        def visible(sel):
            return js(f"(function(){{var e=document.querySelector({json.dumps(sel)});return !!e && !e.classList.contains('hidden');}})()")

        def wait_for(sel, minimum=1, timeout=8):
            end = time.time() + timeout
            while time.time() < end:
                if count(sel) >= minimum:
                    return True
                time.sleep(0.15)
            return False

        def wait_count(sel, expected, timeout=8):
            end = time.time() + timeout
            while time.time() < end:
                if count(sel) == expected:
                    return True
                time.sleep(0.15)
            return False

        def wait_visible(sel, timeout=8):
            end = time.time() + timeout
            while time.time() < end:
                if visible(sel):
                    return True
                time.sleep(0.15)
            return False

        def setval(sel, value):
            ok = js(f"(function(){{var e=document.querySelector({json.dumps(sel)});if(!e)return false;e.value={json.dumps(value)};return true;}})()")
            if not ok:
                raise AssertionError(f"元素不存在: {sel}")

        cmd("Page.enable")
        cmd("Runtime.enable")
        cmd("Page.navigate", {"url": URL})
        wait_for('#quickStudent', timeout=12)
        time.sleep(0.5)

        results = []

        def check(name, condition, detail=""):
            ok = bool(condition)
            results.append((name, ok, detail))
            print(("  [PASS] " if ok else "  [FAIL] ") + name + " - " + str(detail))

        # 1. 登录页渲染
        check("登录页渲染", visible("#loginView") and count("#quickStudent") == 1 and count("#quickAdmin") == 1)

        # 2. 学员登录
        click("#quickStudent")
        check("学员快速登录", wait_visible("#appView"), "进入学员端")
        check("学员菜单渲染", wait_for('#sidebar .nav-item', 6), f"{count('#sidebar .nav-item')} 项")

        # 3. 首页数据
        check("首页课程卡片", wait_for('.course-card', 3), f"{count('.course-card')} 张")
        check("首页统计卡片", count('.stat-card') == 4, f"{count('.stat-card')} 张")

        # 4. 课程分类筛选
        click('[data-page="courses"]')
        wait_for('[data-cat="全部"]')
        click('[data-cat="编程语言"]')
        check("课程分类筛选", wait_count('.course-card', 1), f"编程语言 {count('.course-card')} 门")
        click('[data-cat="全部"]')
        wait_count('.course-card', 5)

        # 5. 课程详情与学习进度
        click('.course-card [data-action="viewCourse"]')
        check("课程详情章节列表", wait_for('.chapter-item', 5), f"{count('.chapter-item')} 章")
        before = count('.chapter-num.done')
        click('[data-action="startLearn"]:not([disabled])')
        time.sleep(0.5)
        check("开始学习更新进度", count('.chapter-num.done') > before, f"{before} -> {count('.chapter-num.done')}")

        # 6. 进入在线考试
        click('[data-page="exams"]')
        check("考试中心试卷列表", wait_for('[data-action="startPaper"]', 4), f"{count('[data-action="startPaper"]')} 套")
        click('[data-action="startPaper"]')
        check("考试页答题卡", wait_for('#examTimer') and count('.sheet-btn') == 8, f"{count('.sheet-btn')} 题")

        # 7. 答题交互
        click('#qArea .option')
        check("选项选中", count('#qArea .option.selected') >= 1)
        click('#qArea [data-action="next"]')
        time.sleep(0.2)
        check("下一题切换", "第 2 /" in text('#qArea .q-index'), text('#qArea .q-index'))

        # 8. 标记题目
        click('#qArea [data-action="mark"]')
        check("标记题目", count('.sheet-btn.marked') >= 1, f"{count('.sheet-btn.marked')} 道")

        # 9. 答题卡跳转
        click('.sheet-btn[data-i="5"]')
        time.sleep(0.2)
        check("答题卡跳转", "第 6 /" in text('#qArea .q-index'), text('#qArea .q-index'))

        # 10. 交卷确认
        click('#sheetBox [data-action="submit"]')
        check("交卷确认弹窗", wait_for('#confirmSubmitBtn'), "弹窗已打开")

        # 11. 交卷与成绩报告
        click('#confirmSubmitBtn')
        check("成绩报告生成", wait_for('.q-review', 8), f"{count('.q-review')} 题解析")
        check("雷达图渲染", count('svg.radar-svg') == 1)
        check("得分显示", "/" in text('.score-num'), text('.score-num'))

        # 12. 错题本收集与移除
        click('[data-page="wrong"]')
        check("错题自动收集", wait_for('.wrong-item', 1), f"{count('.wrong-item')} 道")
        wrong_before = count('.wrong-item')
        click('.wrong-item [data-action="removeWrong"]')
        time.sleep(0.4)
        check("错题移除", count('.wrong-item') == wrong_before - 1, f"{wrong_before} -> {count('.wrong-item')}")

        # 13. 考试记录
        click('[data-page="history"]')
        check("考试记录列表", wait_for('tbody tr', 1), f"{count('tbody tr')} 条")

        # 14. 双端切换到管理端
        click('#logoutBtn')
        check("退出登录", wait_visible('#loginView'))
        click('#quickAdmin')
        check("管理员登录", wait_visible('#appView'))
        check("管理端菜单", wait_for('#sidebar .nav-item', 5) and count('[data-page="questions"]') >= 1,
              f"{count('#sidebar .nav-item')} 项")

        # 15. 题库 CRUD
        click('[data-page="questions"]')
        check("题库列表", wait_for('.q-row', 20), f"{count('.q-row')} 道")
        q_before = count('.q-row')
        click('#addQBtn')
        wait_for('#qStem')
        setval('#qCourse', '1')
        setval('#qType', 'single')
        setval('#qStem', 'E2E 测试题目：以下哪个数是质数？')
        setval('#qOptions', '4\n6\n7\n8')
        setval('#qAnswer', 'C')
        setval('#qKnowledge', '测试知识点')
        setval('#qAnalysis', '7 只能被 1 和自身整除，因此是质数。')
        click('#saveQ')
        time.sleep(0.5)
        check("题目新增", count('.q-row') == q_before + 1, f"{q_before} -> {count('.q-row')}")
        js("Array.from(document.querySelectorAll('.q-row')).find(r=>r.textContent.includes('E2E 测试题目')).querySelector('[data-action=\"editQ\"]').click()")
        wait_for('#qStem')
        setval('#qStem', 'E2E 测试题目（已编辑）：以下哪个数是质数？')
        click('#saveQ')
        time.sleep(0.5)
        check("题目编辑", count('.q-row') == q_before + 1 and
              js("document.body.textContent.includes('E2E 测试题目（已编辑）')"))
        js("Array.from(document.querySelectorAll('.q-row')).find(r=>r.textContent.includes('E2E 测试题目')).querySelector('[data-action=\"delQ\"]').click()")
        wait_for('#confirmDelete')
        click('#confirmDelete')
        time.sleep(0.5)
        check("题目删除", count('.q-row') == q_before, f"{count('.q-row')} 道")

        # 16. 组卷发布 / 下线
        click('[data-page="examPapers"]')
        check("试卷列表", wait_for('[data-action="togglePaper"]', 4), f"{count('[data-action="togglePaper"]')} 套")
        old = text('tbody tr:first-child td:nth-child(7)')
        click('[data-action="togglePaper"]')
        time.sleep(0.5)
        new = text('tbody tr:first-child td:nth-child(7)')
        check("试卷发布状态切换", old != new, f"{old.strip()} -> {new.strip()}")
        click('[data-action="togglePaper"]')
        time.sleep(0.4)

        # 17. 成绩分析
        click('[data-page="analytics"]')
        check("成绩分析图表", wait_for('.bar-row', 3) and count('svg') >= 2,
              f"{count('.bar-row')} 条知识点, {count('svg')} 个 SVG")

        # 18. 学员管理
        click('[data-page="students"]')
        check("学员列表", wait_for('[data-action="studentDetail"]', 3), f"{count('[data-action="studentDetail"]')} 人")
        click('[data-action="studentDetail"]')
        check("学员进度详情", wait_for('.modal .bar-row', 1), f"{count('.modal .bar-row')} 门课程")

        # 19. 切回学员端
        click('[data-mode="student"]')
        check("切回学员端", wait_for('[data-page="home"]') and count('[data-page="questions"]') == 0)

        # 输出
        print("\n" + "=" * 64)
        print("EduExam 端到端测试结果")
        print("=" * 64)
        passed = sum(1 for _, ok, _ in results if ok)
        for name, ok, detail in results:
            print(("  [PASS] " if ok else "  [FAIL] ") + f"{name:<24} {detail}")
        print("=" * 64)
        print(f"通过 {passed}/{len(results)}")
        ws.close()
        return 0 if passed == len(results) else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
