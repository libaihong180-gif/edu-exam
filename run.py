#!/usr/bin/env python3
"""EduExam 在线考试培训系统一键启动入口（零外部依赖）。

用法：
    python run.py

自动探测 18104 起的可用端口，避免与本机其他服务冲突。
"""
from __future__ import annotations

import socket
import sys
import threading
import webbrowser

from app import config


def pick_port(start: int, tries: int = 100) -> int:
    """自动探测可用端口。"""
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise OSError(f"{start}~{start + tries - 1} 端口均不可用")


def main() -> None:
    config.PORT = pick_port(config.PORT)
    print("=" * 58)
    print("  EduExam · 在线考试培训系统")
    print("  运行模式：Python 标准库 + SQLite（零外部依赖）")
    print(f"  访问地址：http://127.0.0.1:{config.PORT}")
    print("  演示账号：student01 / admin（密码 123456）")
    print("=" * 58)
    # 环境变量 EDUEXAM_NO_BROWSER=1 可禁用自动打开浏览器（截图/测试场景）
    import os
    if os.environ.get("EDUEXAM_NO_BROWSER") != "1":
        threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{config.PORT}")).start()
    from app.server import run

    run()


if __name__ == "__main__":
    try:
        main()
    except OSError as e:
        print(f"\n启动失败：{e}")
        print("可设置 EDUEXAM_PORT=9000 python run.py 指定端口")
        sys.exit(1)
