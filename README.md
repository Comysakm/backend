# 项目介绍文档

## 项目概述

本项目是一个基于 Flask 的 Web 服务，用于管理地质模型数据，支持上传、更新、查询和下载地质模型文件（`vox`、`vti`、`poctree`、`voctree`），并提供按数值范围生成点云数据（`vtp` 格式，gzip 压缩）功能。

### 主要功能
- **模型管理**：
  - 上传新地质模型（`vox` 文件），自动生成 `vti`、`poctree`、`voctree` 文件。
  - 更新模型版本，保持文件生成逻辑一致。
  - 查询模型元信息和版本详情。
  - 下载指定模型版本的文件（支持 `vox`、`vti`、`poctree`、`voctree`）。
- **点云生成**：
  - 根据模型 ID、版本号和数值范围，动态生成 `vtkPolyData`（`.vtp` 格式），在内存中生成并返回 gzip 压缩文件。
- **异步支持**：
  - 预留 Celery 异步任务支持，适合处理大文件（如点云生成）。
- **安全性**：
  - 环境变量管理敏感信息（如数据库 URI 和密钥）。
- **日志与监控**：
  - 详细记录 API 操作耗时、文件大小、压缩率。
  - 提供健康检查端点，便于服务监控。

### 技术栈
- **后端框架**：Flask
- **数据库**：MySQL（通过 Flask-SQLAlchemy）
- **数据处理**：NumPy、VTK
- **日志**：Python logging
- **环境管理**：python-dotenv

### 项目结构
```plaintext
├── app/
│   ├── __init__.py           # Flask 应用工厂，初始化扩展和蓝图
│   ├── extensions.py         # 初始化 Flask-SQLAlchemy 和 Flask-Migrate
│   ├── models/               # 数据库模型
│   │   ├── __init__.py
│   │   ├── geological_model.py
│   │   ├── model_version.py
│   │   ├── model_file.py
│   ├── api/
│   │   ├── models_api/       # 模型管理 API
│   │   │   ├── __init__.py
│   │   │   ├── upload.py
│   │   │   ├── update_version.py
│   │   │   ├── get_model_info_by_id.py
│   │   │   ├── download.py
│   │   │   ├── generate_vtp.py
│   │   ├── versions_api/     # 版本管理 API（未详细实现）
│   ├── utils/                # 文件转换工具
│   │   ├── vti_converter.py
│   │   ├── point_octree_converter.py
│   │   ├── volume_octree_converter.py
├── config.py                 # 配置管理（开发/生产环境）
├── run.py                    # 应用启动入口
├── log/                      # 日志目录
├── Uploads/                  # 文件上传目录
├── .env                      # 环境变量配置文件
```

## 数据库表设计

数据库使用 MySQL，通过 Flask-SQLAlchemy 定义模型。以下是三个核心表的结构和关系。

### 1. `geological_models` 表
存储地质模型的元信息。

| 字段名                 | 类型         | 描述                              | 约束             |
|------------------------|--------------|-----------------------------------|------------------|
| `model_id`            | VARCHAR(50)  | 模型唯一标识                      | 主键             |
| `name`                | VARCHAR(100) | 模型名称                          | 非空             |
| `description`         | TEXT         | 模型描述                          | 可空             |
| `location`            | VARCHAR(100) | 模型地理位置                      | 可空             |
| `current_version_id`  | VARCHAR(50)  | 当前版本 ID                       | 可空，外键       |
| `current_version_number` | INTEGER   | 当前版本号                        | 可空             |
| `create_by`           | INTEGER      | 创建者 ID                         | 非空             |
| `create_time`         | DATETIME     | 创建时间                          | 非空             |
| `update_time`         | DATETIME     | 更新时间                          | 非空             |

- **关系**：
  - 一对多：一个模型对应多个版本（`model_versions`）。
  - 外键：`current_version_id` 引用 `model_versions.version_id`。

### 2. `model_versions` 表
存储模型的版本信息。

| 字段名            | 类型         | 描述                              | 约束             |
|-------------------|--------------|-----------------------------------|------------------|
| `version_id`      | VARCHAR(50)  | 版本唯一标识                      | 主键             |
| `model_id`        | VARCHAR(50)  | 所属模型 ID                       | 非空，外键       |
| `version_number`  | INTEGER      | 版本号（从 1 开始递增）          | 非空             |
| `description`     | TEXT         | 版本描述                          | 可空             |
| `grid_size_x`     | INTEGER      | X 方向网格尺寸                    | 非空             |
| `grid_size_y`     | INTEGER      | Y 方向网格尺寸                    | 非空             |
| `grid_size_z`     | INTEGER      | Z 方向网格尺寸                    | 非空             |
| `spacing_x`       | FLOAT        | X 方向网格间距                    | 非空             |
| `spacing_y`       | FLOAT        | Y 方向网格间距                    | 非空             |
| `spacing_z`       | FLOAT        | Z 方向网格间距                    | 非空             |
| `spacing_unit`    | VARCHAR(10)  | 间距单位（如 m）                  | 非空             |
| `create_by`       | INTEGER      | 创建者 ID                         | 非空             |
| `create_time`     | DATETIME     | 创建时间                          | 非空             |
| `update_time`     | DATETIME     | 更新时间                          | 非空             |

