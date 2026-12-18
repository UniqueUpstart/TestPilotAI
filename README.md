# TestPilot AI — 通用软件测试 Agent (v5.1 · 最终版 · 本地工作区)

《软件测试》选题一。以通用的项目导入、静态分析、模型生成、工具执行、观察、再规划、失败审查与报告为核心；科学计算器是其中一个被测项目，而非内置测试用例目录。

## 快速运行

Python 3.10+（实验 Python 3.12.16 / Linux），JavaScript 适配器另需 Node.js 18+（实验 v24.24.0）。不需要 pip 或 npm 安装。Windows 双击 start.bat；macOS/Linux 运行 sh start.sh，或 python app.py。浏览器访问 http://127.0.0.1:8765/；Ctrl+C 退出。
- **会话工作台**：左侧新建/切换项目与普通对话，中央为对话和工具轨迹，顶部「文件」「报告」可按需打开右侧面板；API 配置统一收纳在左侧「使用与复现」下方的「设置」，输入框右侧切换模型。运行设置只在执行测试时出现。浏览器保留最多 16 条近期会话；新工作区的会话内容另落盘备查，不保存 API Key。
- 左侧「实验归档」加载真实在线 DeepSeek 实验。输入框可切换「对话 / 分析」「执行测试」「修改文件」和「询问报告」；后者为基于当前报告的数据检索/固定规则摘要，不调用大模型。在线任务把自然语言目标及有限历史上下文交给真实 Agent；回放重新执行冻结计划，变异与审查证据仍为历史归档。
- 可直接打开 `TestPilotAI_最终版_交互预览.html` 离线查看及询问归档实验；只有连接本地服务才能重新执行测试、静态扫描或在线生成。
- 科学计算器和独立 JS Inventory 为随附示例及实验归档。也可创建真实本地目录项目、导入 ZIP 或 public GitHub URL 和分支，或在普通对话中添加单个 .py / .js / .cjs / .mjs 文件。扫描不执行源码；选择焦点模块，输入目标，再在线测试。
- **模型与 API**：点击左侧底部「设置」，选择 DeepSeek、OpenAI 或自定义 OpenAI 兼容接口。内置服务商使用官方 Base URL；自定义填写基础地址，勿附 /models 或 /chat/completions。填入自己的 API Key，点击「获取模型列表」，从服务商实时返回的模型中选择（也可手动填写模型 ID）。点击「测试模型」验证一条小型 JSON 响应，可能产生少量费用，然后保存配置。发现模型不代表所有模型都支持 Chat Completions 与结构化 JSON；验证失败请切换文本模型或检查兼容接口设置。
- 回到输入框，在「实验回放 / 在线」任务设置中选在线运行、4–32 个用例预算与策略。在输入框右侧直接切换已配置的模型；本次选用的模型在确认弹窗中清晰展示；勾选可信代码执行、源码传输授权后运行。默认独立失败审查，此步骤也会消耗 API token。模型设置不改变冻结的实验归档。
- 查看项目清单、测试用例、断言结果、审查修复、变异见证、API token 与执行轨迹；可导出 CSV/JSON。
- 仅对可信代码运行，子进程并非安全沙箱。普通对话附件在会话目录内，项目对话附件在独立应用数据目录中；测试用临时快照；在线模式会发送必要源码/需求、测试结果到所选模型服务商。不要上传凭据或机密代码。
- **密钥安全**：全局模型配置仅保存提供商、Base URL、模型标识与 JSON 模式，不保存 Key。Key 在浏览器页的 JS 内存内供会话复用，通过本机 loopback 后端转发给所选服务商，不写文件、不保存到聊天记录、不传入测试子进程；刷新/关闭页面或点击「清除密钥」会清除本页引用（已发出的请求不受影响）。远程连接强制 HTTPS，HTTP 仅允许本机地址，阻止 HTTP 重定向以防密钥被转发。请在供应商控制台管理/撤销密钥；本项目不能代为吊销供应商凭证。不要在自然语言任务中输入密钥。
- 自定义接口要求 OpenAI 兼容的 GET /models 与 POST /chat/completions。没有 /models 可手动指定模型；不支持 response_format 的兼容服务可关闭强制 JSON，但模型仍必须输出符合测试 DSL 的 JSON 对象。暂不支持仅 Responses API 或 Anthropic Messages 等非兼容协议的模型。

