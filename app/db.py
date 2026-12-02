"""SQLite 数据层与考试业务逻辑（仅使用 Python 标准库）。

所有题目、课程、试卷、考试记录、错题、学习进度均持久化到 data/eduexam.db。
首次启动自动建表并写入演示数据。
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import Any

from . import config

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None


def _now(offset_min: int = 0) -> str:
    return (datetime.now() + timedelta(minutes=offset_min)).strftime("%Y-%m-%d %H:%M:%S")


def connect() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            config.DATA_DIR.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.execute("PRAGMA foreign_keys=ON")
            _init_schema(_conn)
            _seed(_conn)
        return _conn


def _init_schema(c: sqlite3.Connection) -> None:
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            grade TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            teacher TEXT NOT NULL,
            color TEXT NOT NULL,
            icon TEXT NOT NULL,
            lessons INTEGER NOT NULL,
            hours REAL NOT NULL,
            level TEXT NOT NULL,
            tags TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chapters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            duration INTEGER NOT NULL,
            sort_order INTEGER NOT NULL,
            FOREIGN KEY(course_id) REFERENCES courses(id)
        );
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            type TEXT NOT NULL,
            stem TEXT NOT NULL,
            options TEXT NOT NULL,
            answer TEXT NOT NULL,
            analysis TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            knowledge TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(course_id) REFERENCES courses(id)
        );
        CREATE TABLE IF NOT EXISTS papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            course_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            duration_min INTEGER NOT NULL,
            pass_score INTEGER NOT NULL,
            question_ids TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(course_id) REFERENCES courses(id)
        );
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            student_name TEXT NOT NULL,
            paper_title TEXT NOT NULL,
            answers TEXT NOT NULL,
            started_at TEXT NOT NULL,
            submitted_at TEXT,
            elapsed_sec INTEGER DEFAULT 0,
            score INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0,
            total_count INTEGER DEFAULT 0,
            status TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '[]',
            FOREIGN KEY(paper_id) REFERENCES papers(id),
            FOREIGN KEY(student_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS wrong_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            my_answer TEXT NOT NULL,
            resolved INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            chapter_id INTEGER NOT NULL,
            completed INTEGER DEFAULT 1,
            updated_at TEXT NOT NULL,
            UNIQUE(student_id, chapter_id)
        );
        CREATE INDEX IF NOT EXISTS idx_exam_student ON exams(student_id);
        CREATE INDEX IF NOT EXISTS idx_wrong_student ON wrong_answers(student_id);
        CREATE INDEX IF NOT EXISTS idx_question_course ON questions(course_id);
        """
    )
    c.commit()


def rows(sql: str, args: tuple = ()) -> list[dict]:
    with _lock:
        return [dict(r) for r in connect().execute(sql, args).fetchall()]


def one(sql: str, args: tuple = ()) -> dict | None:
    with _lock:
        r = connect().execute(sql, args).fetchone()
        return dict(r) if r else None


def run(sql: str, args: tuple = ()) -> int:
    with _lock:
        cur = connect().execute(sql, args)
        connect().commit()
        return cur.lastrowid or 0


# ---------------------------------------------------------------------------
# 通用 JSON 解析
# ---------------------------------------------------------------------------
def _j(value: Any, default: Any) -> Any:
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value) if value else default
    except Exception:
        return default


# ---------------------------------------------------------------------------
# 种子数据
# ---------------------------------------------------------------------------
COURSES = [
    (1, "Python 编程基础", "编程语言", "从零掌握 Python 语法与编程思维，配合大量随堂练习与章节测评。", "王老师", "#0ea5e9", "PY", 12, 8.5, "入门", "Python,基础,编程思维"),
    (2, "Java 后端开发实战", "后端开发", "面向就业的 Java 后端课程，覆盖面向对象、Spring Boot 与微服务基础。", "李老师", "#14b8a6", "JAVA", 16, 12.0, "进阶", "Java,Spring Boot,微服务"),
    (3, "Vue3 前端工程化", "前端开发", "深入组合式 API、组件设计与工程化构建，快速上手现代前端项目。", "张老师", "#8b5cf6", "VUE", 14, 9.5, "中级", "Vue3,前端,工程化"),
    (4, "数据结构与算法", "计算机基础", "系统梳理线性表、树、图与经典算法，打通面试与实战的底层能力。", "赵老师", "#f59e0b", "DSA", 18, 14.0, "进阶", "数据结构,算法,面试"),
    (5, "MySQL 数据库设计", "数据库", "从 SQL 基础到索引优化与范式设计，建立可靠的数据建模能力。", "陈老师", "#ef4444", "SQL", 10, 7.0, "入门", "MySQL,SQL,数据库"),
]

CHAPTERS = {
    1: ["Python 概览与环境搭建", "变量与数据类型", "运算符与表达式", "流程控制语句", "函数与模块", "列表、元组与字典"],
    2: ["Java 语言基础", "面向对象编程", "集合框架与泛型", "异常与 IO", "Spring Boot 快速上手", "微服务架构入门"],
    3: ["Vue3 与工程化环境", "组合式 API", "响应式原理", "组件通信", "路由与状态管理", "构建与部署"],
    4: ["复杂度分析", "数组与链表", "栈、队列与哈希表", "二叉树与遍历", "排序与查找", "动态规划入门"],
    5: ["数据库基础概念", "SQL 查询与聚合", "表设计与范式", "索引与执行计划", "事务与并发控制"],
}


