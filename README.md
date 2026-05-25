# Task & Analytics Microservice

企业级任务管理与效能分析微服务，基于 FastAPI + SQLAlchemy + pandas 构建。

## 功能特性

- 用户注册、登录、JWT Token 刷新与受保护接口认证
- 任务 CRUD，支持状态/优先级过滤与分页
- SQLAlchemy ORM 模型：User、Category、Task、AuditLog
- 基于 pandas DataFrame、向量化运算与 GroupBy 的个人效能分析
- 任务报表导出为 CSV/Excel
- Docker 容器化部署，内置 SSH 调试通道

## 快速开始

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## 运行测试

```bash
pytest
```

## Docker 部署

```bash
docker build -t dogfooding .
docker run -p 8000:8000 -p 22:22 dogfooding
```

默认 SSH 账号为 `root`，密码为 `password`。
