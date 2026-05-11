# 门店员工排班与工时成本系统 (MVP)

## 项目简介

这是一个面向连锁餐饮门店的员工排班与工时成本系统 MVP 后端。核心功能包括：店长创建一周排班、发布、员工确认、系统汇总预估工时成本。

## 技术栈

- **Python**: 3.11+
- **Django**: 5.x
- **Django REST Framework**: 3.14+
- **PostgreSQL**: 15
- **JWT**: django-rest-framework-simplejwt

## 数据表设计 (6张)

1. **users** - 用户表（店长/员工）
2. **stores** - 门店表
3. **employees** - 员工资料表
4. **shift_templates** - 班次模板表
5. **schedules** - 排班表
6. **audit_logs** - 审计日志表

## API 接口 (11个)

| 序号 | 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|------|
| 1 | `/api/auth/login/` | POST | 登录 | 公开 |
| 2 | `/api/employees/` | GET | 门店员工列表 | 店长/员工（只能看自己门店） |
| 3 | `/api/shift-templates/` | GET | 班次模板列表 | 店长/员工（只能看自己门店） |
| 4 | `/api/schedules/` | POST | 创建排班 | 店长 |
| 5 | `/api/schedules/` | GET | 排班列表 | 店长/员工（员工只能看自己的） |
| 6 | `/api/schedules/{id}/` | GET | 排班详情 | 店长/员工 |
| 7 | `/api/schedules/{id}/publish/` | POST | 发布排班 | 店长 |
| 8 | `/api/schedules/{id}/confirm/` | POST | 员工确认排班 | 员工（只能确认自己的） |
| 9 | `/api/schedules/{id}/cancel/` | POST | 取消未发布排班 | 店长 |
| 10 | `/api/schedules/weekly-cost-summary/` | GET | 周工时成本汇总 | 店长/员工 |
| 11 | `/api/audit-logs/` | GET | 审计日志查询 | 店长 |

## 企业级特征

### 1. 简单 RBAC
- **店长角色 (manager)**:
  - 只能维护自己门店的排班
  - 可以创建、发布、取消排班
  - 可以查看所有员工的排班和工时成本
  - 可以查询审计日志

- **员工角色 (employee)**:
  - 只能确认自己的班次
  - 只能查看自己的排班
  - 可以查看门店的工时成本汇总

### 2. 排班冲突检测
- 同一员工同一天同一时间段不能重复排班
- 冲突时返回明确的错误信息，包括冲突的排班详情

## 状态流转

```
draft (草稿) → published (已发布) → confirmed (已确认)
       ↓
  cancelled (已取消)
```

## 快速启动

### Docker 单文件启动

镜像内会自动启动 PostgreSQL、执行 Django 迁移、写入种子数据，并把 `/app` 初始化为 Git 仓库。

```bash
docker build -t store-staff-scheduling-system .
docker run -d -p 18020:8000 --name docker-question-020 store-staff-scheduling-system
```

启动后可用登录接口做 smoke test：

```bash
curl -X POST http://127.0.0.1:18020/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"manager01","password":"manager123"}'
```

也可以检查容器内任务初始现场：

```bash
docker exec docker-question-020 git status --short
```

运行项目测试：

```bash
docker exec docker-question-020 python manage.py test
```

## 种子数据

运行后会自动创建以下数据：

### 店长账号
- 用户名: `manager01`
- 密码: `manager123`
- 姓名: 张店长

### 员工账号
| 用户名 | 密码 | 姓名 | 职位 | 时薪 |
|--------|------|------|------|------|
| employee01 | employee123 | 李小明 | 服务员 | 25.00 |
| employee02 | employee123 | 王小红 | 收银员 | 28.00 |
| employee03 | employee123 | 赵大厨 | 厨师 | 35.00 |

### 门店
- 名称: 中心广场店
- 地址: 上海市浦东新区中心广场101号

### 班次模板
| 名称 | 开始时间 | 结束时间 | 时长(小时) |
|------|----------|----------|------------|
| 早班 | 08:00 | 16:00 | 8 |
| 中班 | 12:00 | 20:00 | 8 |
| 晚班 | 16:00 | 00:00 | 8 |
| 晚班2 | 18:00 | 02:00 | 8 |

## API 接口示例

### 1. 登录

**请求**:
```bash
POST /api/auth/login/
Content-Type: application/json

{
    "username": "manager01",
    "password": "manager123"
}
```

**响应**:
```json
{
    "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user": {
        "id": 1,
        "username": "manager01",
        "email": "manager01@example.com",
        "first_name": "张",
        "last_name": "店长",
        "role": "manager",
        "phone": "13800138001"
    }
}
```

### 2. 获取门店员工列表