def _q(cid, typ, stem, opts, ans, analysis, diff, kp):
    if typ == "judge":
        options = [{"key": "T", "text": "正确"}, {"key": "F", "text": "错误"}]
        ans = ["T" if a in ("T", "正确", True) else "F" for a in ans]
    else:
        options = []
        for i, text in enumerate(opts):
            options.append({"key": chr(ord("A") + i), "text": text})
    return (cid, typ, stem, json.dumps(options, ensure_ascii=False), json.dumps(ans), analysis, diff, kp)


QUESTIONS = [
    # Python
    _q(1, "single", "以下关于 Python 列表（list）的说法，正确的是？",
       ["列表是有序且可变的序列", "列表元素类型必须一致", "列表一旦创建长度不可变", "列表不能嵌套列表"],
       ["A"], "Python 列表是有序、可变、可容纳任意类型元素的序列，且支持嵌套。", "easy", "列表与字典"),
    _q(1, "single", "执行 `len({'a':1,'b':2})` 的结果是？", ["1", "2", "3", "报错"], ["B"],
       "len() 作用于字典时返回键值对的个数，本例有两个键。", "easy", "列表与字典"),
    _q(1, "multiple", "下列属于 Python 不可变数据类型的有？",
       ["str", "tuple", "int", "list"], ["A", "B", "C"],
       "str、tuple、int 均为不可变类型；list 是可变类型。", "medium", "变量与数据类型"),
    _q(1, "judge", "Python 中函数参数传递时，对于可变对象，函数内部修改会影响外部原对象。",
       [], ["T"], "Python 传递的是对象引用，函数内修改可变对象（如列表）会反映到外部。", "medium", "函数与模块"),
    _q(1, "single", "关于 `if __name__ == '__main__':` 的作用，描述正确的是？",
       ["模块被直接运行时执行其中代码", "模块被导入时执行其中代码", "定义主函数", "声明全局变量"],
       ["A"], "该判断用于区分模块是被直接运行还是被导入，直接运行时 __name__ 为 '__main__'。", "medium", "函数与模块"),
    _q(1, "single", "以下哪个表达式可以生成 0 到 4 的整数序列？",
       ["range(5)", "range(1,5)", "range(0,5,5)", "list(5)"], ["A"],
       "range(5) 生成 0,1,2,3,4；range(1,5) 从 1 开始。", "easy", "流程控制语句"),
    _q(1, "multiple", "关于 Python 的字典，下列说法正确的有？",
       ["键必须是可哈希对象", "键可以重复", "Python 3.7+ 保持插入顺序", "值可以是任意对象"],
       ["A", "C", "D"], "字典键必须可哈希且唯一；3.7+ 保证插入顺序；值无限制。", "medium", "列表与字典"),
    _q(1, "judge", "在 Python 中，`==` 用于判断值相等，而 `is` 用于判断对象身份是否相同。",
       [], ["T"], "== 比较值，is 比较对象内存身份（id）。", "easy", "运算符与表达式"),
    # Java
    _q(2, "single", "关于 Java 中 `final` 关键字，描述正确的是？",
       ["修饰类时该类不可被继承", "修饰变量时变量必须立即赋值", "修饰方法时方法不可被重写", "A 和 C 都正确"],
       ["D"], "final 修饰类不可继承、修饰方法不可重写、修饰变量只能赋值一次（不一定立即赋值）。", "medium", "面向对象编程"),
    _q(2, "single", "Spring Boot 默认嵌入的 Web 服务器是？", ["Tomcat", "Jetty", "Undertow", "Nginx"], ["A"],
       "spring-boot-starter-web 默认使用嵌入式 Tomcat。", "easy", "Spring Boot 快速上手"),
    _q(2, "multiple", "下列属于 Java 集合框架中 List 接口实现类的有？",
       ["ArrayList", "LinkedList", "HashSet", "Vector"], ["A", "B", "D"],
       "ArrayList、LinkedList、Vector 实现 List；HashSet 实现 Set。", "medium", "集合框架与泛型"),
    _q(2, "judge", "Java 中接口可以有默认方法实现（default method）。", [], ["T"],
       "Java 8 起接口支持 default 方法，提供默认实现。", "easy", "面向对象编程"),
    _q(2, "single", "微服务架构中，服务注册与发现的主要作用是？",
       ["统一管理静态资源", "让服务实例能够动态感知彼此地址", "编译代码", "加密数据库"],
       ["B"], "注册中心维护服务实例列表，实现动态服务发现与健康检查。", "medium", "微服务架构入门"),
    _q(2, "single", "关于 Java 异常，下列说法正确的是？",
       ["Error 通常不应被捕获处理", "所有异常都必须捕获", "RuntimeException 是受检异常", "finally 一定会执行即使 System.exit"],
       ["A"], "Error 表示 JVM 严重问题，通常不捕获；RuntimeException 是非受检异常。", "medium", "异常与 IO"),
    _q(2, "multiple", "以下哪些属于 JVM 内存运行时数据区域？",
       ["堆", "虚拟机栈", "方法区", "CPU 缓存"], ["A", "B", "C"],
       "CPU 缓存是硬件概念，不属于 JVM 运行时数据区。", "hard", "Java 语言基础"),
    _q(2, "judge", "在 Spring Boot 中，@RestController 等价于 @Controller 与 @ResponseBody 的组合。", [], ["T"],
       "@RestController 是组合注解，返回对象直接序列化为响应体。", "easy", "Spring Boot 快速上手"),
    # Vue3
    _q(3, "single", "Vue3 组合式 API 中，用于定义响应式对象的函数是？",
       ["ref", "reactive", "computed", "watch"], ["B"],
       "reactive 用于对象/数组的响应式代理；ref 常用于基本类型。", "easy", "组合式 API"),
    _q(3, "single", "`ref(0)` 创建的响应式变量，在模板中使用时应该？",
       ["直接写变量名，自动解包", "必须写 .value", "必须写 $ref", "不能用于模板"], ["A"],
       "模板中 ref 会自动解包，脚本中需要通过 .value 访问。", "medium", "响应式原理"),
    _q(3, "multiple", "Vue3 中组件通信的可行方式包括？",
       ["props / emit", "provide / inject", "Pinia 状态管理", "直接修改父组件 DOM"],
       ["A", "B", "C"], "直接操作 DOM 不属于推荐的组件通信方式。", "medium", "组件通信"),
    _q(3, "judge", "Vue Router 的 <router-view> 用于渲染匹配到的路由组件。", [], ["T"],
       "router-view 是路由出口，渲染当前匹配的组件。", "easy", "路由与状态管理"),
    _q(3, "single", "关于 Pinia，下列说法正确的是？",
       ["仅支持 Vue2", "是 Vue3 推荐的状态管理库", "只能管理路由", "必须配合 Vuex 使用"], ["B"],
       "Pinia 是 Vue 官方推荐的新一代状态管理库，类型友好。", "easy", "路由与状态管理"),
    _q(3, "single", "Vue3 中 `computed` 与 `watch` 的主要区别是？",
       ["computed 有缓存且返回新值，watch 用于观察变化执行副作用", "两者完全相同", "watch 有缓存", "computed 不能依赖其他响应式数据"],
       ["A"], "computed 惰性求值并缓存结果，watch 在依赖变化时执行回调。", "medium", "组合式 API"),
    _q(3, "judge", "在 `<script setup>` 中定义的顶层变量默认可在模板中直接使用。", [], ["T"],
       "script setup 的顶层绑定会自动暴露给模板。", "easy", "Vue3 与工程化环境"),
    _q(3, "multiple", "以下属于 Vite 特点的有？",
       ["基于 ES Module 的按需编译", "冷启动快", "内置热更新 HMR", "必须依赖 webpack"],
       ["A", "B", "C"], "Vite 不依赖 webpack，使用原生 ESM 与 esbuild。", "medium", "构建与部署"),
    # 数据结构与算法
    _q(4, "single", "时间复杂度 O(log n) 最可能出现在哪种算法中？",
       ["顺序查找", "二叉搜索", "冒泡排序", "两层嵌套循环"], ["B"],
       "二分/二叉搜索每次缩小一半规模，复杂度为 O(log n)。", "easy", "复杂度分析"),
    _q(4, "single", "栈（Stack）的主要特点是？", ["先进先出", "后进先出", "随机访问", "只能从一端插入"], ["B"],
       "栈遵循 LIFO 后进先出。", "easy", "栈、队列与哈希表"),
    _q(4, "multiple", "下列关于二叉树的说法正确的有？",
       ["满二叉树一定是完全二叉树", "完全二叉树一定适合用数组存储", "二叉搜索树中序遍历有序", "树的高度一定等于节点数"],
       ["A", "B", "C"], "树的高度通常远小于节点数。", "medium", "二叉树与遍历"),
    _q(4, "judge", "快速排序的平均时间复杂度为 O(n log n)，最坏情况下为 O(n²)。", [], ["T"],
       "当每次划分极不平衡（如已排序数组取首元素为枢轴）时退化为 O(n²)。", "medium", "排序与查找"),
    _q(4, "single", "哈希表在理想情况下查找一个元素的时间复杂度是？", ["O(1)", "O(log n)", "O(n)", "O(n²)"], ["A"],
       "哈希函数直接定位桶位置，理想情况为常数时间。", "easy", "栈、队列与哈希表"),
    _q(4, "single", "动态规划适用的核心条件是？",
       ["问题具有最优子结构与重叠子问题", "问题必须可递归", "数据必须有序", "必须使用栈"],
       ["A"], "最优子结构与重叠子问题是动态规划的两个核心要素。", "medium", "动态规划入门"),
    _q(4, "multiple", "下列属于稳定排序算法的有？",
       ["冒泡排序", "插入排序", "归并排序", "快速排序"], ["A", "B", "C"],
       "快排通常不稳定；冒泡、插入、归并稳定。", "hard", "排序与查找"),
    _q(4, "judge", "链表支持 O(1) 时间访问任意下标的节点。", [], ["F"],
       "链表需要从头遍历，随机访问为 O(n)。", "easy", "数组与链表"),
    # MySQL
    _q(5, "single", "SQL 中用于去除重复行的关键字是？", ["DISTINCT", "UNIQUE", "GROUP", "FILTER"], ["A"],
       "SELECT DISTINCT col FROM t 去除重复结果。", "easy", "SQL 查询与聚合"),
    _q(5, "single", "关于数据库索引，下列说法正确的是？",
       ["索引越多越好", "索引一定会加快所有查询", "索引会降低写入性能", "索引不能建在主键上"],
       ["C"], "索引需要维护，会增加插入/更新成本；并非越多越好。", "medium", "索引与执行计划"),
    _q(5, "multiple", "事务的 ACID 特性包括？",
       ["原子性", "一致性", "隔离性", "持久性"], ["A", "B", "C", "D"],
       "ACID 即 Atomicity、Consistency、Isolation、Durability。", "easy", "事务与并发控制"),
    _q(5, "judge", "数据库范式设计的目标是减少数据冗余。", [], ["T"],
       "范式化通过分解表结构降低冗余和更新异常。", "easy", "表设计与范式"),
    _q(5, "single", "以下哪个 SQL 语句用于统计每组的记录数？",
       ["SELECT COUNT(*) FROM t", "SELECT * FROM t ORDER BY id", "SELECT DISTINCT FROM t", "SHOW TABLES"],
       ["A"], "COUNT(*) 配合 GROUP BY 可统计每组行数。", "easy", "SQL 查询与聚合"),
    _q(5, "single", "MySQL 中 InnoDB 存储引擎默认的事务隔离级别是？",
       ["读未提交", "读已提交", "可重复读", "串行化"], ["C"],
       "InnoDB 默认隔离级别为 REPEATABLE READ（可重复读）。", "hard", "事务与并发控制"),
    _q(5, "judge", "LEFT JOIN 会返回左表全部记录，即使右表没有匹配行。", [], ["T"],
       "LEFT JOIN 保留左表全部行，右表无匹配时填充 NULL。", "medium", "SQL 查询与聚合"),
    _q(5, "multiple", "下列 SQL 语句中，会修改数据的有？",
       ["INSERT", "UPDATE", "DELETE", "SELECT"], ["A", "B", "C"],
       "INSERT/UPDATE/DELETE 属于 DML 数据操作语句，SELECT 只查询。", "easy", "SQL 查询与聚合"),
]

