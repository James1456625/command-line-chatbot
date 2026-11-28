# 聊天机器人项目：前后端工程结构

本仓库已整理为清晰的前后端两目录结构。

## 目录结构

```text
├── backend/       # FastAPI 后端、SQLite 数据与 Python 测试
├── frontend/      # Vue 3 + Vite 空前端脚手架
├── README.md
└── .gitignore
```

`backend/` 保留原有 FastAPI 应用、聊天业务、数据库和测试代码。API 路径和行为保持不变，旧的 `chat.db` 已迁移到此目录并继续保存原有数据。

`frontend/` 是本次课程准备的 Vue 3 + Vite 最小工程。本次只创建脚手架，尚未接入后端 API，也没有路由、Pinia、TypeScript 或测试配置。

## 后端启动与测试

后端必须在 `backend/` 目录下执行，以保证 `.env`、`chat.db` 和静态页面的相对路径正确。

```bash
cd backend
pip install -r requirements.txt
python main.py
```

也可以使用：

```bash
cd backend
uvicorn app:app --host 0.0.0.0 --port 8000
```

启动后访问：

- 聊天页面：`http://127.0.0.1:8000`
- Swagger 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/health`

运行测试：

```bash
cd backend
pytest -q
```

环境变量模板位于 `backend/.env.example`；本地密钥请复制为 `backend/.env`。

## 前端安装与启动

前端必须在 `frontend/` 目录下执行：

```bash
cd frontend
npm install
npm run dev
```

浏览器访问终端输出的地址（默认：`http://localhost:5173`）。本次前端只是 Vue 3 脚手架，尚未接入 API。

## 接口说明

- `GET /sessions`：获取所有会话
- `POST /sessions`：创建会话
- `GET /sessions/{session_id}/messages`：获取某会话消息记录
- `POST /chat`：发送消息并返回回复
- `GET /chat/stream`：流式聊天接口
- `DELETE /sessions/{session_id}`：删除会话
- `POST /sessions/{session_id}/clear`：清空某会话