- **关系**：
  - 外键：`model_id` 引用 `geological_models.model_id`。
  - 一对多：一个版本对应多个文件（`model_files`）。

### 3. `model_files` 表
存储模型版本的文件信息。

| 字段名            | 类型         | 描述                              | 约束             |
|-------------------|--------------|-----------------------------------|------------------|
| `file_id`         | VARCHAR(50)  | 文件唯一标识                      | 主键             |
| `model_id`        | VARCHAR(50)  | 所属模型 ID                       | 非空，外键       |
| `version_id`      | VARCHAR(50)  | 所属版本 ID                       | 非空，外键       |
| `file_path`       | VARCHAR(255) | 文件相对路径（`model_id/version_id/filename.ext`） | 非空             |
| `file_format`     | VARCHAR(10)  | 文件格式（`vox`, `vti`, `poctree`, `voctree`） | 非空             |
| `file_size_bytes` | BIGINT       | 文件大小（字节）                  | 非空             |
| `create_by`       | INTEGER      | 创建者 ID                         | 非空             |
| `create_time`     | DATETIME     | 创建时间                          | 非空             |
| `update_time`     | DATETIME     | 更新时间                          | 非空             |

- **关系**：
  - 外键：`model_id` 引用 `geological_models.model_id`。
  - 外键：`version_id` 引用 `model_versions.version_id`。
- **索引建议**：
  ```sql
  CREATE INDEX idx_file_format ON model_files (file_format);
  CREATE INDEX idx_model_version ON model_versions (model_id, version_number);
  ```

### 数据库关系图
```plaintext
geological_models
  ├── model_id (PK)
  ├── current_version_id → model_versions.version_id
  │
model_versions
  ├── version_id (PK)
  ├── model_id (FK) → geological_models.model_id
  │
model_files
  ├── file_id (PK)
  ├── model_id (FK) → geological_models.model_id
  ├── version_id (FK) → model_versions.version_id
```

## 接口文档

以下是基于 `app/api/models_api/*` 的核心 API 接口，包含请求方法、参数、响应和示例。

### 1. 上传新模型
- **路径**：`POST /api/v1/models/upload`
- **描述**：上传新地质模型（`vox` 文件），自动生成 `vti`、`poctree`、`voctree` 文件，保存到数据库和文件系统。
- **请求参数**：
  - **Form Data**：
    - `file`：`vox` 文件（multipart/form-data）。
    - `name`：模型名称（字符串）。
    - `description`：模型描述（字符串，可选）。
    - `location`：模型地理位置（字符串，可选）。
    - `grid_size_x/y/z`：网格尺寸（整数）。
    - `spacing_x/y/z`：网格间距（浮点数）。
    - `spacing_unit`：间距单位（字符串，默认 `m`）。
- **响应**：
  - **成功**（201）：
    ```json
    {
      "success": true,
      "message": "Successfully uploaded new model with vox, vti, poctree, and voctree files.",
      "model_id": "<model_id>",
      "version_id": "<version_id>"
    }
    ```
  - **错误**：
    - 400：文件格式错误、参数缺失。
    - 500：服务器错误。
- **示例**：
  ```bash
  curl -X POST \
       -H "Authorization: Bearer <token>" \
       -F "file=@data.vox" \
       -F "name=区块X模型" \
       -F "description=油藏模型" \
       -F "location=区块X" \
       -F "grid_size_x=676" \
       -F "grid_size_y=676" \
       -F "grid_size_z=210" \
       -F "spacing_x=20.0" \
       -F "spacing_y=20.0" \
       -F "spacing_z=20.0" \
       -F "spacing_unit=m" \
       http://localhost:5000/api/v1/models/upload
  ```

### 2. 更新模型版本
- **路径**：`POST /api/v1/models/update/<model_id>`
- **描述**：为指定模型上传新版本（`vox` 文件），生成 `vti`、`poctree`、`voctree` 文件，更新当前版本。
- **请求参数**：
  - **路径参数**：`model_id`（字符串）。
  - **Form Data**：
    - `file`：`vox` 文件。
    - `description`：版本描述（字符串，可选）。
    - `grid_size_x/y/z`：网格尺寸（整数）。
    - `spacing_x/y/z`：网格间距（浮点数）。
    - `spacing_unit`：间距单位（字符串，默认 `m`）。