PAPERS = [
    (1, "Python 基础能力测评", 1, "覆盖 Python 数据类型、流程控制、函数与容器，适合学完基础课程后自测。", 30, 60, [1, 2, 3, 4, 5, 6, 7, 8], "published"),
    (2, "Java 后端工程师测评", 2, "面向 Java 基础与 Spring Boot 实践的阶段性测评。", 40, 60, [9, 10, 11, 12, 13, 14, 15, 16], "published"),
    (3, "Vue3 前端基础测评", 3, "检验组合式 API、组件通信与路由状态管理掌握程度。", 30, 60, [17, 18, 19, 20, 21, 22, 23, 24], "published"),
    (4, "数据结构与算法测评", 4, "复杂度、线性结构、树与经典算法的综合测评。", 45, 60, [25, 26, 27, 28, 29, 30, 31, 32], "published"),
    (5, "MySQL 数据库基础测评", 5, "SQL 语法、范式、索引与事务的基础测评。", 30, 60, [33, 34, 35, 36, 37, 38, 39, 40], "offline"),
]

# (学生username, paper_id, 正确题数量, 偏移分钟, 已用秒)
SEED_EXAMS = [
    ("student01", 1, 7, -60 * 24 * 6, 1120),
    ("student01", 2, 6, -60 * 24 * 4, 1680),
    ("student01", 3, 8, -60 * 24 * 2, 980),
    ("student01", 1, 6, -60 * 6, 1040),
    ("student02", 1, 5, -60 * 24 * 3, 1320),
    ("student02", 4, 4, -60 * 24, 2100),
    ("student03", 3, 7, -60 * 24 * 5, 1250),
    ("student03", 5, 6, -60 * 24 * 2, 1430),
]


