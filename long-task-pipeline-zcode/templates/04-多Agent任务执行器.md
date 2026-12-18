# 模板：04-多Agent任务执行器.md（Orca + zcode 适配版）

> 用法：这是交给 **zcode 父 Agent** 的操作手册，要求可复制即用。
> 由 Antigravity 在 P6 阶段生成，不硬编码特定平台伪代码，直接约束 zcode 使用其内置 subagent 能力串行执行。
> 完成标准：zcode 只看这一份文档就能从 T01 跑到收口，不自己写业务代码、不中途失忆、不双写、不越权。

---

# <主题> 多 Agent 任务执行器（zcode 版）

关联：[开发计划](01-开发计划.md) · [任务编排器](02-任务编排器.md) · [执行恢复检查点](05-执行恢复检查点.md)

## 1. 启动方式（Orca + zcode）

### A. 一键交接 Prompt（推荐：直接复制这一整段到另一个 AI Agent 会话）

把下面**一整段**复制到 Orca 里新开的另一个 AI Agent 会话（Antigravity / Claude / Codex），它会一步完成「拉起 `zcode` TUI + 自动喂入父 Agent 指令」，无需你手动分两步操作：

```text
请作为本次长任务的启动与监工 Agent，帮我自动拉起 zcode 并开始执行 <主题> T01–T0N（你不要自己写业务代码）。

执行步骤：
1. 开工快检：确认工作目录 <项目根目录> 正确、当前无其他写入型 Agent 在运行，并查看一次 `git status --short` 记录基线。
2. 用 `orca-cli` 在 <项目根目录> 对应的 worktree 新开一个终端，启动 zcode 全屏 TUI（不要用 `-p` 无头模式）：
   zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo
   （若当前环境没有 `orca` CLI 无法自动驱动 TUI，先停下来告诉我，不要擅自改写业务代码。）
3. 等待 zcode TUI 初始化就绪后，向该终端发送下方「父 Agent 启动指令」并回车。
4. 确认 zcode 已开始读取执行器文档并推进第一个任务后，向我汇报终端标识和当前状态即可；不要与 zcode 并发修改工作区。

--- 需发送到 zcode 的父 Agent 启动指令 ---
按照 <路径>/04-多Agent任务执行器.md 执行 <主题> T01–T0N。

你是父 Agent，只负责任务编排、状态管理、验收和阻塞处理，不要自己直接写业务代码。
每个开发任务必须调用你内置的 subagent 工具交给独立子代理完成，且不携带父会话无关历史。
严格串行：一次只运行一个会修改工作区的开发 subagent，等它完成并验收通过后再派下一个。
从 02-任务编排器.md 中第一个依赖已满足的"待执行"任务开始，持续执行到所有任务完成或出现必须由用户确认的业务阻塞。不要在完成单个任务后结束整个会话。
```

### B. 手动分步启动（备用：自己在 Orca 终端拉起 zcode 再贴指令）

如果不想通过另一个 AI Agent 会话拉起，也可以手动在终端启动全屏 TUI（默认指定 `GLM-5.3-Flash`、开启 `--mode yolo`、关闭 subagent 默认后台模式；TUI 中可按 `Ctrl + O` 展开/折叠工具调用详情）：

```bash
zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo
```

进入 TUI 后，粘贴下方父 Agent 启动指令：

```text
按照 <路径>/04-多Agent任务执行器.md 执行 <主题> T01–T0N。

你是父 Agent，只负责任务编排、状态管理、验收和阻塞处理，不要自己直接写业务代码。
每个开发任务必须调用你内置的 subagent 工具交给独立子代理完成，且不携带父会话无关历史。
严格串行：一次只运行一个会修改工作区的开发 subagent，等它完成并验收通过后再派下一个。
从 02-任务编排器.md 中第一个依赖已满足的"待执行"任务开始，持续执行到所有任务完成或出现必须由用户确认的业务阻塞。不要在完成单个任务后结束整个会话。
```

> - **模型约定**：默认使用 `GLM-5.3-Flash`（`--model` 仅作用于本次会话，不修改全局默认配置；若用户指定其他模型或账号 provider 不同，按实际 `<provider>/<model>` 替换；会话内可用 `/model` 核对或切换）。
> - **长任务不要用 `-p` / `--prompt` 无头模式**：`-p` 执行过程中不展示实时进度，终端只会刷出 `ZCode Built-in skipped (not-due)` 等后台日志，难以观测状态，也无法现场回复业务阻塞。若仅作脚本化短演练必须用 `-p`，请务必加上 `--verbose`：
>   `zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo --verbose -p "按照 <路径>/04-多Agent任务执行器.md 执行 <主题> T01–T0N。"`
> - 在 Orca 中建议将 **Settings → Agents → Agent Permissions** 设为 **Yolo**（若单独自定义过 ZCode 参数，确保包含 `--mode yolo`）。
> - 若已在会话内遇到权限阻塞，直接输入 `/mode yolo` 切换（并可用 `/mcp status` 确认所需 MCP 已连接）。

启动前确认：