## 两种工作区

| 模式 | 工作目录 | 使用流程 |
|---|---|---|
| 项目 | 你亲自选中的实际本机目录 | 「创建项目」→「本地文件夹」→ 选择或填写项目目录 → 文件树 → 加入上下文/设为测试焦点 |
| 对话 | `~/TestPilotAI/Chats/YYYY-MM-DD_HH-MM-SS_<id>/` | 「新建对话」→ 自动创建独立目录、按日期显示记录 → 点击加号或拖入文件 |

- 本地项目不需要 URL，不复制成只读连接；可以直接读取和经确认修改所选目录中的支持的文本文件。原生目录选择器通过本机 Tk 窗口弹出；若系统没有 Tk 或显示服务，请在弹窗中手动填写绝对目录路径。浏览器和服务端应运行在同一台电脑。GitHub 与 ZIP 仍保留为可选的导入来源。
- 两种模式共用对话/源码分析、测试、修改文件和报告问答。顶部文件树能展开目录、预览文本、加入上下文、设置测试焦点和手动编辑。默认排除隐藏项、敏感凭据、依赖目录及符号链接；可预览 UTF-8 文本/源码（每项最多 512 KB）。附件每个最多 10 MB、每次最多 12 个；支持的文本作为有界模型上下文，其他文件目前仅存储并传递名称/大小等信息，不进行图像或 PDF 内容识别。
- 模型对话、测试及修改提案需要配置有效模型、用户确认源码传输；可选定上下文文件，也会对工作目录进行有界扫描。修改提案先生成差异，只有点击「确认修改」后才写入实际工作目录。确认前检查文件哈希，避免覆盖外部改动；原文件备份于 `~/TestPilotAI/Backups/<workspace_id>/<proposal_id>/`。支持修改完整文本内容和在已有目录中创建支持的文本文件；不支持任意 shell、删除文件和无限制递归编辑。多文件写入逐文件原子替换，失败时保留备份但不保证跨文件事务回滚。
- 测试执行仍只支持 Python / JavaScript 适配器；运行当前源码快照，不默认修改工作目录。子进程不是系统沙箱，须确认代码可信。不把其他语言的静态分析宣称为已实现自动运行。
- 普通对话落盘 `.testpilot/session.json`，项目历史保存在 `~/TestPilotAI/history/<workspace_id>/session.json`。可用 `TESTPILOT_HOME` 指定应用数据根目录。历史写入是备查记录，当前会话列表由浏览器恢复。离线 HTML 只用于交互预览及历史实验展示，不能访问真实文件夹或请求在线模型。请启动完整本地服务。

## 命令行
```sh
python -m testpilot.cli --project examples/calculator-source --inspect
python -m testpilot.cli --project examples/calculator-source --trust --focus calculator.py --mode balanced --budget 24 --review --out run.json
python -m testpilot.cli --github https://github.com/owner/repo --branch main --inspect
python -m testpilot.cli --project examples/inventory-js --trust --budget 12 --review --out inventory-run.json
python verify.py
python verify_provider.py
python verify_workspace.py
# 通过隐藏输入配置 API，不在命令行参数里放密钥
python -m testpilot.cli --provider openai --list-models
python -m testpilot.cli --provider compatible --base-url http://127.0.0.1:11434/v1 --list-models
```
正式在线对照（额外消耗 API）：
```sh
python -m evaluation.experiment --archive /path/to/calculator-project.zip --out new-results
python -m testpilot.review --report new-results/experiment.json --out new-results/review.json
```
默认 `evaluation.posthoc` 读取已保存的 results 中原始对照和审查结果，并另存 posthoc.json。请备份原始报告，不要覆盖课程提交证据。verify.py 仅用原始记录回放，不产生模型费用。若要复现实验中的模型调用，同样模型可能生成不同的用例；要复现具体数据应回放已冻结计划。