def _seed(c: sqlite3.Connection) -> None:
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        for u in config.DEMO_USERS:
            c.execute(
                "INSERT INTO users(username,password,name,role,grade,created_at) VALUES(?,?,?,?,?,?)",
                (u["username"], u["password"], u["name"], u["role"], u["grade"], _now()),
            )
    if c.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
        for row in COURSES:
            c.execute(
                "INSERT INTO courses(id,title,category,description,teacher,color,icon,lessons,hours,level,tags,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (*row, _now()),
            )
        for cid, titles in CHAPTERS.items():
            for i, title in enumerate(titles):
                c.execute(
                    "INSERT INTO chapters(course_id,title,duration,sort_order) VALUES(?,?,?,?)",
                    (cid, title, 25 + (i % 4) * 10, i + 1),
                )
    if c.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 0:
        for row in QUESTIONS:
            c.execute(
                "INSERT INTO questions(course_id,type,stem,options,answer,analysis,difficulty,knowledge,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (*row, _now()),
            )
    if c.execute("SELECT COUNT(*) FROM papers").fetchone()[0] == 0:
        for row in PAPERS:
            c.execute(
                "INSERT INTO papers(id,title,course_id,description,duration_min,pass_score,question_ids,status,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (*row[:6], json.dumps(row[6]), row[7], _now()),
            )
    if c.execute("SELECT COUNT(*) FROM progress").fetchone()[0] == 0:
        plan = {
            "student01": {1: [1, 2, 3, 4], 2: [1, 2, 3], 3: [1, 2], 4: [1]},
            "student02": {1: [1, 2], 3: [1, 2, 3]},
            "student03": {2: [1, 2, 3, 4], 5: [1, 2]},
        }
        for uname, courses in plan.items():
            uid = c.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
            for cid, chap_ids in courses.items():
                for ch in c.execute("SELECT id FROM chapters WHERE course_id=? ORDER BY sort_order LIMIT ?", (cid, len(chap_ids))):
                    c.execute(
                        "INSERT OR IGNORE INTO progress(student_id,course_id,chapter_id,completed,updated_at) VALUES(?,?,?,1,?)",
                        (uid, cid, ch[0], _now()),
                    )
    if c.execute("SELECT COUNT(*) FROM exams").fetchone()[0] == 0:
        for uname, pid, correct_n, offset, elapsed in SEED_EXAMS:
            uid = c.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
            paper = c.execute("SELECT * FROM papers WHERE id=?", (pid,)).fetchone()
            qids = _j(paper["question_ids"], [])
            qs = [_get_question_raw(c, qid) for qid in qids]
            answers = {}
            for i, q in enumerate(qs):
                right = _j(q["answer"], [])
                # 前 correct_n 道题答对，其余选一个不同选项作为错误答案
                if i < correct_n:
                    answers[str(q["id"])] = right
                else:
                    keys = [o["key"] for o in _j(q["options"], [])]
                    wrong = next((k for k in keys if k not in right), keys[0])
                    answers[str(q["id"])] = [wrong]
            details = _grade(qs, answers)
            score = round(sum(d["score"] for d in details))
            c.execute(
                "INSERT INTO exams(paper_id,student_id,student_name,paper_title,answers,started_at,submitted_at,elapsed_sec,"
                "score,correct_count,total_count,status,details) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (pid, uid, _user_name(c, uid), paper["title"], json.dumps(answers, ensure_ascii=False),
                 _now(offset), _now(offset + elapsed // 60), elapsed, score, correct_n, len(qs),
                 "submitted", json.dumps(details, ensure_ascii=False)),
            )
            eid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
            for d in details:
                if not d["correct"]:
                    c.execute(
                        "INSERT INTO wrong_answers(exam_id,question_id,student_id,my_answer,resolved,created_at) VALUES(?,?,?,?,0,?)",
                        (eid, d["question"]["id"], uid, json.dumps(d["my_answer"]), _now(offset)),
                    )
    c.commit()


