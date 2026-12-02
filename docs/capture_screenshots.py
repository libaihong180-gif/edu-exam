"""生成 4 张真实作品截图（先真实交互，再截图）。

运行前先启动服务：`python run.py`
用法：`python docs/capture_screenshots.py`
输出目录：docs/screenshots/
"""
import base64
import json
import os
import socket
import subprocess
import time
import urllib.request

import websocket

URL = os.environ.get("EDUEXAM_URL", "http://127.0.0.1:18104/")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "screenshots")


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT = free_port()


def cdp_http(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=5) as r:
        return json.loads(r.read().decode())


def main():
    os.makedirs(OUT, exist_ok=True)
    proc = subprocess.Popen(
        [EDGE, "--headless=new", "--disable-gpu", "--no-sandbox",
         f"--remote-debugging-port={PORT}", "--remote-allow-origins=*",
         "--user-data-dir=" + os.path.join(os.environ.get("TEMP", "/tmp"), "eduexam_shot_" + str(os.getpid())),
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
            raise RuntimeError("Edge CDP 未启动")
        ws = websocket.create_connection(
            next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page"), timeout=25)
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
                raise RuntimeError(f"JS 错误: {expr[:80]}")
            return r.get("result", {}).get("value")

        def click(sel):
            if not js(f"(function(){{var e=document.querySelector({json.dumps(sel)});if(!e)return false;e.click();return true;}})()"):
                raise RuntimeError(f"元素不存在: {sel}")

        def wait_for(sel, minimum=1, timeout=12):
            end = time.time() + timeout
            while time.time() < end:
                if int(js(f"document.querySelectorAll({json.dumps(sel)}).length") or 0) >= minimum:
                    return True
                time.sleep(0.2)
            return False

        def http_json(path, method="GET", body=None, token=""):
            headers = {"Content-Type": "application/json"}
            if token:
                headers["X-Token"] = token
            req = urllib.request.Request(URL.rstrip("/") + path,
                                         data=json.dumps(body).encode() if body else None,
                                         headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=5) as r:
                return json.loads(r.read().decode())

        def settle():
            # 等待 toast 提示消失后再截图
            time.sleep(2.7)

        def shot(name):
            data = cmd("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})["data"]
            path = os.path.join(OUT, name)
            with open(path, "wb") as f:
                f.write(base64.b64decode(data))
            print(f"  saved {name} ({len(data) // 1024} KB)")

        cmd("Page.enable")
        cmd("Runtime.enable")
        cmd("Page.navigate", {"url": URL})
        wait_for("#quickStudent")
        time.sleep(0.4)

        # 1. 学员首页
        print("capture 01-student-home.png")
        click("#quickStudent")
        wait_for(".course-card", 3)
        settle()
        shot("01-student-home.png")

        # 2. 在线考试：真实作答 3 题并标记 1 题
        print("capture 02-exam-in-progress.png")
        click('[data-page="exams"]')
        wait_for('[data-action="startPaper"]', 4)
        click('[data-action="startPaper"]')
        wait_for(".sheet-btn", 8)
        for _ in range(3):
            click("#qArea .option")
            time.sleep(0.2)
            click('#qArea [data-action="next"]')
            time.sleep(0.2)
        click('#qArea [data-action="mark"]')
        click('.sheet-btn[data-i="1"]')
        settle()
        shot("02-exam-in-progress.png")

        # 3. 成绩报告：继续真实作答（选择正确答案）后交卷，得到完整的雷达图
        print("capture 03-score-report.png")
        admin_token = http_json("/api/login", "POST", {"username": "admin", "password": "123456"})["token"]
        papers = http_json("/api/admin/papers", token=admin_token)["items"]
        target = next(p for p in papers if p["title"] == "Python 基础能力测评")
        bank = {q["id"]: q["answer"] for q in http_json("/api/admin/questions", token=admin_token)["items"]}
        for i, qid in enumerate(target["question_ids"]):
            click(f'.sheet-btn[data-i="{i}"]')
            time.sleep(0.12)
            # 清除本题已有选择（多选题需要逐个取消）
            selected = js("Array.from(document.querySelectorAll('#qArea .option.selected')).map(e=>e.dataset.key)") or []
            for key in selected:
                js(f"(function(){{var e=document.querySelector('#qArea .option[data-key=\"{key}\"]');if(!e)return false;e.click();return true;}})()")
            for key in bank[qid]:
                js(f"(function(){{var e=document.querySelector('#qArea .option[data-key=\"{key}\"]');if(!e)return false;e.click();return true;}})()")
            time.sleep(0.12)
        click('#sheetBox [data-action="submit"]')
        wait_for("#confirmSubmitBtn")
        click("#confirmSubmitBtn")
        wait_for(".q-review", 8)
        settle()
        shot("03-score-report.png")

        # 4. 管理端题库
        print("capture 04-admin-question-bank.png")
        click("#logoutBtn")
        wait_for("#quickStudent")
        click("#quickAdmin")
        wait_for('[data-page="questions"]', 1)
        click('[data-page="questions"]')
        wait_for(".q-row", 20)
        settle()
        shot("04-admin-question-bank.png")

        ws.close()
        print("done")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