## 架构
- testpilot/project.py：源文件过滤、路径安全检查、AST/JS 符号与依赖扫描、语言分类、焦点排名、上下文预算与常见密钥脱敏。Java/C++ 等可检测，不宣称自动执行。
- testpilot/acquire.py：public GitHub codeload ZIP 下载（已实际下载并扫描 markupsafe main，不执行）；不需要 GitHub 登录，私有仓库不支持。
- testpilot/llm.py：统一 Chat Completions 模型适配层，支持 DeepSeek、OpenAI 与兼容 Base URL，实时模型发现、JSON 连接测试、提供商参数差异、无重定向、密钥内存管理。保留 DeepSeek 类供原始对照脚本使用；响应记录仅 model/id/usage/finish_reason/seconds，生成阶段执行结构验证与有限重试。
- testpilot/schema.py：有限新建对象、公开函数/方法调用、属性设置、断言、异常判定 DSL 与去重；模型不输出可执行 Python/JS 或任意 shell；每个 case 有独立 Oracle 理由。
- testpilot/agent.py：任务+上下文→在线动态生成→验证→执行→观察→反馈再规划；同一工具执行器支持固定预算，模型错误最多三次生成尝试。Balanced 是提示约束（不是绝对硬配额），语义类别由模型给出。
- testpilot/worker.py / worker.mjs 和 runner.py：Python/Node.js 两个语言适配器；受控子进程、批次超时、白名单环境、断言状态。项目源码仍可执行任意恶意行为，必须信任。Python trace 行是实际命中数（包含导入，不是标准覆盖率百分比）；JS 无行跟踪。
- testpilot/review.py：独立模型审查候选反例，输出分类、原因、可选修复；重新执行修复用例。审查意见是建议，不是自动确诊。
- testpilot/workspace.py：实际目录注册、文件树/上下文/附件、会话归档、测试快照、修改提案差异、变更哈希校验、确认写入与备份。
- app.py / web/index.html：本地 UI、异步任务、轮询日志、导入和回放。离线 HTML 预览含真实数据，但不能重新运行；完整 UI 连接本地服务才执行。
- evaluation/：固定 EP/BVA 基线、变异定义、在线对照、事后替换复验。**只有 evaluator 知道变异列表；Agent 未接收变异结果。** 基线是针对附件的外部实验对照，不是通用 Agent 内置测试库。

## 实验事实（2026-12-17；v5.0 增强本地工作区与 UI，以下历史实验数据保持原样）
完成四组固定 24 用例；三组 Agent 初始 12 用例共享，One-shot 第二批在观察前生成，Adaptive/Balanced 观察后生成。先前一次运行因空 JSON 中止，未纳入本次结果；之后实现有限重试并保存检查点。已保存完成实验与 JS 共 10 次 API 请求（含重试），另审查 3 次，总记录 13 次、124291 prompt tokens、22799 completion tokens；先前中止调用不在此统计。在线模型 deepseek-flash。原版 PASS/FAIL/ERROR:
Baseline 24/0/0; One-shot 17/7/0; Adaptive 17/7/0; Balanced 15/9/0；相应 10 个非等价变异体 MS 为 80/70/80/80%。共享初始测试有 5 个括号生成错误。独立审查 13 个不重复失败序列，8 个修复实测全部 PASS。事后同预算替换后 One-shot/Adaptive/Balanced MS 为 80/80/90%，此为事后改进，不是预设对照。不同策略真实候选缺陷都是同一连续运算问题，预期 20、实际 54。B12 模型审查标记需求歧义，但人工审查进一步指出 Python type 断言使用了 JS 风格 number，实际 float，属构造问题和需求歧义；不计软件缺陷。
JS 12 个模型生成用例，10 PASS、2 FAIL；一个意向植入折扣阈值缺陷（100 应折扣 10，实际 0），一个生成动作把 class 当普通函数调用。添加 throws_new 通用操作后真实执行 RangeError 断言成功；冻结原版结果不改写。
复跑已验证固定用例结果、HTTP 接口、ZIP、信任保护、Node 构造异常以及实际 public GitHub 静态导入。v3.0 另在 Chromium 实际浏览器验证：离线归档、用例筛选（9 项 FAIL）、审查/变异/项目/轨迹侧栏、会话问答持久化（刷新后恢复）、新会话/设置，以及本地 HTTP 真正回放科学计算器四组用例并查看证据（24 项选中策略）；检查了 1440×900 桌面与 390×844 移动布局。未为 UI 重构发起新的 DeepSeek 付费请求。