def _user_name(c: sqlite3.Connection, uid: int) -> str:
    r = c.execute("SELECT name FROM users WHERE id=?", (uid,)).fetchone()
    return r[0] if r else "学员"


def _get_question_raw(c: sqlite3.Connection, qid: int) -> dict:
    r = c.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
    return dict(r) if r else {}


# ---------------------------------------------------------------------------
# 判分逻辑
# ---------------------------------------------------------------------------
def _grade(questions: list[dict], answers: dict) -> list[dict]:
    details = []
    for q in questions:
        right = sorted(_j(q.get("answer"), []))
        mine = sorted(_j(answers.get(str(q["id"]), []), []))
        correct = bool(right) and right == mine
        score = 10 if correct else 0
        d = {
            "question": {
                "id": q["id"], "course_id": q["course_id"], "type": q["type"], "stem": q["stem"],
                "options": _j(q["options"], []), "answer": right, "analysis": q["analysis"],
                "difficulty": q["difficulty"], "knowledge": q["knowledge"],
            },
            "my_answer": mine,
            "correct": correct,
            "score": score,
        }
        details.append(d)
    # 让总分整齐：每题 10 分（多选题也是 10 分，全对才得分）
    return details


def score_of(details: list[dict]) -> int:
    return sum(int(d["score"]) for d in details)


