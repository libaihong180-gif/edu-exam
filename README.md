# EduExam · 在线考试培训系统

> 零依赖开箱即跑的「在线教育 + 考试测评」双系统作品。学员端覆盖课程学习、在线考试、成绩报告、错题本；管理端覆盖题库、组卷、成绩分析和学员管理。数据使用 SQLite 持久化，前端原生 HTML/CSS/JS + 手绘 SVG 图表，无任何 CDN 或第三方前端依赖。

---

## 一、作品概述

| 项目 | 说明 |
| --- | --- |
| 项目名称 | EduExam 在线考试培训系统 |
| 作品方向 | 在线教育 / 在线考试 / 教务管理（学员端 + 管理端双系统） |
| 启动方式 | `python run.py`，自动探测 18104 起可用端口 |
| 运行依赖 | Python 3.8+ 标准库（http.server + sqlite3），无需 pip install |
| 数据存储 | `data/eduexam.db`，首次启动自动建表并写入演示数据 |
| 演示账号 | 学员 `student01` / 管理员 `admin`，密码统一 `123456` |

**为什么做这个作品**：在线教育是主流业务品类，考试系统天然需要「学员端 + 管理端」双角色、状态机（未开始 / 进行中 / 已交卷）、自动判分与统计分析。相比 CRUD Demo，它更能体现对真实业务流程、权限边界和数据建模的理解。

---

## 二、双系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                     浏览器 (原生 SPA)                        │
│   index.html + style.css + app.js（SVG 图表 / 无 CDN）        │
└───────────────────────────┬──────────────────────────────────┘
                            │ fetch JSON (X-Token)
┌───────────────────────────▼──────────────────────────────────┐
│               Python 标准库 ThreadingHTTPServer              │
│                    app/server.py（路由分发）                  │
│         ┌────────────────────┴────────────────────┐          │
│         │                                         │          │
│  学员端 API（认证用户）                    管理端 API（RBAC 校验）│
│  /api/courses  /api/exams                 /api/admin/questions │
│  /api/wrong    /api/report                /api/admin/papers    │
│         │                                 /api/admin/analytics │
│         └────────────────────┬────────────────────┘          │
│                    app/db.py（业务逻辑 + SQL）                 │
└───────────────────────────┬──────────────────────────────────┘
                            │
                    SQLite 数据持久化
        users / courses / chapters / questions / papers /
        exams / wrong_answers / progress
