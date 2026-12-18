# TestPilotAI

> 面向真实项目的通用软件测试智能体

TestPilotAI 将源码理解、测试规划、执行观察与失败复盘串成一条可追溯的闭环。它不依赖预置用例库，而是从所选项目和测试目标出发，生成受约束的测试用例，在 Python / JavaScript 环境中运行，再依据真实反馈调整后续策略，最终形成包含断言结果、执行轨迹与审查建议的报告。

## 核心功能

- **多来源工作区**：接入本地项目目录、ZIP、公开 GitHub 仓库，或在普通对话中管理独立工作区与附件。默认过滤隐藏项、敏感凭据、依赖目录和符号链接。
- **源码分析**：扫描文件、符号与依赖关系，对焦点模块进行排序，并在上下文预算内整理源码摘要；对常见密钥进行脱敏。
- **Agent 测试闭环**：支持 `oneshot`、`adaptive`、`balanced` 三种策略，在 4–32 个用例的预算内完成“规划 → 执行 → 观察 → 再规划”。
- **受约束执行**：模型输出 JSON 测试 DSL，仅描述对象构造、接口调用、断言与异常判断；由独立工作进程执行，不生成任意 shell 命令。
- **独立失败审查**：对失败与异常案例进行分类、解释和修复建议，并可重新执行修正后的用例。审查结论仅作建议，不替代人工判断。
- **本地工作台**：浏览文件树、预览源码、设置上下文、查看测试报告与执行轨迹，并导出 CSV / JSON；修改文件先生成差异，确认后写入并自动备份。
- **归档与离线预览**：随附示例、历史实验和报告可离线查看；也可在本地服务中回放冻结的测试计划。

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+（仅在执行 JavaScript 用例时需要）

项目只使用 Python 标准库，无需安装 `pip` 或 `npm` 依赖。

### 启动服务

Windows 双击 `start.bat`，或直接运行：

```powershell
python app.py
```

macOS / Linux 可运行：

```sh
sh start.sh
# 或
python3 app.py
```

浏览器会自动打开 `http://127.0.0.1:8765/`。可通过 `--port` 更换端口、用 `--no-browser` 禁止自动打开页面，按 `Ctrl+C` 退出服务。

如果只想浏览归档结果，可直接打开 `TestPilotAI_交互预览.html`。离线页面支持查看报告和报告问答，但不能访问真实项目、重新执行测试或请求在线模型。

### 配置模型

1. 在左侧点击 **设置**，选择 DeepSeek、OpenAI 或自定义 OpenAI 兼容接口。
2. 填写 API Key，点击 **获取模型列表** 并选择模型；也支持手动输入模型 ID。
3. 点击 **测试模型** 验证 JSON 响应后保存配置。

自定义接口需兼容 `GET /models` 与 `POST /chat/completions`。Base URL 填写服务根地址，不要附加 `/models` 或 `/chat/completions`；远程连接必须使用 HTTPS，HTTP 仅允许本机回环地址。

API Key 只保存在当前页面的 JavaScript 内存中，经本机服务转发给模型供应商，不写入配置文件、聊天记录或测试子进程。刷新、关闭页面或点击清除密钥后，页面中的引用即失效。

### 开始测试

1. **新建项目**：选择本地文件夹、导入 ZIP，或填入公开 GitHub 仓库与分支；也可以新建普通对话并添加附件。
2. **确定范围**：浏览文件树，选择上下文文件与测试焦点模块，在输入框描述测试目标。
3. **运行任务**：选择在线模型、测试策略与用例预算，确认代码可信并授权传输必要源码后执行。也可对随附示例选择历史归档回放。
4. **查看结果**：检查用例状态、断言明细、工具轨迹、失败审查与修复验证，按需导出 CSV / JSON。

> 在线测试会把必要的源码、需求与测试结果发送给所选模型服务商，并可能产生相应费用。归档回放只重新执行冻结计划，不会重新生成用例；历史变异与审查证据保持原样。

## 项目架构

核心链路如下：

```text
项目接入 → 静态扫描 → 受约束规划 → 受控执行 → 观察与再规划 → 独立审查 → 报告与归档
```