### v4.0 新增验证（独立于学术实验结果）
- `python verify_provider.py` 启动本机 mock API 和实际 Agent 服务，验证模型发现、选择、JSON 检查、4 项真实 Python 用例执行、服务商请求参数差异、Key 不进入报告，以及 URL/重定向保护。mock 返回固定测试夹具，不是新 LLM 实验数据。
- Chromium 在 1440×900 和 390×844 验证新版布局、报告筛选、历史刷新恢复、唯一任务设置入口、模型选择和配置弹窗。通过本机模拟服务获取两个模型，选定 fixture-large 后运行 4 个真实 Python 测试用例，并检查刷新后密钥字段为空、模型配置保留。没有调用真实新模型 API；实网兼容性需用户持有效 Key 验证。
- 协议依据：[DeepSeek 模型列表](https://api-docs.deepseek.com/zh-cn/api/list-models/)、[DeepSeek Chat Completions](https://api-docs.deepseek.com/zh-cn/api/create-chat-completion/)、[OpenAI 模型列表](https://developers.openai.com/api/reference/resources/models/methods/list)、[OpenAI Chat Completions](https://developers.openai.com/api/reference/cli/resources/chat/subresources/completions/methods/create)。

### v5.0 新增验证（独立于学术实验结果）
- `python verify_workspace.py` 用本机模拟模型服务验证真实项目文件树、读取与上下文、附件隔离、4 项实际 Python 测试执行、模型文件修改提案、差异确认、真实写入及备份、路径越界/符号链接/改动冲突防护、普通对话目录及会话记录、新文件创建。不是新的真实 LLM 实验。
- Chromium 实际浏览器验证了离线报告、模型配置与输入框换模、真实目录文件树、拖拽附件、4 项真实测试、差异确认后实际写入、普通对话附件及目录、刷新后密钥不进入浏览器存储。桌面 1440×900 与移动 390×844 布局已检查。
- 原有科学计算器/JS 实验归档保持不变。本版不使用之前的真实 API Key，也没有再次发起付费模型调用。本地原生文件夹选择窗口需在有桌面环境的机器上验证；绝对路径选择方式已实测。

### v5.1 最终版界面验证
- 「设置」与「使用与复现」统一为同级导航行，图标同宽同高；桌面与移动端通过实际浏览器坐标校验，附件按钮与 SVG 图标中心偏差为 0 px。
- Chromium 回归验证模型配置与切换、测试报告、本地目录文件树及源码预览、拖拽附件、4 项实际 Python 测试、确认后写回文件及普通对话目录。模型调用为本机模拟服务，不新增真实付费实验。

### 对照课程评分要求
| 课程要求 | 对应实现与可查文件 |
|---|---|
| Agent 闭环 | project.py / agent.py / schema.py / runner.py；任务与源码上下文、生成、执行、观察、再规划、预算终止；web 会话显示执行记录 |
| 基线与受控对照 | evaluation/experiment.py；固定 EP/BVA 基线、三种 Agent 策略、每组24项、共享初始计划；results/experiment.json、cases.csv |
| 有效性验证 | evaluation/mutations.py、results/mutants.csv；10 个非等价变异体，独立杀死判据 |
| 失败分析与改进 | testpilot/review.py、results/review.json、posthoc.json；独立审查 13 条，8 条修复重跑通过；事后同预算复验 |
| 复现与成果展示 | start.bat / start.sh、离线预览、verify.py、verify_provider.py、verify_workspace.py、报告导出 |

上述实验均保存原版资料，未以模拟连接测试替换真实 DeepSeek 实验。

## 提交
课程附件的源码摘录原样保留用于课程。公开仓库之前请确认原始代码有授权；可以仅上传 Agent 本体、评估脚本/结果和自主合成 JS demo，另由老师放置附件。不要公开任何 Key。当前无法连接你的 GitHub 账号，需自行创建 public repo、粘贴真实链接到论文第4节，填封面信息后重新导出 PDF。论文正文不超过10页，参考文献可点击。 