- **响应**：
  - **成功**（201）：
    ```json
    {
      "success": true,
      "message": "Successfully uploaded version <version_number> with vox, vti, poctree, and voctree files.",
      "version_id": "<version_id>"
    }
    ```
  - **错误**：
    - 404：模型不存在。
    - 400：文件格式错误、参数缺失。
    - 500：服务器错误。
- **示例**：
  ```bash
  curl -X POST \
       -H "Authorization: Bearer <token>" \
       -F "file=@data.vox" \
       -F "description=Version 2" \
       -F "grid_size_x=676" \
       -F "grid_size_y=676" \
       -F "grid_size_z=210" \
       -F "spacing_x=20.0" \
       -F "spacing_y=20.0" \
       -F "spacing_z=20.0" \
       http://localhost:5000/api/v1/models/update/abc123
  ```

### 3. 获取模型信息
- **路径**：`GET /api/v1/models/get_model_info/<model_id>`
- **描述**：查询指定模型的元信息和当前版本详情，包括所有文件类型的下载 URL。
- **请求参数**：
  - **路径参数**：`model_id`（字符串）。
- **响应**：
  - **成功**（200）：
    ```json
    {
      "success": true,
      "data": {
        "model_id": "abc123",
        "name": "区块X油藏模型",
        "description": "油藏模型描述",
        "location": "区块X",
        "current_version_number": 2,
        "create_time": "2025-10-16T15:59:00Z",
        "update_time": "2025-10-16T16:05:00Z",
        "current_version_info": {
          "version_id": "xyz789",
          "version_number": 2,
          "description": "Version 2",
          "grid_size_x": 676,
          "grid_size_y": 676,
          "grid_size_z": 210,
          "spacing_x": 20.0,
          "spacing_y": 20.0,
          "spacing_z": 20.0,
          "spacing_unit": "m",
          "create_time": "2025-10-16T16:05:00Z",
          "update_time": "2025-10-16T16:05:00Z",
          "files": {
            "vox": {
              "file_id": "file123",
              "download_url": "http://localhost:5000/api/v1/models/download/abc123/2/vox"
            },
            "vti": {
              "file_id": "file456",
              "download_url": "http://localhost:5000/api/v1/models/download/abc123/2/vti"
            },
            "poctree": {
              "file_id": "file789",
              "download_url": "http://localhost:5000/api/v1/models/download/abc123/2/poctree"
            },
            "voctree": {
              "file_id": "file012",
              "download_url": "http://localhost:5000/api/v1/models/download/abc123/2/voctree"
            }
          },
          "generate_vtp_url": "http://localhost:5000/api/v1/models/generate-vtp/abc123/2/vox"
        }
      }
    }
    ```
  - **错误**：
    - 404：模型不存在。
    - 500：服务器错误。
- **示例**：
  ```bash
  curl http://localhost:5000/api/v1/models/get_model_info/abc123
  ```

### 4. 下载模型文件
- **路径**：`GET /api/v1/models/download/<model_id>/<version_number>/<file_format>`
- **描述**：下载指定模型版本的文件（`vox`、`vti`、`poctree`、`voctree`）。
- **请求参数**：
  - **路径参数**：
    - `model_id`（字符串）。
    - `version_number`（整数）。
    - `file_format`（字符串：`vox`、`vti`、`poctree`、`voctree`）。
- **响应**：
  - **成功**（200）：文件流，`Content-Disposition: attachment; filename=<filename>`。
  - **错误**：
    - 404：模型、版本、文件不存在或无权限。
    - 500：服务器错误。
- **示例**：
  ```bash
  curl -H "Authorization: Bearer <token>" \
       http://localhost:5000/api/v1/models/download/abc123/2/vti
  ```

### 5. 生成点云（VTP）
- **路径**：`POST /api/v1/models/generate-vtp/<model_id>/<version_number>/<file_format>`
- **描述**：根据模型 ID、版本号和数值范围，从 `vox` 文件生成点云（`vtkPolyData`，`.vtp` 格式，gzip 压缩），内存生成，直接返回。
- **请求参数**：
  - **路径参数**：
    - `model_id`（字符串）。
    - `version_number`（整数）。
    - `file_format`（字符串，必须为 `vox`）。
  - **JSON Body**：
    - `min_val`：数值范围下限（浮点数）。
    - `max_val`：数值范围上限（浮点数）。
- **响应**：
  - **成功**（200）：`pointcloud.vtp.gz` 文件流，`Content-Disposition: attachment; filename=<filename>.vtp.gz`。
  - **错误**：
    - 400：参数错误、范围内无数据。
    - 404：模型、版本、文件不存在或无权限。
    - 500：服务器错误。