# ---------------------------------------------------------------------------
# 用户 / 登录
# ---------------------------------------------------------------------------
def login(username: str, password: str) -> dict | None:
    u = one("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    if not u:
        return None
    return {"id": u["id"], "username": u["username"], "name": u["name"], "role": u["role"], "grade": u["grade"]}


def get_user(uid: int) -> dict | None:
    u = one("SELECT * FROM users WHERE id=?", (uid,))
    if not u:
        return None
    return {"id": u["id"], "username": u["username"], "name": u["name"], "role": u["role"], "grade": u["grade"]}


# ---------------------------------------------------------------------------
# 课程 / 章节 / 进度
# ---------------------------------------------------------------------------
def list_courses(category: str = "") -> list[dict]:
    sql = "SELECT * FROM courses"
    args: tuple = ()
    if category and category != "全部":
        sql += " WHERE category=?"
        args = (category,)
    sql += " ORDER BY id"
    return rows(sql, args)


def get_course(cid: int) -> dict | None:
    c = one("SELECT * FROM courses WHERE id=?", (cid,))
    if not c:
        return None
    c["chapters"] = rows("SELECT * FROM chapters WHERE course_id=? ORDER BY sort_order", (cid,))
    c["tags"] = _j(c["tags"], [])
    return c


def course_progress(uid: int, cid: int) -> dict:
    total = one("SELECT COUNT(*) AS n FROM chapters WHERE course_id=?", (cid,))["n"]
    done = one("SELECT COUNT(*) AS n FROM progress WHERE student_id=? AND course_id=? AND completed=1", (uid, cid))["n"]
    return {"total": total, "done": done, "percent": round(done * 100 / total) if total else 0}


def mark_progress(uid: int, cid: int, chapter_id: int, completed: bool = True) -> dict:
    run("INSERT INTO progress(student_id,course_id,chapter_id,completed,updated_at) VALUES(?,?,?,?,?) "
        "ON CONFLICT(student_id,chapter_id) DO UPDATE SET completed=excluded.completed, updated_at=excluded.updated_at",
        (uid, cid, chapter_id, 1 if completed else 0, _now()))
    return course_progress(uid, cid)


def completed_chapter_ids(uid: int, cid: int) -> list[int]:
    return [r["chapter_id"] for r in rows(
        "SELECT chapter_id FROM progress WHERE student_id=? AND course_id=? AND completed=1", (uid, cid))]


def student_overview(uid: int) -> dict:
    courses = list_courses()
    total_chapters = sum(one("SELECT COUNT(*) AS n FROM chapters WHERE course_id=?", (c["id"],))["n"] for c in courses)
    done_chapters = one("SELECT COUNT(*) AS n FROM progress WHERE student_id=? AND completed=1", (uid,))["n"]
    exams = rows("SELECT * FROM exams WHERE student_id=? AND status='submitted'", (uid,))
    scores = [e["score"] for e in exams]
    return {
        "courses": len(courses),
        "learning": sum(1 for c in courses if course_progress(uid, c["id"])["done"] > 0),
        "chapter_percent": round(done_chapters * 100 / total_chapters) if total_chapters else 0,
        "exam_count": len(exams),
        "avg_score": round(sum(scores) / len(scores)) if scores else 0,
        "recent_exams": exams[-4:][::-1],
    }


def course_cards(uid: int, category: str = "") -> list[dict]:
    out = []
    for c in list_courses(category):
        item = dict(c)
        item["progress"] = course_progress(uid, c["id"])
        item["papers"] = len(rows("SELECT id FROM papers WHERE course_id=? AND status='published'", (c["id"],)))
        out.append(item)
    return out


# ---------------------------------------------------------------------------
# 试卷 / 考试
# ---------------------------------------------------------------------------
def list_papers(course_id: int | None = None, published_only: bool = False) -> list[dict]:
    sql = "SELECT p.*, c.title AS course_title FROM papers p LEFT JOIN courses c ON c.id=p.course_id WHERE 1=1"
    args: tuple = ()
    if course_id:
        sql += " AND p.course_id=?"
        args = (course_id,)
    if published_only:
        sql += " AND p.status='published'"
    sql += " ORDER BY p.id"
    out = rows(sql, args)
    for p in out:
        p["question_ids"] = _j(p["question_ids"], [])
        p["question_count"] = len(p["question_ids"])
        p["total_score"] = p["question_count"] * 10
    return out


def get_paper(pid: int) -> dict | None:
    p = one("SELECT p.*, c.title AS course_title FROM papers p LEFT JOIN courses c ON c.id=p.course_id WHERE p.id=?", (pid,))
    if not p:
        return None
    p["question_ids"] = _j(p["question_ids"], [])
    p["question_count"] = len(p["question_ids"])
    p["total_score"] = p["question_count"] * 10
    return p


def paper_questions(pid: int, with_answer: bool = False) -> list[dict]:
    paper = get_paper(pid)
    if not paper:
        return []
    result = []
    for qid in paper["question_ids"]:
        q = _get_question_raw(connect(), qid)
        if not q:
            continue
        item = {
            "id": q["id"], "type": q["type"], "stem": q["stem"],
            "options": _j(q["options"], []), "difficulty": q["difficulty"], "knowledge": q["knowledge"],
        }
        if with_answer:
            item["answer"] = _j(q["answer"], [])
            item["analysis"] = q["analysis"]
        result.append(item)
    return result


def ongoing_exam(uid: int, pid: int) -> dict | None:
    return one("SELECT * FROM exams WHERE student_id=? AND paper_id=? AND status='ongoing' ORDER BY id DESC LIMIT 1", (uid, pid))


def start_exam(uid: int, uname: str, pid: int) -> dict:
    paper = get_paper(pid)
    if not paper:
        raise ValueError("试卷不存在")
    if paper["status"] != "published":
        raise ValueError("该试卷尚未发布")
    existing = ongoing_exam(uid, pid)
    if existing:
        existing["answers"] = _j(existing["answers"], {})
        existing["questions"] = paper_questions(pid)
        return existing
    qs = paper_questions(pid)
    started = _now()
    eid = run(
        "INSERT INTO exams(paper_id,student_id,student_name,paper_title,answers,started_at,status,details,total_count) "
        "VALUES(?,?,?,?,?,?,'ongoing','[]',?)",
        (pid, uid, uname, paper["title"], "{}", started, len(qs)),
    )
    return {
        "id": eid, "paper_id": pid, "paper_title": paper["title"], "student_id": uid,
        "student_name": uname, "answers": {}, "started_at": started, "status": "ongoing",
        "duration_min": paper["duration_min"], "total_count": len(qs), "questions": qs,
    }


def get_exam(eid: int, uid: int) -> dict | None:
    e = one("SELECT * FROM exams WHERE id=? AND student_id=?", (eid, uid))
    if not e:
        return None
    e["answers"] = _j(e["answers"], {})
    e["details"] = _j(e["details"], [])
    e["status"] = "submitted" if e["status"] == "submitted" else "ongoing"
    e["paper"] = get_paper(e["paper_id"])
    return e


def save_exam_answers(eid: int, uid: int, answers: dict) -> bool:
    e = one("SELECT id FROM exams WHERE id=? AND student_id=? AND status='ongoing'", (eid, uid))
    if not e:
        return False
    run("UPDATE exams SET answers=? WHERE id=?", (json.dumps(answers, ensure_ascii=False), eid))
    return True


def submit_exam(eid: int, uid: int, answers: dict, elapsed_sec: int = 0) -> dict:
    e = one("SELECT * FROM exams WHERE id=? AND student_id=?", (eid, uid))
    if not e:
        raise ValueError("考试记录不存在")
    if e["status"] == "submitted":
        return exam_report(eid, uid)
    paper = get_paper(e["paper_id"])
    qs = []
    for qid in paper["question_ids"]:
        q = _get_question_raw(connect(), qid)
        if q:
            qs.append(q)
    details = _grade(qs, answers)
    score = score_of(details)
    correct = sum(1 for d in details if d["correct"])
    run("UPDATE exams SET answers=?,submitted_at=?,elapsed_sec=?,score=?,correct_count=?,total_count=?,status=?,details=? WHERE id=?",
        (json.dumps(answers, ensure_ascii=False), _now(), int(elapsed_sec or 0), score, correct, len(qs),
         "submitted", json.dumps(details, ensure_ascii=False), eid))
    for d in details:
        if not d["correct"]:
            run("INSERT INTO wrong_answers(exam_id,question_id,student_id,my_answer,resolved,created_at) VALUES(?,?,?,?,0,?)",
                (eid, d["question"]["id"], uid, json.dumps(d["my_answer"]), _now()))
    return exam_report(eid, uid)


def exam_report(eid: int, uid: int) -> dict:
    e = get_exam(eid, uid)
    if not e:
        raise ValueError("考试记录不存在")
    if e["status"] != "submitted":
        raise ValueError("考试尚未交卷")
    paper = get_paper(e["paper_id"])
    details = e["details"]
    total = e["total_count"] or len(details)
    weak: dict[str, dict] = {}
    for d in details:
        kp = d["question"]["knowledge"]
        slot = weak.setdefault(kp, {"knowledge": kp, "total": 0, "correct": 0})
        slot["total"] += 1
        slot["correct"] += 1 if d["correct"] else 0
    weak_points = []
    for slot in weak.values():
        slot["mastery"] = round(slot["correct"] * 100 / slot["total"])
        weak_points.append(slot)
    weak_points.sort(key=lambda x: x["mastery"])
    return {
        "exam": e,
        "paper": paper,
        "score": e["score"],
        "total_score": total * 10,
        "correct_count": e["correct_count"],
        "total_count": total,
        "accuracy": round(e["correct_count"] * 100 / total) if total else 0,
        "passed": e["score"] >= (paper["pass_score"] if paper else 60),
        "pass_score": paper["pass_score"] if paper else 60,
        "details": details,
        "weak_points": weak_points,
    }


def exam_history(uid: int) -> list[dict]:
    out = rows("SELECT * FROM exams WHERE student_id=? AND status='submitted' ORDER BY submitted_at DESC", (uid,))
    for e in out:
        e["answers"] = _j(e["answers"], {})
        e["total_score"] = (e["total_count"] or 0) * 10
        e["accuracy"] = round(e["correct_count"] * 100 / e["total_count"]) if e["total_count"] else 0
    return out


# ---------------------------------------------------------------------------
# 错题本
# ---------------------------------------------------------------------------
def list_wrong(uid: int, unresolved_only: bool = False) -> list[dict]:
    sql = ("SELECT w.*, q.type, q.stem, q.options, q.answer, q.analysis, q.difficulty, q.knowledge, "
           "e.paper_title FROM wrong_answers w JOIN questions q ON q.id=w.question_id "
           "JOIN exams e ON e.id=w.exam_id WHERE w.student_id=?")
    if unresolved_only:
        sql += " AND w.resolved=0"
    sql += " ORDER BY w.id DESC"
    out = rows(sql, (uid,))
    for w in out:
        w["my_answer"] = _j(w["my_answer"], [])
        w["options"] = _j(w["options"], [])
        w["answer"] = _j(w["answer"], [])
    return out


def check_wrong(uid: int, wid: int, answer: list) -> dict:
    w = one("SELECT * FROM wrong_answers WHERE id=? AND student_id=?", (wid, uid))
    if not w:
        raise ValueError("错题不存在")
    q = _get_question_raw(connect(), w["question_id"])
    right = _j(q["answer"], [])
    mine = sorted(answer or [])
    correct = sorted(right) == mine
    return {"correct": correct, "answer": right, "analysis": q["analysis"], "question_id": q["id"]}


def resolve_wrong(uid: int, wid: int, resolved: bool = True) -> bool:
    w = one("SELECT id FROM wrong_answers WHERE id=? AND student_id=?", (wid, uid))
    if not w:
        return False
    run("UPDATE wrong_answers SET resolved=? WHERE id=?", (1 if resolved else 0, wid))
    return True


def delete_wrong(uid: int, wid: int) -> bool:
    w = one("SELECT id FROM wrong_answers WHERE id=? AND student_id=?", (wid, uid))
    if not w:
        return False
    run("DELETE FROM wrong_answers WHERE id=?", (wid,))
    return True


# ---------------------------------------------------------------------------
# 管理端：题库
# ---------------------------------------------------------------------------
def list_questions(course_id: int | None = None, qtype: str = "", keyword: str = "") -> list[dict]:
    sql = ("SELECT q.*, c.title AS course_title FROM questions q LEFT JOIN courses c ON c.id=q.course_id WHERE 1=1")
    args: tuple = ()
    if course_id:
        sql += " AND q.course_id=?"
        args += (course_id,)
    if qtype:
        sql += " AND q.type=?"
        args += (qtype,)
    if keyword:
        sql += " AND (q.stem LIKE ? OR q.knowledge LIKE ?)"
        args += (f"%{keyword}%", f"%{keyword}%")
    sql += " ORDER BY q.id"
    out = rows(sql, args)
    for q in out:
        q["options"] = _j(q["options"], [])
        q["answer"] = _j(q["answer"], [])
    return out


def get_question(qid: int) -> dict | None:
    q = _get_question_raw(connect(), qid)
    if not q:
        return None
    q["options"] = _j(q["options"], [])
    q["answer"] = _j(q["answer"], [])
    return q


def create_question(data: dict) -> int:
    q = _normalize_question(data)
    return run("INSERT INTO questions(course_id,type,stem,options,answer,analysis,difficulty,knowledge,created_at) "
               "VALUES(?,?,?,?,?,?,?,?,?)", (*q, _now()))


def update_question(qid: int, data: dict) -> bool:
    q = _normalize_question(data)
    run("UPDATE questions SET course_id=?,type=?,stem=?,options=?,answer=?,analysis=?,difficulty=?,knowledge=? WHERE id=?",
        (*q, qid))
    return True


def _normalize_question(data: dict) -> tuple:
    typ = data.get("type", "single")
    opts = data.get("options") or []
    if typ == "judge":
        opts = [{"key": "T", "text": "正确"}, {"key": "F", "text": "错误"}]
    elif isinstance(opts, str):
        opts = [x.strip() for x in opts.splitlines() if x.strip()]
        opts = [{"key": chr(ord("A") + i), "text": t} for i, t in enumerate(opts)]
    answer = data.get("answer") or []
    if isinstance(answer, str):
        answer = [a.strip().upper() for a in answer.replace(",", " ").split() if a.strip()]
    return (
        int(data.get("course_id") or 1), typ, str(data.get("stem") or "").strip(),
        json.dumps(opts, ensure_ascii=False), json.dumps(answer), str(data.get("analysis") or "").strip(),
        data.get("difficulty") or "medium", str(data.get("knowledge") or "").strip() or "综合",
    )


def delete_question(qid: int) -> bool:
    run("DELETE FROM questions WHERE id=?", (qid,))
    for p in rows("SELECT id,question_ids FROM papers"):
        ids = _j(p["question_ids"], [])
        if qid in ids:
            ids.remove(qid)
            run("UPDATE papers SET question_ids=? WHERE id=?", (json.dumps(ids), p["id"]))
    return True


# ---------------------------------------------------------------------------
# 管理端：组卷
# ---------------------------------------------------------------------------
def create_paper(data: dict) -> int:
    ids = [int(x) for x in (data.get("question_ids") or [])]
    return run("INSERT INTO papers(title,course_id,description,duration_min,pass_score,question_ids,status,created_at) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (str(data.get("title") or "未命名试卷").strip(), int(data.get("course_id") or 1),
                str(data.get("description") or "").strip(), int(data.get("duration_min") or 30),
                int(data.get("pass_score") or 60), json.dumps(ids), data.get("status") or "offline", _now()))


