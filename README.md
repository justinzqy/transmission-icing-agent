# 输电线路覆冰风险预警 AI Agent 原型

本项目是一个简单可运行的“输电线路覆冰风险预警 AI Agent”原型。

## 核心流程

气象数据输入 → 规则模型初判 → 大模型 Agent 分析 → 自动生成预警报告

## 文件说明

- `index.html`：前端页面
- `server.py`：后端 Agent 接口，负责风险初判和调用大模型 API
- `requirements.txt`：Python 依赖
- `.env.example`：环境变量示例，不要把真实 Key 上传到 GitHub

## 运行方法

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

把 `.env.example` 复制成 `.env`，然后填入你的 OpenRouter API Key。

```bash
cp .env.example .env
```

如果暂时没有 API Key，也可以不填。系统会自动使用本地规则报告作为兜底结果。

### 3. 启动后端

```bash
python server.py
```

看到类似下面内容说明启动成功：

```text
Running on http://127.0.0.1:8000
```

### 4. 打开前端

双击打开 `index.html`，或者在浏览器中打开该文件。

点击“运行 AI Agent 分析”，即可生成覆冰风险报告。

## 注意事项

1. API Key 只能放在后端 `.env` 文件里，不要写进 HTML。
2. 当前版本适合作为课程项目、申请材料、GitHub Demo 或原型系统。
3. 后续可以继续扩展：
   - 接入实时气象数据 API；
   - 接入输电线路覆冰图像识别模型；
   - 增加历史覆冰数据库；
   - 部署到云服务器。
