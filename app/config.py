"""全局配置：路径、端口、账号与常量。"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "eduexam.db"

HOST = "127.0.0.1"
PORT = int(os.environ.get("EDUEXAM_PORT") or 18104)

SERVICE_NAME = "EduExam"
VERSION = "1.0.0"

# 演示账号（密码统一 123456）
DEMO_USERS = [
    {"username": "student01", "password": "123456", "name": "林小满", "role": "student", "grade": "计算机科学 · 大三"},
    {"username": "student02", "password": "123456", "name": "陈嘉禾", "role": "student", "grade": "软件工程 · 大二"},
    {"username": "student03", "password": "123456", "name": "周予安", "role": "student", "grade": "信息安全 · 大三"},
    {"username": "admin", "password": "123456", "name": "教务管理员", "role": "admin", "grade": "教务处"},
]

QUESTION_TYPES = {"single": "单选题", "multiple": "多选题", "judge": "判断题"}
DIFFICULTIES = {"easy": "简单", "medium": "中等", "hard": "困难"}
PAPER_STATUS = {"published": "已发布", "offline": "已下线"}