def update_paper(pid: int, data: dict) -> bool:
    fields, args = [], []
    for key in ("title", "course_id", "description", "duration_min", "pass_score", "status"):
        if key in data:
            fields.append(f"{key}=?")
            args.append(data[key])
    if "question_ids" in data:
        fields.append("question_ids=?")
        args.append(json.dumps([int(x) for x in data["question_ids"]]))
    if not fields:
        return False
    args.append(pid)
    run(f"UPDATE papers SET {','.join(fields)} WHERE id=?", tuple(args))
    return True


def delete_paper(pid: int) -> bool:
    run("DELETE FROM papers WHERE id=?", (pid,))
    run("DELETE FROM exams WHERE paper_id=?", (pid,))
    return True


# ---------------------------------------------------------------------------
# 管理端：成绩分析 / 学员管理
# ---------------------------------------------------------------------------
def analytics() -> dict:
    exams = rows("SELECT * FROM exams WHERE status='submitted'")
    total = len(exams)
    passed = sum(1 for e in exams if e["score"] >= 60)
    bins = [{"label": "0-59", "min": 0, "max": 59, "count": 0},
            {"label": "60-69", "min": 60, "max": 69, "count": 0},
            {"label": "70-79", "min": 70, "max": 79, "count": 0},
            {"label": "80-89", "min": 80, "max": 89, "count": 0},
            {"label": "90-100", "min": 90, "max": 100, "count": 0}]
    mastery: dict[str, dict] = {}
    for e in exams:
        for d in _j(e["details"], []):
            kp = d.get("question", {}).get("knowledge", "综合")
            slot = mastery.setdefault(kp, {"knowledge": kp, "total": 0, "correct": 0})
            slot["total"] += 1
            slot["correct"] += 1 if d.get("correct") else 0
        score = e["score"]
        for b in bins:
            if b["min"] <= score <= b["max"]:
                b["count"] += 1
                break
    for slot in mastery.values():
        slot["mastery"] = round(slot["correct"] * 100 / slot["total"]) if slot["total"] else 0
    knowledge = sorted(mastery.values(), key=lambda x: x["mastery"])
    return {
        "total_exams": total,
        "passed": passed,
        "pass_rate": round(passed * 100 / total) if total else 0,
        "avg_score": round(sum(e["score"] for e in exams) / total) if total else 0,
        "score_distribution": bins,
        "knowledge_mastery": knowledge,
        "recent_exams": sorted(exams, key=lambda e: e["submitted_at"] or "", reverse=True)[:8],
    }


