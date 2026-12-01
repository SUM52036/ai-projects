---
title: 专注自习室预约系统
emoji: 📚
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
license: mit
---

# 专注自习室预约系统

> Flask + SQLite + Bootstrap 5 实现的毕业设计项目——专注自习室座位预约管理平台。

## 项目简介

本系统面向高校自习室场景，提供座位预约、专注计时、评价反馈等核心功能。学生可通过网页端浏览自习室、预约座位并开启专注计时，管理员可进行学生管理、预约监控、数据导出等操作。系统内置爽约检测、敏感词过滤等自动化特性。

## 技术栈

| 层       | 技术                          |
| -------- | ----------------------------- |
| 后端框架 | Flask 3.x                     |
| ORM      | Flask-SQLAlchemy (SQLAlchemy) |
| 数据库   | SQLite                        |
| 前端 UI  | Bootstrap 5.3 + Bootstrap Icons |
| 模板引擎 | Jinja2                        |
| Excel 导出 | openpyxl                    |
| 定时任务 | Python threading              |

## 功能清单

### 学生端

| 功能             | 说明                                         |
| ---------------- | -------------------------------------------- |
| 自习室浏览       | 查看自习室列表、座位实时状态（支持定时刷新） |
| 时段预约         | 选择开始时间与使用时长，按座位预约           |
| 专注计时         | 核心特色功能——番茄钟式计时器，记录专注时长   |
| 预约记录管理     | 查看历史预约、取消未开始预约                 |
| 评价功能         | 对已完成的预约进行打分和文字评价             |

### 管理端

| 功能             | 说明                                         |
| ---------------- | -------------------------------------------- |
| 学生用户管理     | 查看用户列表、禁用/启用账号                  |
| 自习室与座位管理 | 增删自习室、分配座位、设置维护状态           |
| 预约监控         | 查看全部预约、手动标记爽约                   |
| 违规处理         | 查看违规记录、标记已处理                     |
| 公告管理         | 发布/编辑/删除公告                           |
| Excel 导出       | 导出预约记录和用户列表为 .xlsx 文件          |

### 系统特性

| 特性             | 说明                                         |
| ---------------- | -------------------------------------------- |
| 爽约检测         | 后台定时任务，超时未专注自动标记爽约         |
| 敏感词过滤       | 评价提交时自动检测并拦截敏感词               |
| 操作日志         | 记录用户登录、预约、评价等关键操作           |
| 系统参数配置     | 可配置爽约阈值等系统参数                     |

## 快速开始

### 环境要求

- Python 3.10+
- pip

### 安装运行

```bash
# 1. 进入项目目录
cd 自习室

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 启动应用（首次启动会自动初始化数据库）
python app.py
```

打开浏览器访问 http://127.0.0.1:5000

### 默认账号

| 角色   | 用户名    | 密码      |
| ------ | --------- | --------- |
| 管理员 | `admin`   | `admin123` |
| 学生   | `student1` | `123456`  |

## 项目结构

```
自习室/
├── app.py                # Flask 主应用（路由、初始化）
├── models.py             # 数据模型定义（User, Room, Seat, Reservation 等）
├── service.py            # 业务逻辑层（各种 Service 静态方法类）
├── scheduler.py          # 后台定时任务（爽约检测）
├── requirements.txt      # 依赖列表
├── focus_room.db         # SQLite 数据库文件（运行后自动生成）
├── static/
│   └── style.css         # 自定义样式
└── templates/
    ├── base.html         # 基础布局模板
    ├── login.html        # 登录页
    ├── index.html        # 学生首页
    ├── rooms.html        # 自习室列表
    ├── room.html         # 自习室详情（座位状态）
    ├── book.html         # 预约页面
    ├── reservations.html # 我的预约
    ├── focus.html        # 专注计时器
    ├── focus_sessions.html # 专注记录
    ├── review.html       # 评价页面
    ├── announcements.html # 公告列表
    ├── error.html        # 错误页面
    └── admin/
        ├── dashboard.html     # 管理后台首页
        ├── users.html         # 用户管理
        ├── rooms.html         # 自习室管理
        ├── seats.html         # 座位管理
        ├── reservations.html  # 预约监控
        ├── violations.html    # 违规记录
        ├── announcements.html # 公告管理
        ├── logs.html          # 操作日志
        ├── config.html        # 系统配置
        └── sensitive_words.html # 敏感词管理
```

## 数据模型

| 模型               | 说明                       |
| ------------------ | -------------------------- |
| `User`             | 用户（student / admin）    |
| `Room`             | 自习室                     |
| `Seat`             | 座位（关联 Room）          |
| `Reservation`      | 预约记录（关联 User, Seat）|
| `FocusSession`     | 专注计时会话               |
| `Review`           | 用户评价                   |
| `Announcement`     | 系统公告                   |
| `OperationLog`     | 操作日志                   |
| `SystemConfig`     | 系统配置参数               |
| `Violation`        | 违规记录                   |
| `SensitiveWord`    | 敏感词库                   |

## API 路由

| 路由                          | 方法   | 说明                 |
| ----------------------------- | ------ | -------------------- |
| `/api/seats/<room_id>`        | GET    | 获取指定自习室座位状态 |
| `/api/refresh`                | POST   | 刷新座位状态         |
| `/api/focus/start`            | POST   | 开始专注计时         |
| `/api/focus/stop`             | POST   | 停止专注计时         |
| `/api/health`                 | GET    | 健康检查             |
| `/admin/export/reservations`  | GET    | 导出预约记录 Excel   |
| `/admin/export/users`         | GET    | 导出用户列表 Excel   |

## 设计说明

### 统一响应结构

所有 Service 层方法返回 `Result` 对象：
```python
{"code": 0, "message": "success", "data": {...}}
# code=0 表示成功，非 0 表示错误
```

### 权限控制

- `@login_required`：要求登录
- `@admin_required`：要求管理员角色

### 爽约检测机制

后台线程每 60 秒检测一次：
1. 查找 status='active' 且 start_time 超过 `no_show_minutes` 分钟的预约
2. 检查是否有专注记录（已开始专注不算爽约）
3. 无专注记录则自动标记为 no_show 并创建违规记录

### 敏感词过滤

用户提交评价时，`SensitiveWordService.filter_text()` 会扫描内容中是否包含词库中的敏感词，包含则拒绝提交。

## License

仅供毕业设计学习参考使用。
