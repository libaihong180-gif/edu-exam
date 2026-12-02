"""零依赖 HTTP 服务器：标准库 http.server 实现全部 Web 与 API 路由。"""
from __future__ import annotations

import json
import mimetypes
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from . import config, db

_sessions: dict[str, int] = {}
_session_lock = threading.Lock()


def _new_token(uid: int) -> str:
    token = secrets.token_hex(16)
    with _session_lock:
        _sessions[token] = uid
    return token


def _uid(token: str) -> int | None:
    with _session_lock:
        return _sessions.get(token)


class Handler(BaseHTTPRequestHandler):
    server_version = "EduExam/1.0"

    def log_message(self, fmt: str, *args) -> None:
        # 精简日志，仅输出非静态请求
        if "/api/" in str(args[0] if args else ""):
            print(f"[{self.log_date_time_string()}] {fmt % args}")

    # ---------- 基础工具 ----------
    def _json(self, obj, status: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not length:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return {}

    def _token(self) -> str:
        return self.headers.get("X-Token") or ""

    def _auth(self, admin: bool = False) -> dict | None:
        uid = _uid(self._token())
        if not uid:
            self._json({"error": "请先登录", "code": 401}, 401)
            return None
        user = db.get_user(uid)
        if not user:
            self._json({"error": "登录已失效", "code": 401}, 401)
            return None
        if admin and user["role"] != "admin":
            self._json({"error": "需要管理员权限", "code": 403}, 403)
            return None
        return user

    def _student_id(self, user: dict) -> int:
        """管理员预览学员端时使用演示学员账号的数据。"""
        if user["role"] == "admin":
            demo = db.one("SELECT id FROM users WHERE username='student01'")
            return demo["id"] if demo else user["id"]
        return user["id"]

    def _static(self, path: str) -> None:
        rel = unquote(path).lstrip("/") or "index.html"
        fp = (config.WEB_DIR / rel).resolve()
        if not str(fp).startswith(str(config.WEB_DIR.resolve())) or not fp.is_file():
            fp = config.WEB_DIR / "index.html"
        ctype = mimetypes.guess_type(str(fp))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype == "application/javascript":
            ctype += "; charset=utf-8"
        body = fp.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _dispatch(self, method: str) -> None:
        p = urlparse(self.path)
        path, qs = p.path, parse_qs(p.query)
        try:
            if method == "GET":
                return self._get(path, qs)
            if method == "POST":
                return self._post(path, qs)
            if method == "PUT":
                return self._put(path)
            if method == "DELETE":
                return self._delete(path)
            return self._json({"error": "不支持的请求方法"}, 405)
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        except Exception as e:
            print(f"[ERROR] {method} {path}: {e}")
            return self._json({"error": f"服务器内部错误: {e}"}, 500)

    # ---------- GET ----------
    def _get(self, path: str, qs: dict) -> None:
        if path == "/api/health":
            return self._json({"ok": True, "service": config.SERVICE_NAME, "version": config.VERSION})
        if path == "/api/constants":
            return self._json({"types": config.QUESTION_TYPES, "difficulties": config.DIFFICULTIES,
                               "status": config.PAPER_STATUS})
        if not path.startswith("/api/"):
            return self._static(path)

        user = self._auth()
        if not user:
            return
        uid = self._student_id(user)

        if path == "/api/courses":
            category = qs.get("category", [""])[0]
            return self._json({"items": db.course_cards(uid, category),
                               "categories": ["全部"] + sorted({c["category"] for c in db.list_courses()})})
        m = re.fullmatch(r"/api/courses/(\d+)", path)
        if m:
            cid = int(m.group(1))
            course = db.get_course(cid)
            if not course:
                return self._json({"error": "课程不存在"}, 404)
            course["progress"] = db.course_progress(uid, cid)
            course["completed"] = db.completed_chapter_ids(uid, cid)
            course["papers"] = [p for p in db.list_papers(cid, published_only=True)]
            return self._json({"course": course})
        if path == "/api/overview":
            return self._json(db.student_overview(uid))
        if path == "/api/papers":
            cid = int(qs.get("course_id", [0])[0] or 0)
            return self._json({"items": db.list_papers(cid or None, published_only=True)})
        if path == "/api/exams/current":
            pid = int(qs.get("paper_id", [0])[0] or 0)
            e = db.ongoing_exam(uid, pid) if pid else None
            if e:
                e["answers"] = db._j(e["answers"], {})
                e["questions"] = db.paper_questions(pid)
                e["paper"] = db.get_paper(pid)
            return self._json({"exam": e})
        m = re.fullmatch(r"/api/exams/(\d+)", path)
        if m:
            e = db.get_exam(int(m.group(1)), uid)
            if not e:
                return self._json({"error": "考试记录不存在"}, 404)
            return self._json({"exam": e})
        m = re.fullmatch(r"/api/exams/(\d+)/report", path)
        if m:
            return self._json({"report": db.exam_report(int(m.group(1)), uid)})
        if path == "/api/exams/history":
            return self._json({"items": db.exam_history(uid)})
        if path == "/api/wrong":
            return self._json({"items": db.list_wrong(uid)})

        # ----- 管理端 -----
        if path.startswith("/api/admin/") and user["role"] != "admin":
            return self._json({"error": "需要管理员权限", "code": 403}, 403)
        if path == "/api/admin/overview":
            return self._json(db.overview())
        if path == "/api/admin/questions":
            cid = int(qs.get("course_id", [0])[0] or 0)
            return self._json({"items": db.list_questions(cid or None, qs.get("type", [""])[0], qs.get("keyword", [""])[0])})
        m = re.fullmatch(r"/api/admin/questions/(\d+)", path)
        if m:
            q = db.get_question(int(m.group(1)))
            return self._json({"question": q}) if q else self._json({"error": "题目不存在"}, 404)
        if path == "/api/admin/papers":
            return self._json({"items": db.list_papers()})
        if path == "/api/admin/question-bank":
            return self._json({"items": db.list_questions()})
        if path == "/api/admin/analytics":
            return self._json(db.analytics())
        if path == "/api/admin/students":
            return self._json({"items": db.list_students()})

        return self._static(path)

    # ---------- POST ----------
    def _post(self, path: str, qs: dict) -> None:
        if path == "/api/health":
            return self._json({"ok": True})
        if path == "/api/login":
            b = self._body()
            user = db.login(str(b.get("username") or ""), str(b.get("password") or ""))
            if not user:
                return self._json({"error": "用户名或密码不正确"}, 401)
            return self._json({"user": user, "token": _new_token(user["id"])})
        if path == "/api/logout":
            with _session_lock:
                _sessions.pop(self._token(), None)
            return self._json({"ok": True})

        user = self._auth()
        if not user:
            return
        uid = self._student_id(user)
        b = self._body()

        if path == "/api/progress":
            return self._json({"ok": True, "progress": db.mark_progress(
                uid, int(b.get("course_id") or 0), int(b.get("chapter_id") or 0), bool(b.get("completed", True)))})
        if path == "/api/exams/start":
            return self._json({"exam": db.start_exam(uid, user["name"], int(b.get("paper_id") or 0))})
        m = re.fullmatch(r"/api/exams/(\d+)/save", path)
        if m:
            ok = db.save_exam_answers(int(m.group(1)), uid, b.get("answers") or {})
            return self._json({"ok": ok})
        m = re.fullmatch(r"/api/exams/(\d+)/submit", path)
        if m:
            return self._json({"report": db.submit_exam(int(m.group(1)), uid, b.get("answers") or {},
                                                        int(b.get("elapsed_sec") or 0))})
        m = re.fullmatch(r"/api/wrong/(\d+)/check", path)
        if m:
            return self._json(db.check_wrong(uid, int(m.group(1)), b.get("answer") or []))

        if path.startswith("/api/admin/") and user["role"] != "admin":
            return self._json({"error": "需要管理员权限", "code": 403}, 403)
        if path == "/api/admin/questions":
            return self._json({"ok": True, "id": db.create_question(b)})
        if path == "/api/admin/papers":
            return self._json({"ok": True, "id": db.create_paper(b)})
        return self._json({"error": "接口不存在"}, 404)

    # ---------- PUT ----------
    def _put(self, path: str) -> None:
        user = self._auth(admin=True)
        if not user:
            return
        b = self._body()
        m = re.fullmatch(r"/api/admin/questions/(\d+)", path)
        if m:
            db.update_question(int(m.group(1)), b)
            return self._json({"ok": True})
        m = re.fullmatch(r"/api/admin/papers/(\d+)", path)
        if m:
            db.update_paper(int(m.group(1)), b)
            return self._json({"ok": True})
        return self._json({"error": "接口不存在"}, 404)

    # ---------- DELETE ----------
    def _delete(self, path: str) -> None:
        user = self._auth()
        if not user:
            return
        uid = self._student_id(user)
        m = re.fullmatch(r"/api/wrong/(\d+)", path)
        if m:
            return self._json({"ok": db.delete_wrong(uid, int(m.group(1)))})
        if user["role"] != "admin":
            return self._json({"error": "需要管理员权限", "code": 403}, 403)
        m = re.fullmatch(r"/api/admin/questions/(\d+)", path)
        if m:
            return self._json({"ok": db.delete_question(int(m.group(1)))})
        m = re.fullmatch(r"/api/admin/papers/(\d+)", path)
        if m:
            return self._json({"ok": db.delete_paper(int(m.group(1)))})
        return self._json({"error": "接口不存在"}, 404)

    # ---------- 入口 ----------
    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")


def run() -> None:
    db.connect()
    server = ThreadingHTTPServer((config.HOST, config.PORT), Handler)
    print(f"EduExam 服务已启动: http://{config.HOST}:{config.PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
        server.server_close()
