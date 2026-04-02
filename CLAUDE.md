# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

产品文档位于/Users/yinbo/AI_Project/AI_jubensha/docs/2026-03-31-ai-murder-mystery-design.md

## 上下文加载规则

在开始工作前，你必须：

1. 读取 `.claude/context/operations.jsonl` 文件
2. 分析最近的操作记录，了解：
   - 哪些文件被修改过
   - 运行过什么命令
   - 有没有失败的操作
3. 基于历史记录，继续未完成的工作

## 项目概述
这是一个AI驱动的单人剧本杀产品，用户以纯侦探视角参与，所有嫌疑人角色由AI扮演，无需读本、无需等待队友，随时随地可以体验完整的剧本杀推理乐趣。

核心特性：
- 零门槛体验：开局直接进入案发现场，无冗长读本环节
- 高自由度：用户完全主导探案节奏，可自由选择对话、搜证、推理路径
- 无限 replay：AI动态生成剧本，每次开局都是全新案件
- 沉浸感强：AI角色有独立人设和行为逻辑，互动自然真实

---

## 技术架构
```
[前端] React/Vue 单页应用
    ↓ HTTP/WebSocket
[后端] FastAPI 服务
    ↓
[会话存储] 抽象存储层（内存/Redis双模式兼容）
    ↓
[LLM服务] 大模型API（GPT-4/Claude/智谱AI等）
```

### 技术栈规范
- **后端**：Python 3.10+，FastAPI框架
- **前端**：React 18+ / Vue 3+
- **日志**：loguru，日志按日期存储在`log/`目录
- **虚拟环境**：项目根目录下`venv/`文件夹
- **存储设计**：
  - 抽象会话存储接口，统一封装会话操作
  - 双引擎实现：`MemoryStorage`（开发/小规模场景，开箱即用）和 `RedisStorage`（生产/大规模场景）
  - 通过配置文件`STORAGE_TYPE`切换，业务层无需感知底层实现

---

## 核心模块说明
### 后端模块
| 模块 | 功能 |
|------|------|
| 会话管理模块 | 管理用户游戏会话，存储会话状态，多用户隔离 |
| 案件生成模块 | 调用大模型动态生成逻辑自洽、证据链完整的案件 |
| 对话处理模块 | 处理用户输入，调用大模型生成符合人设的AI回复，维护对话历史 |
| 线索管理模块 | 存储和管理用户已收集的线索，不可篡改，避免重复生成 |
| 游戏控制模块 | 计时、轮次计数、结束逻辑判断，超时/超轮次强制结案 |
| 结案复盘模块 | 生成结案报告，判断用户指认是否正确，提供探案复盘 |

### 前端模块
| 页面 | 功能 |
|------|------|
| 首页 | 产品介绍、开始新案件入口 |
| 游戏主界面 | 三栏布局：左侧嫌疑人列表、中间对话区、右侧线索面板 |
| 结案报告页 | 案件真相展示、探案数据复盘、得分统计 |

---

## 核心接口规范
所有接口统一响应格式：
```json
{
  "code": 0, // 0成功，非0错误
  "msg": "success",
  "data": {}
}
```

主要接口：
- `POST /api/game/start`：开始新案件，返回session_id和案件信息
- `POST /api/game/send_message`：发送用户消息，返回AI回复和新线索
- `GET /api/game/clues`：获取当前会话所有线索
- `POST /api/game/accuse`：指认凶手，返回结案报告
- `GET /api/game/status`：获取游戏状态（剩余时间、当前轮次）

---

## 常用开发命令
### 环境准备
```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 后端开发
```bash
# 启动开发服务器
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# 运行测试（测试文件统一放在tests/目录）
pytest tests/
pytest tests/test_api.py -v  # 运行单个测试文件
```

### 前端开发（假设使用React）
```bash
cd frontend
npm install
npm run dev  # 启动开发服务器
npm run build  # 生产构建
```

---

## 开发规范
1. **代码质量**：遵循Python最佳实践，添加必要注释
2. **日志**：使用loguru记录错误、警告、信息等级别日志，存储在`log/`目录，以日期命名（如`2026-03-31.log`）
3. **AI角色规则**：所有AI回复必须严格遵守人设一致性、服从用户指令、真凶合理掩盖行为不自爆
4. **案件生成要求**：生成的案件必须逻辑自洽，证据链完整，真凶唯一，难度中等适合30分钟破解