- [ ] 工作目录是项目根目录（`--cwd` 指向正确目录/worktree）
- [ ] 已以 `--model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo` 启动（或在会话内通过 `/model` 与 `/mode yolo` 确认），确保默认使用 `GLM-5.3-Flash` 且文件写入、Bash 与 MCP 调用默认放行
- [ ] 真源在 **zcode 侧** 已确认可访问（本地文件可读 / 所需 MCP 已在 zcode 中连接，可用 `/mcp status` 核对）
- [ ] 没有其他 Agent（含 Antigravity）正在同时修改这个工作区
- [ ] 已记录工作区基线：`git status --short`（建议开工前先 `git commit` 留还原点；基线内的用户改动全程保护，不得回退或覆盖）

## 2. 角色与边界

| 角色 | 担任者 | 做 | 不做 |
| --- | --- | --- | --- |
| 父 Agent | zcode 主会话 | 维护任务表与检查点、下发任务单、逐条验收、派发返修、升级阻塞、派发集成验收、最终收口 | **不自己写业务代码** |
| 开发 subagent | zcode 子代理 | 按任务单实现、自检、按格式回报 | 不越界改文件、不扩范围、不依赖父会话历史 |
| 集成验收 subagent | zcode 只读子代理 | 全部完成后只读复核跨任务一致性与关键路径 | 不修代码 |

## 3. subagent 派发规则（zcode 适配）

- **必须调用内置 subagent 工具**：每个开发任务和集成验收任务都必须通过 zcode 内置的 subagent 能力派发，父 Agent 严禁跳过子代理直接编写业务代码。
- **独立上下文**：创建子代理时不要依赖父会话聊天历史，所有必要上下文均通过下方“任务单”显式传入。
- **单写入队列（严格串行）**：同一时间只允许运行一个会修改工作区的开发 subagent；必须等当前 subagent 返回且完成验收/返修后，才能派发下一个写入任务。只读 subagent（检索、复核）可并行。
- **子代理自主读仓库**：开发 subagent 启动后自行读取本任务卡、开发计划、流程与状态路由（如有）、`AGENTS.md`、项目开发规范及真源。

## 4. 任务单模板（父 Agent 每次下发）

```text
你是 <任务> 的开发 subagent。不要依赖父会话历史，以下信息与所引用文档即全部上下文。

任务：<T0N 名称>
任务卡：<路径>（先完整读它）
真源：<文件路径#章节 或 节点标识>（必须现场读取，禁止使用历史输出或本地转录）
依赖：<T0X 已完成 / 无>
允许修改的文件：<列表>
工作区基线：会话开始前已有未提交改动 <列表/无>，不要碰它们。
非目标：<…>

完成后按任务卡 §7 的回报格式回复。
```

## 5. 回报与验收

- 回报必须结构化（状态 / 改动文件 / 真源读取记录 / 自检命令与结果 / 验收项 / 遗留问题）。
- 父 Agent 验收顺序：
  1. 检查回报完整性；
  2. 与任务卡验收项逐条对齐；
  3. 确认自检命令实际通过（必要时由父 Agent 复跑）；
  4. 用 `git status --short` / `git diff` 确认改动范围未越界、未碰基线文件；
  5. 更新 `02-任务编排器.md` 状态与 `05-执行恢复检查点.md`。
- **验收失败 → 返修规则（双模式兜底）**：
  - **优先模式（续聊原 subagent）**：如果当前 zcode 运行时支持向原 subagent 继续发送消息，直接发回原 subagent 修复（保留上下文）。
  - **兜底模式（新开返修 subagent）**：如果原 subagent 不可续聊，则新开一个返修 subagent，在任务单中必须附带：**原任务卡路径 + 当前 `git diff` 摘要/文件列表 + 下列验收失败项清单**。

返修消息模板：

```text
T0N 验收未通过，问题如下：
1. <问题 + 期望>
2. <…>
（若为新开返修 subagent，请先完整阅读任务卡 <路径> 并查看当前工作区 git diff）
请仅修复以上问题，不要改动其他文件，也不要扩范围。修复后按原格式回报。
```

## 6. 集成验收

全部任务完成后，派发一次独立只读 subagent 复核：

```text
你是集成验收 subagent，只读，不修改任何文件。
范围：<主题> T01–T0N 的全部产出。
检查：① 主链路端到端可走通；② 跨任务命名/路由/状态一致；③ 无残留旧命名与占位实现；
④ 与真源现场比对关键实现；⑤ 关键路径可构建/测试通过。
输出：通过项、未通过项（附文件与依据）、建议返修任务。
```

## 7. 中断恢复

父 Agent 在每个任务开始前、结束后各更新一次 [执行恢复检查点](05-执行恢复检查点.md)（当前任务、运行编号、`zcode sessionId`、所有权令牌、租约截止时间、进度、工作区指纹）。

- 短暂连接失败 / 503 / 超时：**不标记任务为阻塞**，按检查点续跑。
- 租约有效期内不启动新的写入者。
- 恢复时优先在 Orca 终端用 `zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo -c` 或 `--resume <sessionId>` 续跑；不可续跑时再新开会话并读取检查点。

## 8. 最终收口

- [ ] 全部任务为终态（已完成 / 已阻塞并说明）
- [ ] 集成验收通过
- [ ] 任务表、任务卡、路由文档、检查点相互一致
- [ ] 写变更日志
- [ ] 输出交付说明：已完成 / 未完成（含原因）/ 下一步
- [ ] （可选）交回 Antigravity 做最终 `git diff` 与门禁复核