- **示例**：
  ```bash
  curl -X POST \
       -H "Authorization: Bearer <token>" \
       -H "Content-Type: application/json" \
       -d '{"min_val": 10, "max_val": 100}' \
       http://localhost:5000/api/v1/models/generate-vtp/abc123/2/vox
  ```

### 6. 获取模型列表
- **路径**：`GET /api/models`
- **描述**：查询当前用户有权限访问的所有地质模型列表，返回模型元信息和当前版本信息。
- **请求参数**：
  - **查询参数**（可选）：
    - `page`：页码（整数，默认 1，需大于 0）。
    - `per_page`：每页数量（整数，默认 10，需在 1 到 100 之间）。
    - `name`：按模型名称模糊搜索（字符串，可选）。
    - `location`：按地理位置模糊搜索（字符串，可选）。
- **响应**：
  - **成功**（200）：
    ```json
    {
      "success": true,
      "data": {
        "total": 2,
        "page": 1,
        "per_page": 10,
        "models": [
          {
            "model_id": "abc123",
            "name": "区块X油藏模型",
            "description": "油藏模型描述",
            "location": "区块X",
            "current_version_number": 2,
            "create_time": "2025-10-16T15:59:00Z",
            "update_time": "2025-10-16T16:05:00Z",
            "current_version_info": {
              "version_id": "xyz789",
              "version_number": 2,
              "description": "Version 2",
              "grid_size_x": 676,
              "grid_size_y": 676,
              "grid_size_z": 210,
              "spacing_x": 20.0,
              "spacing_y": 20.0,
              "spacing_z": 20.0,
              "spacing_unit": "m",
              "create_time": "2025-10-16T16:05:00Z",
              "update_time": "2025-10-16T16:05:00Z",
              "files": {
                "vox": {
                  "file_id": "file123",
                  "download_url": "http://localhost:5000/api/models/download/abc123/2/vox"
                },
                "vti": {
                  "file_id": "file456",
                  "download_url": "http://localhost:5000/api/models/download/abc123/2/vti"
                },
                "poctree": {
                  "file_id": "file789",
                  "download_url": "http://localhost:5000/api/models/download/abc123/2/poctree"
                },
                "voctree": {
                  "file_id": "file012",
                  "download_url": "http://localhost:5000/api/models/download/abc123/2/voctree"
                }
              },
              "generate_vtp_url": "http://localhost:5000/api/models/generate-vtp/abc123/2/vox"
            }
          },
          {
            "model_id": "def456",
            "name": "区块Y模型",
            "description": "地质勘探模型",
            "location": "区块Y",
            "current_version_number": 1,
            "create_time": "2025-10-15T10:00:00Z",
            "update_time": "2025-10-15T10:00:00Z",
            "current_version_info": {
              "version_id": "uvw123",
              "version_number": 1,
              "description": "Initial version",
              "grid_size_x": 500,
              "grid_size_y": 500,
              "grid_size_z": 150,
              "spacing_x": 15.0,
              "spacing_y": 15.0,
              "spacing_z": 15.0,
              "spacing_unit": "m",
              "create_time": "2025-10-15T10:00:00Z",
              "update_time": "2025-10-15T10:00:00Z",
              "files": {
                "vox": {
                  "file_id": "file789",
                  "download_url": "http://localhost:5000/api/models/download/def456/1/vox"
                }
              },
              "generate_vtp_url": "http://localhost:5000/api/models/generate-vtp/def456/1/vox"
            }
          }
        ]
      }
    }
- **示例**：
  ```bash
  curl -H "Authorization: Bearer <token>" \
       http://localhost:5000/api/v1/models/get_model_list
  ```

### 7. 健康检查
- **路径**：`GET /health`
- **描述**：检查服务运行状态。
- **认证**：无。
- **响应**：
  - **成功**（200）：`"OK"`
  - **错误**（500）：服务器错误。
- **示例**：
  ```bash
  curl http://localhost:5000/health
  ```

## 部署与运行

### 1. 依赖安装
```bash
pip install -r requirements.txt
```

### 2. 环境变量配置
创建 `.env` 文件：
```bash
SECRET_KEY=your_secret_key
JWT_SECRET_KEY=your_jwt_secret
DEV_DATABASE_URL=mysql+mysqlconnector://root:123456@localhost/geological_data_db
PROD_DATABASE_URL=mysql+mysqlconnector://prod_user:prod_pass@prod_host/geological_data_db
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
PORT=5000
FLASK_CONFIG=development
```

### 3. 数据库初始化
```bash
flask db init
flask db migrate
flask db upgrade
```

### 4. 启动服务
  ```bash
  python run.py
  ```

## 日志与监控
- **日志路径**：
  - API 日志：`log/pointcloud_with_verts.log`（`generate_vtp.py`）。
  - 前端日志：`log/frontend_logs/`（通过 `/save-log` 接口）。
- **监控**：
  - `/health` 端点检查服务状态。