def list_students() -> list[dict]:
    out = []
    for u in rows("SELECT * FROM users WHERE role='student' ORDER BY id"):
        exams = rows("SELECT score FROM exams WHERE student_id=? AND status='submitted'", (u["id"],))
        done = one("SELECT COUNT(*) AS n FROM progress WHERE student_id=? AND completed=1", (u["id"],))["n"]
        item = {
            "id": u["id"], "username": u["username"], "name": u["name"], "grade": u["grade"],
            "exam_count": len(exams), "avg_score": round(sum(e["score"] for e in exams) / len(exams)) if exams else 0,
            "chapters_done": done,
        }
        item["courses"] = []
        for c in list_courses():
            p = course_progress(u["id"], c["id"])
            if p["done"]:
                item["courses"].append({"title": c["title"], "percent": p["percent"], "color": c["color"], **p})
        out.append(item)
    return out


def overview() -> dict:
    return {
        "users": one("SELECT COUNT(*) AS n FROM users WHERE role='student'")["n"],
        "courses": one("SELECT COUNT(*) AS n FROM courses")["n"],
        "questions": one("SELECT COUNT(*) AS n FROM questions")["n"],
        "papers": one("SELECT COUNT(*) AS n FROM papers")["n"],
        "exams": one("SELECT COUNT(*) AS n FROM exams WHERE status='submitted'")["n"],
        "wrong": one("SELECT COUNT(*) AS n FROM wrong_answers WHERE resolved=0")["n"],
        "recent_exams": sorted(rows("SELECT * FROM exams WHERE status='submitted'"),
                               key=lambda e: e["submitted_at"] or "", reverse=True)[:5],
    }