```text
TestPilotAI/
├─ app.py                     # 本地 HTTP 服务、接口与异步任务
├─ web/index.html             # 单页工作台
├─ testpilot/
│  ├─ cli.py                  # 命令行入口
│  ├─ project.py              # 源文件过滤、符号扫描、焦点排序、上下文与脱敏
│  ├─ acquire.py              # 获取公开 GitHub 仓库归档
│  ├─ workspace.py            # 项目/对话工作区、附件、快照与修改提案
│  ├─ llm.py                  # Chat Completions 模型适配层
│  ├─ schema.py               # 测试 DSL 定义与输出校验
│  ├─ agent.py                # 生成、执行、观察、再规划与预算控制
│  ├─ runner.py               # Python / Node.js 执行调度
│  ├─ worker.py / worker.mjs  # 受控子进程中的 DSL 工作进程
│  └─ review.py               # 独立失败审查与修复复验
├─ evaluation/                # 基线、变异定义、对照实验与事后复验
├─ examples/                  # 示例被测项目：科学计算器、JS Inventory
├─ results/                   # 已归档的实验结果与报告
├─ verify.py                  # 离线回放与接口验证
├─ verify_provider.py         # 模型适配与密钥边界验证（本机模拟服务）
├─ verify_workspace.py        # 工作区读写与修改保护验证（本机模拟服务）
├─ TestPilotAI_交互预览.html
├─ start.bat / start.sh
└─ README.md
```

模块职责可以概括为四层：

| 层次 | 主要模块 | 职责 |
| --- | --- | --- |
| 接入与工作区 | `project.py`、`acquire.py`、`workspace.py` | 安全读取项目、整理上下文、管理附件与可控文件修改 |
| 模型与规划 | `llm.py`、`schema.py`、`agent.py` | 适配模型、约束输出格式，完成测试规划与反馈循环 |
| 执行与审查 | `runner.py`、`worker.py`、`worker.mjs`、`review.py` | 执行 Python / JavaScript 用例，收集结果并审查失败 |
| 界面与评估 | `app.py`、`web/index.html`、`evaluation/`、`results/` | 提供本地工作台、任务接口、对照实验与历史证据 |

应用数据默认保存在 `~/TestPilotAI`，可通过环境变量 `TESTPILOT_HOME` 修改位置。普通对话与会话记录保存在该数据目录中，项目历史与文件修改备份也会写入对应工作区的数据目录。

## 命令行

只做静态检查（不需要 API Key，也不执行项目代码）：

```sh
python -m testpilot.cli --project examples/calculator-source --inspect
```

运行在线测试（会隐藏输入 API Key，`--trust` 表示已确认代码可信并允许发送源码）：

```sh
python -m testpilot.cli --project examples/calculator-source --trust \
  --focus calculator.py --mode balanced --budget 24 --review --out run.json
```

查看模型列表：

```sh
python -m testpilot.cli --provider openai --list-models
```

命令行支持本地目录与公开 GitHub 仓库，更多参数可通过 `python -m testpilot.cli --help` 查看。

## 验证与归档

仓库提供三组无需付费 API 的验证入口：

```sh
python verify.py
python verify_provider.py
python verify_workspace.py
```

- `verify.py`：回放原始实验记录，检查固定用例、接口与回放链路。
- `verify_provider.py`：通过本机模拟服务验证模型发现、接口参数、密钥隔离与 HTTP 防护。
- `verify_workspace.py`：通过本机模拟服务验证文件树、附件、修改提案、确认写入、备份与越界防护。

`evaluation/` 保存基线、变异与对照实验逻辑，`results/` 保存已有实验证据。原始归档用于复现与课程对照，正式重跑在线实验前请先备份原始结果。

## 安全边界

- **仅运行可信代码**：执行器虽然限制环境变量、超时和可调用的 DSL 操作，但子进程不是操作系统级沙箱；被测源码本身仍可能执行任意行为。
- **语言支持范围**：仅自动执行 Python 与 JavaScript 用例；Java、C++ 等文件可参与静态分析和上下文理解，不提供自动执行。
- **谨慎传输源码**：不要把 API Key、密码、私有凭据或无权上传的代码交给在线模型。脱敏只能降低常见泄露风险，不能保证识别所有敏感信息。
- **受控写入文件**：修改提案只在用户确认后生效，写入前会校验文件哈希并备份原文件；不提供任意 shell、删除文件或跨目录递归修改。
- **保留历史证据**：归档回放不会重新生成测试或重算变异结果；需要新的动态结论时，应运行在线任务并保存新报告，不要覆盖原始实验数据。