```

- **认证与权限**：登录签发内存 Token，请求头 `X-Token` 携带；`/api/admin/*` 统一校验 `role=admin`，学员越权返回 403。
- **双端切换**：顶部「学员端 / 管理端」分段控件切换菜单与数据视图；管理员可预览学员端（使用演示学员数据），学员切换管理端会提示需要管理员权限。
- **考试状态机**：`ongoing → submitted`，启动时恢复未交卷考试；交卷后自动判分、生成逐题解析、沉淀错题、刷新统计。
- **零依赖**：没有 FastAPI、没有 Vue、没有图表库；雷达图、环形图、直方图均为手写 SVG。

---

## 三、功能清单

### 学员端

| 功能 | 说明 |
| --- | --- |
| 学习首页 | 问候语、学习统计、继续学习、最近成绩、推荐课程 |
| 课程中心 | 课程卡片、分类筛选（编程语言 / 前端 / 后端 / 数据库 / 计算机基础）、学习进度条 |
| 课程详情 | 章节列表、视频占位、开始学习标记完成、配套测评入口 |
| 在线考试 | 从题库按试卷组卷、单选 / 多选 / 判断混合、答题卡跳转、倒计时、标记题目、进度条、交卷确认、超时自动交卷 |
| 成绩报告 | 总分环、正确率、逐题答案与解析、知识点掌握度 SVG 雷达图、薄弱知识点排序、复习建议 |
| 错题本 | 自动收集错题、重做判分、查看解析、标记已掌握、移除 |
| 考试记录 | 历史成绩列表、提交时间、用时、正确率、通过状态、报告回看 |

### 管理端

| 功能 | 说明 |
| --- | --- |
| 数据概览 | 学员 / 课程 / 题目 / 试卷 / 考试 / 错题核心指标、最近考试动态、快捷入口 |
| 题库管理 | 题目列表、关键词与课程 / 题型筛选、新增 / 编辑 / 删除、单选 / 多选 / 判断、难度、知识点标签 |
| 组卷管理 | 手动勾选题目组卷、时长与及格分设置、发布 / 下线、编辑、删除 |
| 成绩分析 | 考试通过率环形图、分数分布直方图、知识点掌握度条形图（全部 SVG 手绘） |
| 学员管理 | 学员列表、考试次数与平均分、逐课程学习进度详情 |
| 双端切换 | 顶部角色视图切换，菜单与数据随角色变化 |

---

## 四、快速开始

```bash
# 进入项目目录
cd F:/mywork/edu-exam

# 一键启动（零依赖）
python run.py
```

浏览器打开终端提示的地址（默认 <http://127.0.0.1:18104>）。若 18104 被占用会自动探测后续端口；也可通过环境变量指定：

```bash
EDUEXAM_PORT=9000 python run.py
EDUEXAM_NO_BROWSER=1 python run.py   # 不自动打开浏览器（截图 / 测试场景）
```

**推荐体验路径**：

1. 点击「学员端」快速进入 → 首页查看学习概览
2. 课程中心 → 选一门课 → 点击章节「开始学习」
3. 在线考试 → 选择「Python 基础能力测评」→ 答题、标记、切题
4. 交卷 → 查看成绩报告与雷达图 → 错题本重做
5. 顶部切换「管理端」或用 `admin` 登录 → 题库新增一道题 → 组卷发布一套试卷 → 查看成绩分析

> 演示数据会在首次启动时自动写入；如需恢复初始状态，停止服务后删除 `data/eduexam.db` 再启动即可。

---

## 五、界面截图（真实交互后截取）

| 学员首页 | 在线考试答题中 |
| --- | --- |
| ![学员首页](docs/screenshots/01-student-home.png) | ![在线考试答题中](docs/screenshots/02-exam-in-progress.png) |

| 成绩报告（雷达图） | 管理端题库 |
| --- | --- |
| ![成绩报告](docs/screenshots/03-score-report.png) | ![管理端题库](docs/screenshots/04-admin-question-bank.png) |

截图脚本会真实登录、答题、交卷后再截图，不是静态 Mock 页面：

```bash
python docs/capture_screenshots.py
```

---

## 六、API 接口表

所有接口返回 JSON；写操作需携带 `X-Token` 请求头；管理端接口额外校验管理员角色。

### 公共 / 认证

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/constants` | 题型、难度、试卷状态枚举 |
| POST | `/api/login` | 登录，返回 `{user, token}` |
| POST | `/api/logout` | 退出登录 |

### 学员端

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/courses?category=` | 课程卡片列表（含个人进度），可按分类筛选 |
| GET | `/api/courses/:id` | 课程详情（章节、完成状态、配套试卷） |
| GET | `/api/overview` | 学员学习总览与最近成绩 |
| POST | `/api/progress` | 标记章节完成 / 取消完成 |
| GET | `/api/papers?course_id=` | 已发布试卷列表 |
| GET | `/api/exams/current?paper_id=` | 获取未交卷考试（断点续答） |
| POST | `/api/exams/start` | 开始 / 恢复考试 |
| GET | `/api/exams/:id` | 考试详情 |
| GET | `/api/exams/:id/report` | 成绩报告（分数、解析、薄弱知识点） |
| POST | `/api/exams/:id/save` | 暂存答案 |
| POST | `/api/exams/:id/submit` | 交卷判分，生成错题 |
| GET | `/api/exams/history` | 考试历史 |
| GET | `/api/wrong` | 错题本 |
| POST | `/api/wrong/:id/check` | 错题重做判分 |
| DELETE | `/api/wrong/:id` | 移除错题 |

### 管理端（需 admin）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/admin/overview` | 平台核心指标 |
| GET | `/api/admin/questions?course_id=&type=&keyword=` | 题库列表与筛选 |
| GET | `/api/admin/questions/:id` | 题目详情 |
| POST | `/api/admin/questions` | 新增题目 |
| PUT | `/api/admin/questions/:id` | 编辑题目 |
| DELETE | `/api/admin/questions/:id` | 删除题目（同步清理试卷引用） |
| GET | `/api/admin/papers` | 试卷列表 |
| GET | `/api/admin/question-bank` | 组卷用题库 |
| POST | `/api/admin/papers` | 新建试卷 |
| PUT | `/api/admin/papers/:id` | 编辑试卷 / 发布 / 下线 |
| DELETE | `/api/admin/papers/:id` | 删除试卷及关联考试记录 |
| GET | `/api/admin/analytics` | 通过率、分数分布、知识点掌握度 |
| GET | `/api/admin/students` | 学员列表与学习进度 |

---

## 七、数据模型

| 表 | 关键字段 | 用途 |
| --- | --- | --- |
| `users` | username, role, grade | 学员 / 管理员账号与 RBAC 角色 |
| `courses` | title, category, teacher, color | 课程信息 |
| `chapters` | course_id, title, duration | 课程章节 |
| `questions` | type, stem, options, answer, analysis, difficulty, knowledge | 题库 |
| `papers` | question_ids, duration_min, pass_score, status | 试卷与发布状态 |
| `exams` | answers, status, score, details, elapsed_sec | 考试状态机与成绩快照 |
| `wrong_answers` | exam_id, question_id, my_answer, resolved | 错题收集与掌握状态 |
| `progress` | student_id, chapter_id, completed | 学习进度 |

---

## 八、测试与验收

```bash
# 端到端测试（真实浏览器交互，34 项断言）
python docs/e2e_test.py
```

覆盖：登录、菜单渲染、课程筛选、章节学习、考试进入、选项作答、题目切换、标记、答题卡跳转、交卷确认、判分与报告、雷达图、错题收集与移除、考试记录、退出与管理员登录、双端菜单切换、题库 CRUD、试卷发布 / 下线、成绩分析图表、学员进度详情、切回学员端。全部断言通过。

手动验收路径：`python run.py` → 登录 → 选课 → 考试 → 交卷 → 看成绩 → 错题本 → 管理端题库 CRUD。

---

## 九、项目结构

```
edu-exam/
├── run.py                    # 一键启动，端口自动探测
├── README.md
├── LICENSE                   # MIT
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── config.py             # 路径、端口、演示账号、枚举
│   ├── db.py                 # SQLite 建表 / 种子数据 / 业务与判分逻辑
│   └── server.py             # HTTP 路由、认证、RBAC、静态资源
├── web/
│   ├── index.html            # 登录页 + 应用外壳
│   ├── style.css             # 清新教育风格设计系统
│   └── app.js                # SPA 路由、页面渲染、SVG 图表、考试交互
├── data/                     # SQLite 数据库（运行时生成）
└── docs/
    ├── e2e_test.py           # 34 项端到端测试
    ├── capture_screenshots.py# 真实交互截图脚本
    └── screenshots/          # 4 张作品截图
```

---

## 十、生产演进路线

本作品以「零依赖可运行」为第一目标，真实生产环境可按以下路径演进：

1. **服务层**：`http.server` → FastAPI / Spring Boot，接入连接池、异步任务、限流与统一异常处理。
2. **存储层**：SQLite → PostgreSQL；考试记录分库分表，题目与成绩做读写分离；引入 Redis 缓存试卷与排行榜。
3. **认证权限**：内存 Token → JWT + Refresh Token，RBAC 细化到课程 / 试卷级数据权限，接入统一身份认证。
4. **考试可靠性**：答案暂存改为定时 + 断点续传；交卷幂等处理；独立判分服务与消息队列削峰；防作弊（切屏检测、随机卷、IP 限流）。
5. **前端工程化**：原生 JS → Vue3 + TypeScript + Vite，组件化与状态管理（Pinia），图表换 ECharts，增加响应式与无障碍支持。
6. **业务扩展**：课程视频点播、作业与讨论区、证书体系、智能推荐错题、学习行为埋点与数据仓库。
7. **部署运维**：Docker 化、Nginx 反向代理、蓝绿发布、日志监控与告警。

---

## 十一、License

MIT License，详见 [LICENSE](LICENSE)。
