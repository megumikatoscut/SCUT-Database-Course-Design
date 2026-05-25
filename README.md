# 华南理工大学数据库系统课程设计项目

本项目是华南理工大学数据库系统课程设计作品，实现了一个面向学生、教师和教务管理员的学籍与课程管理系统。项目提供 Flask Web 端与 PyQt5 桌面端双端的代码，便于课程展示、功能验收和后续扩展。

## 功能概览

- 学生端：课程查看、选课、成绩查询、补考信息查看、公告查看。
- 教师端：课程学生名单查看、成绩录入、成绩文件导入与导出、公告查看。
- 教务端：学生与教师管理、课程创建与排课、调课、补考安排、成绩锁定、公告管理。
- 数据库：基于 PostgreSQL，包含用户、学院、学生、教师、课程、选课、公告、补考和调课等核心表。

## 技术栈

- Python 3.10+
- Flask
- PostgreSQL
- psycopg2
- openpyxl
- PyQt5（桌面端）

## 目录结构

```text
.
├── web_app.py                  # Flask Web 端入口
├── db_helper.py                # 数据库连接、建表和业务数据访问
├── templates/                  # Web 页面模板
├── static/                     # Web 静态样式
├── ui_login.py                 # PyQt5 桌面端登录入口
├── ui_admin.py                 # PyQt5 教务端界面
├── ui_teacher.py               # PyQt5 教师端界面
├── ui_student.py               # PyQt5 学生端界面
├── ui_components.py            # 桌面端通用组件
├── theme.py                    # 桌面端主题和资源路径
├── reset_database.py           # 重置并初始化数据库
├── seed_students.py            # 生成测试学生账号
├── seed_teachers.py            # 生成测试教师账号
├── web_requirements.txt        # Web 端依赖
├── requirements.txt            # 完整依赖
├── setup_web_env.ps1           # Windows Web 环境初始化脚本
├── start_web.ps1               # Windows Web 启动脚本
└── db_config.example.json      # 数据库配置示例，请勿提交真实密码
```

## 快速运行 Web 端

1. 准备 PostgreSQL 数据库，并确认数据库地址、端口、库名、用户名和密码可用。
2. 在项目目录打开 PowerShell，初始化虚拟环境并安装依赖：

```powershell
.\setup_web_env.ps1
```

3. 启动 Web 服务：

```powershell
.\start_web.ps1
```

4. 浏览器访问：

```text
http://127.0.0.1:5000/
```

5. 在首页填写数据库连接信息，测试连接成功后即可登录或注册账号。

## 手动运行方式

如果不使用 PowerShell 脚本，可以手动执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r web_requirements.txt
.\.venv\Scripts\python.exe web_app.py
```

也可以通过环境变量提供数据库配置：

```powershell
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="5432"
$env:DB_NAME="postgres"
$env:DB_USER="postgres"
$env:DB_PASSWORD="your_password"
```

## 初始化数据库

首次运行前，可以执行以下命令创建数据表和学院基础数据：

```powershell
.\.venv\Scripts\python.exe db_helper.py
```

如需清空业务表并重新初始化：

```powershell
.\.venv\Scripts\python.exe reset_database.py
```

生成测试账号：

```powershell
.\.venv\Scripts\python.exe seed_students.py
.\.venv\Scripts\python.exe seed_teachers.py
```

测试脚本生成的学生、教师账号默认密码为 `123456`。

## 桌面端运行

桌面端依赖 PyQt5。安装完整依赖后可运行：

```powershell
python -m pip install -r requirements.txt
python ui_login.py
```

桌面端同样需要在登录界面填写数据库连接信息。

## 数据库配置说明

仓库中只保留 `db_config.example.json` 作为配置示例。真实的数据库地址、用户名和密码属于敏感信息。

推荐方式：

- Web 端直接在首页填写连接信息。
- 本地开发时通过环境变量 `DB_HOST`、`DB_PORT`、`DB_NAME`、`DB_USER`、`DB_PASSWORD` 配置。
- 如需本地配置文件，请复制示例文件为 `db_config.json` 并自行填写。
