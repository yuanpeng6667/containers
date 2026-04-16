# CTMS 高级版（示例实现）

该项目提供一个可运行的 CTMS 后端原型，覆盖你提出的验收主线：

- 项目管理：项目创建、状态流转、状态历史追溯
- 任务管理（高级）：项目强关联、生命周期、阻塞/延期原因、依赖、模板化可扩展接口基础
- eTMF：文档项目强关联、Trial/Site level 分类、文档集合联动
- 任务 × eTMF 联动：文档关联任务、文档审批触发任务自动完成
- 中心管理：项目下中心，支持中心维度任务/文档查看
- 监查管理：访视 + 自动生成监查报告并入 eTMF
- 风险质量：风险与 CAPA 关联任务/文档，延期触发风险提示
- 财务：财务记录与 eTMF 凭证文档关联
- 审计追溯：关键操作写入审计日志并按项目导出证据链

## 目录结构

```text
ctms/
  app/
    main.py        # FastAPI 接口层
    models.py      # 领域模型
    service.py     # 业务规则与聚合工作台
  tests/
    test_ctms_service.py
```

## 如何使用（快速开始）

### 1) 安装与启动

```bash
cd ctms
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

启动后默认地址：`http://127.0.0.1:8000`

### 2) 打开 API 文档

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### 3) 最小可跑通示例（按顺序执行）

#### 3.1 创建项目

```bash
curl -s -X POST 'http://127.0.0.1:8000/projects' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "肺癌III期试验",
    "number": "CTMS-001",
    "phase": "III",
    "sponsor": "ABC Pharma",
    "indication": "NSCLC",
    "planned_start": "2026-01-01",
    "planned_end": "2027-12-31",
    "planned_enrollment": 200
  }'
```

返回里的 `id` 即 `project_id`（例如 `proj_xxxxxxxx`）。

#### 3.2 创建任务（必须归属项目）

```bash
curl -s -X POST 'http://127.0.0.1:8000/tasks' \
  -H 'Content-Type: application/json' \
  -d '{
    "project_id": "<project_id>",
    "title": "伦理递交",
    "owner": "PM",
    "dependencies": []
  }'
```

#### 3.3 创建 eTMF 文档

```bash
curl -s -X POST 'http://127.0.0.1:8000/documents' \
  -H 'Content-Type: application/json' \
  -d '{
    "project_id": "<project_id>",
    "title": "研究者会议签到表",
    "doc_type": "meeting",
    "level": "trial",
    "status": "approved",
    "version": "v1"
  }'
```

#### 3.4 查看项目级工作台

```bash
curl -s 'http://127.0.0.1:8000/projects/<project_id>/workspace'
```

会返回模块化聚合结构：`overview`、`tasks(list/kanban/gantt)`、`centers`、`monitoring`、`etmf`、`finance`、`risk_quality`。

#### 3.5 导出项目审计证据链

```bash
curl -s 'http://127.0.0.1:8000/projects/<project_id>/evidence-export'
```

## 核心接口（节选）

- `POST /projects`: 创建项目（生成唯一项目 ID）
- `PATCH /projects/{project_id}/status`: 切换项目状态并记录审计
- `GET /projects/{project_id}/workspace`: 项目级工作台（概览、任务、中心、监查、eTMF、财务、风险质量）
- `POST /tasks`: 创建任务（必须传入项目）
- `PATCH /tasks/{task_id}/status`: 任务生命周期管理
- `GET /tasks/{task_id}/project-tasks`: 从任务跳转项目任务集合
- `POST /documents`: 创建 eTMF 文档（必须归属项目）
- `GET /documents/{doc_id}/project-documents`: 从文档跳转项目文档集合
- `GET /projects/{project_id}/evidence-export`: 按项目导出审计证据链

## 运行测试

```bash
cd ctms
python -m pytest -q
```

## 验收映射

本实现将你的 10 大模块验收点映射为可执行规则与自动化测试，详见 `tests/test_ctms_service.py`。

> 说明：这是“高级 CTMS 的可运行原型”，用于快速验证业务规则与联动逻辑。生产落地仍需接入数据库、权限体系、工作流引擎、电子签名、CSV 验证及 GxP 文档体系。
