---
name: gemini-command-zcode
description: 封装派发任务给 zcode 执行的标准调用方式（在 Orca 可见终端里拉起交互式 zcode tui、指定 GLM-5.3-Flash 与 max 推理档、观测验收与中断恢复）。当用户要求"让 zcode 执行任务 / 交给 zcode 做 / 用 zcode 跑一下 / 恢复 zcode 会话"或需要当前 Agent 派发任务给 zcode 并在完成后评审时使用。
user-invocable: true
whenToUse: 当用户要求由 zcode 执行开发或修改任务、拉起或恢复 zcode 会话，或采用「当前 Agent 派发 + zcode 执行 + 当前 Agent 评审」协作模式时使用。
---

# 调用 zcode 标准规范

本 skill 封装在任意 Agent 环境中启动、驱动、观测与恢复 `zcode` 执行任务的统一方式。

核心原则：
- **在 Orca 可见终端里拉起交互式 zcode tui**，让用户能实时看到执行过程，不默认使用 `-p` 无头模式。
- **固定指定模型为 `bigmodel-api/GLM-5.3-Flash`，推理档位 `--effort max`**（不修改用户保存的默认配置；若用户另有指定模型或 provider，按实际 `<provider>/<model>` 替换）。
- `zcode` 执行期间，调用方**不并发修改同一工作区**。
- 默认要求 `zcode` **不执行 `git commit`**，改动留在工作区供评审或用户确认。

---

## 1. 标准启动命令与参数

```bash
zcode --cwd "<项目根目录>" --model bigmodel-api/GLM-5.3-Flash --effort max --agent-always-background off --mode yolo
```

各参数说明：

- `--cwd "<项目根目录>"`：显式指定目标仓库或工作区目录。
- `--model bigmodel-api/GLM-5.3-Flash`：仅对本次会话指定 `GLM-5.3-Flash`（依赖 `zcode-app-cli`，不会改写全局默认配置）。
- `--effort max`：本次会话推理档位设为最高 `max`（`GLM-5.3-Flash` 支持 `low` / `high` / `max`）。
- `--agent-always-background off`：关闭 subagent 默认后台模式，防止多个写入型 subagent 并发写同一工作区或主流程提前退出。
- `--mode yolo`：默认放行文件写入、命令执行与 MCP 调用，避免执行中反复卡在权限确认。

> 前置依赖：需安装 `zcode-app-cli`（`npm install -g zcode-app-cli@latest`），且其 `zcode` 在 `$PATH` 中优先于桌面版包装脚本。若运行报错 `Cannot find package '@zcode/tui'` 或 `Unknown option '--model'`，说明命中了不带 TUI 的旧包装脚本，请先检查 `which -a zcode` 或重装 `zcode-app-cli`。

---

## 2. 标准使用流程

### 第 1 步：开工快检

1. 确认 `<项目根目录>` 正确。
2. 确认当前没有其他写入型 Agent 正在操作同一工作区。
3. 运行 `git status --short` 记录工作区基线；若已有用户未提交改动，在发给 `zcode` 的指令中明确列出这些文件，要求不得触碰或回退。

### 第 2 步：在 Orca 可见终端里拉起交互式 zcode tui

使用当前宿主环境提供的可见交互式终端能力（在 Orca 中即新开可见终端）运行第 1 节的标准启动命令。

- 如果当前环境无法自动打开或驱动可见交互式终端，**先停下来告知用户**（可将启动命令与任务指令提供给用户手动执行），不要私自降级为 `-p` 无头模式，也不要擅自代写业务代码。

### 第 3 步：等待 TUI 就绪并发送任务指令

等待 `zcode` TUI 初始化完成，确认底栏已显示预期模型与模式（如 `bigmodel-api/GLM-5.3-Flash ─ ◉ yolo ─ ⚡ max`）且未卡在登录、信任提示或报错界面，再发送任务指令并回车。

指令组织要求：
- **简短清晰**：不要把几千字直接塞进命令行或单次长粘贴。复杂任务先落成文档（或直接引用已有任务文档路径），在指令中让 `zcode` 读取该文件。
- **写明关键约束**：
  - 真源位置（设计稿链接/节点、需求文档、目标文件路径），要求现场读取；
  - 允许修改的范围与禁止触碰的基线文件；
  - 明确**不要执行 `git commit`**；
  - 明确完成前必须运行的校验命令（如静态分析、单元测试等）及期望汇报内容。
- **避免重复发送**：发出指令后先观察终端屏幕是否已开始执行，不要在无回显时盲目重发。

### 第 4 步：观测、等待与收口

按用户意图选择对应收口方式：

1. **派发后由当前 Agent 评审（如“让 zcode 执行，执行完你负责评审”）**：
   - 执行期间绝不与 `zcode` 并发修改工作区。
   - 等待 `zcode` 完成当前轮次，并通过终端当前画面确认其真实状态：
     - 仍在执行：继续等待；
     - 遇到需要用户确认的业务阻塞、登录或权限问题：立即向用户汇报终端位置与阻塞点；
     - 已完成：切回本地做独立评审——检查 `git status --short` 和 `git diff`、对照需求或设计稿逐项核对、实跑分析与测试命令，再向用户汇报评审结论；如需返修，直接在同一 `zcode` 终端会话中继续发送返修清单。
2. **仅拉起并移交**：
   - 确认 `zcode` 已开始读取真源并推进任务后，向用户汇报终端标识和当前状态即可。

---

## 3. 中断与恢复（续跑）

- **同会话续跑（优先）**：续跑当前目录最近一次会话使用 `-c`，已知具体 `sessionId` 时使用 `--resume <sessionId>`：
  ```bash
  zcode --cwd "<项目根目录>" --model bigmodel-api/GLM-5.3-Flash --effort max --agent-always-background off --mode yolo -c
  ```
- **新会话续跑**：若原会话不可恢复，去掉 `-c` 重新在可见终端打开 `zcode` TUI，发送恢复指令时要求 `zcode` 先查看 `git status --short` / `git diff`，已完成的部分不重复执行。

---

## 4. 无头模式（`-p`）的限制与兜底

**默认禁止使用 `-p` / `--prompt` 无头模式**：
- 执行过程中不展示实时步骤和 subagent 进度，终端只会刷出 `ZCode Built-in skipped (not-due)` 等后台日志，直到全部结束才一次性输出；
- 遇到权限确认、MCP 异常或业务阻塞时无法现场交互回复。

仅当用户明确要求非交互脚本化执行，或明确同意降级时才允许使用，且必须带完整参数与 `--verbose`：

```bash
zcode --cwd "<项目根目录>" --model bigmodel-api/GLM-5.3-Flash --effort max --agent-always-background off --mode yolo --verbose -p "<简短指令>"
```

---

## 5. TUI 常用操作与排障

- `/mode yolo`：会话内卡在权限确认时切换为自动放行模式。
- `/model`：核对或切换当前会话使用的模型。
- `/mcp status`：检查所需 MCP 是否已连接；若真源依赖的 MCP 不可用，应停止执行并告知用户，禁止靠猜测继续。
- `/status`、`/quota`：查看当前会话状态与额度。
- `Ctrl + O`：在 TUI 中展开或折叠工具调用详情。