**请求**:
```bash
GET /api/employees/
Authorization: Bearer <access_token>
```

### 3. 获取班次模板列表

**请求**:
```bash
GET /api/shift-templates/
Authorization: Bearer <access_token>
```

### 4. 创建排班

**请求**:
```bash
POST /api/schedules/
Authorization: Bearer <access_token>
Content-Type: application/json

{
    "employee": 1,
    "shift_template": 1,
    "schedule_date": "2026-05-05"
}
```

或者指定时间：
```json
{
    "employee": 1,
    "schedule_date": "2026-05-05",
    "start_time": "09:00",
    "end_time": "17:00"
}
```

### 5. 排班列表

**请求**:
```bash
GET /api/schedules/?week_start=2026-05-05&week_end=2026-05-11
Authorization: Bearer <access_token>
```

### 6. 排班详情

**请求**:
```bash
GET /api/schedules/1/
Authorization: Bearer <access_token>
```

### 7. 发布排班

**请求**:
```bash
POST /api/schedules/1/publish/
Authorization: Bearer <access_token>
```

### 8. 员工确认排班

**请求**:
```bash
POST /api/schedules/1/confirm/
Authorization: Bearer <employee_access_token>
```

### 9. 取消未发布排班

**请求**:
```bash
POST /api/schedules/1/cancel/
Authorization: Bearer <access_token>
```

### 10. 周工时成本汇总

**请求**:
```bash
GET /api/schedules/weekly-cost-summary/?date=2026-05-05
Authorization: Bearer <access_token>
```

### 11. 审计日志查询

**请求**:
```bash
GET /api/audit-logs/?module=schedule&action=create
Authorization: Bearer <manager_access_token>
```

## 验收步骤

### 验收步骤 1: 店长登录并创建本周排班

**操作**:
1. 使用店长账号登录获取 token
2. 获取员工列表，记住员工 ID
3. 获取班次模板列表，记住模板 ID
4. 为员工创建多个本周的排班

**预期结果**:
- 登录成功，获取到 access token
- 能看到自己门店的员工列表
- 能看到门店的班次模板
- 排班创建成功，状态为 `draft`

### 验收步骤 2: 测试排班冲突检测

**操作**:
1. 为同一员工在同一天的同一时间段再次创建排班

**预期结果**:
- 创建失败，返回 400 错误
- 响应中包含 `conflicts` 数组，列出冲突的排班详情
- 错误信息明确说明员工在该时间段已有排班

### 验收步骤 3: 发布排班

**操作**:
1. 调用发布接口将草稿状态的排班发布

**预期结果**:
- 排班状态从 `draft` 变为 `published`
- 审计日志中增加一条 `publish` 类型的记录

### 验收步骤 4: 员工登录并确认排班

**操作**:
1. 使用员工账号登录
2. 获取自己的排班列表
3. 对已发布的排班进行确认

**预期结果**:
- 员工登录成功
- 只能看到自己的排班，看不到其他员工的
- 确认后，排班状态从 `published` 变为 `confirmed`
- `confirmed_at` 字段被设置

### 验收步骤 5: 查询周工时成本汇总

**操作**:
1. 调用周工时成本汇总接口，传入本周任意日期

**预期结果**:
- 返回本周总工时和预估总成本
- 按员工汇总的工时和成本
- 成本计算正确：班次小时数 × 员工 hourly_rate

## 成本计算说明

- 成本 = 班次小时数 × 员工 hourly_rate
- 班次小时数 = end_time - start_time
- 如果 end_time <= start_time（如夜班 22:00-06:00），则按跨天计算（加 24 小时）
- 使用 Decimal 类型确保精度

## 外部服务 Mock

以下服务全部为 Mock，不接真实服务：
- **外部考勤机**: 无对接
- **薪资系统**: 无对接
- **消息通知**: 无对接

## 项目结构

```
django-schema/
├── audit/
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── schedules/
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── stores/
│   ├── migrations/
│   ├── management/
│   │   └── commands/
│   │       └── seed_data.py
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── permissions.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── users/
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── .gitignore
├── Dockerfile
├── docker-entrypoint.sh
├── manage.py
├── README.md
└── requirements.txt
```

## 常见问题

### 1. 数据库连接失败
- 确保 PostgreSQL 服务已启动
- 检查 `settings.py` 中的数据库配置

### 2. 迁移失败
- 确保 `AUTH_USER_MODEL = 'users.User'` 配置正确
- 第一次迁移时，确保数据库是空的
- 执行顺序: `makemigrations` → `migrate`

### 3. 权限问题
- 确认用户角色设置正确 (`manager` 或 `employee`)
- 店长需要有关联的门店 (`managed_store`)
- 员工需要有关联的员工资料 (`employee_profile`)
