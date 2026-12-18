---
name: long-task-pipeline-zcode
description: 适用于「Orca + Antigravity 拆解方案 + zcode 多 Agent 执行」的长任务流水线：Antigravity 产出开发计划、任务卡、编排器、状态路由、zcode 适配版多 Agent 执行器与恢复检查点；交由 zcode 作为父 Agent 串行派发 subagent 连续执行、验收与恢复。
user-invocable: true
whenToUse: 用户希望在 Orca 中用 Antigravity 写方案和拆任务、再交给 zcode 用 subagent 连续执行复杂长任务，或明确调用 /long-task-pipeline-zcode 时。
---

# 长任务流水线（Antigravity 规划 + zcode 执行版）

本 skill 基于 `long-task-pipeline` 专为 **Orca + Antigravity（规划/拆解/终审）+ zcode（父 Agent 编排 + subagent 执行）** 跨 Agent 协作工作流定制。

核心目标：**Antigravity 把复杂目标拆成自包含、可恢复的文档体系；zcode 接棒后作为父 Agent，通过内置 subagent 串行执行、逐项验收、断线可续跑，不再依赖聊天上下文传话。**

---

## 0. 先判断：这个任务能不能交给 zcode 持续执行

必须同时满足 6 个条件（比单 Agent 版多 1 条“执行侧真源可达”）：

| 条件 | 含义 | 不满足的后果 |
| --- | --- | --- |
| 真源唯一 | 设计/需求有唯一入口（节点 ID、文件路径、接口文档），**执行时现场读取** | 执行者凭历史记忆和转录文本开工，越做越偏 |
| **zcode 侧真源可达** | 任务卡引用的文件或 MCP 在 **zcode 运行环境** 中同样可读 | Antigravity 能读但 zcode 读不到，一开工全部阻塞 |
| 粒度可交付 | 每个任务产出可独立验收的单元（一个页面 / 一个模块 / 一个接口） | 任务太大无法验收，太小管理成本爆炸 |
| 依赖显式 | 顺序和前置条件写在编排器里 | 执行者靠猜，乱序改文件 |
| 验收可判定 | 每个任务有通过门槛、可执行自检命令和失败留页规则 | "做完了"无法判断，返修无边界 |
| 状态可恢复 | 任务状态与运行状态（含 zcode session）落盘 | 一次断线/换会话就得从头来 |

---

## 1. 跨 Agent 分工与流水线总览

| 阶段 | 负责 Agent | 产出 | 门禁（不过不许进下一阶段） |
| --- | --- | --- | --- |
| P0 侦察 | Antigravity | 无（内部） | 读过项目规范、目录结构、既有文档格式、相关模块现状、记录 git 基线 |
| P1 定范围与真源 | Antigravity | 边界声明 + 真源清单 | 每个真源有稳定标识；**已核对 zcode 侧可达性**；范围外项已单列；缺口已标记 |
| P2 开发计划 | Antigravity | `01-开发计划.md` | 范围、边界、真源（含可达性）、缺口、依赖、验收口径齐全 |
| P3 任务拆分 | Antigravity | `tasks/T01-*.md` … | 一个界面/模块一个任务；卡片完全自包含 |
| P4 任务编排器 | Antigravity | `02-任务编排器.md` | 每个任务有依赖、状态、通过门槛、阻塞条件 |
| P5 状态路由 | Antigravity | `03-流程与状态路由.md` | 每个按钮有去向，每个状态有唯一落点（非 UI 任务可裁剪） |
| P6 zcode 执行器 | Antigravity | `04-多Agent任务执行器.md` | 一键交接 Prompt（合并拉起 zcode 与喂入指令）、zcode 启动参数、串行 subagent 规则、返修兜底、验收流程齐全 |
| P7 恢复检查点 | Antigravity | `05-执行恢复检查点.md` | 检查点字段（含 `zcode sessionId`）、租约规则、恢复步骤、幂等规则齐全 |
| P8 执行与验收 | **zcode（父 + subagent）** | 代码 + 自检 + 状态更新 | zcode 串行派发 subagent 完成全部任务并完成集成验收 |
| P9 终审收口（可选） | Antigravity | diff 复核 + 最终交付说明 | Antigravity 检查 git diff 与门禁，确认全部任务终态 |

> 小任务可裁剪：只用 P2 + P3 + P4 + P6；预计跨会话或有多个依赖任务时，不要裁 P7。

**每进入一个阶段，先声明“完成标准”再动手。**

---

## 2. 铁律

1. **先侦察，再动笔。** 读项目目录结构、开发规范、既有同类文档格式、目标模块现状。
2. **一个界面 / 一个模块 = 一个任务。** 弹窗、抽屉等独立浮层单独拆卡，不塞进宿主页面任务。
3. **同一界面的不同状态不是不同页面。** 空态/完成态、成功态/失败态共用同一个 Page/路由/状态管理器。
4. **不落盘设计转录，临时资源不进文档。** 只保留真源标识并要求现场读取；临时下载链接绝不写进文档。
5. **真源必须在 zcode 侧可达。** 若某真源依赖 Antigravity 独有 MCP（zcode 未配置），必须在 P1 阶段向用户指出：要么先在 zcode 配置该 MCP，要么约定由 Antigravity 先导出受控的规范文件作为真源，绝不在任务卡里留下 zcode 读不到的黑洞。
6. **缺口不编造。** 缺失的设计/需求写成“实现阻塞项”，不自行发明。
7. **范围边界先声明。** 写死本次做与不做，防止 zcode 顺手扩范围。
8. **只写文档就只写文档。** Antigravity 在 P0–P7 规划阶段不改业务代码。
9. **命名/编号变更要全局清理。** 合并或改名后用 `rg` 反查旧词清零。
10. **改完必自检。** 交棒给 zcode 前必须跑门禁（见 `references/门禁与检查命令.md`）。

---

## 3. 各阶段怎么做

### P0 侦察（Antigravity）
- 目录结构、开发规范、领域术语表、既有同类文档。
- 目标模块现状：已有页面/模块、路由/入口、可复用组件、测试命令。
- 工作区状态：`git status --short`，记录基线（会前未提交改动全程保护）。

### P1 定范围与真源（Antigravity）
- 为每个真源绑定稳定标识（文件路径+章节、或设计稿 `fileKey + nodeId`）。
- **额外核对**：标注每个真源在 `zcode` 侧是否可直接读取（本地文件 / 已配置 MCP / 需先配置）。
- 明确本次“做 / 不做”清单与缺口清单。

### P2–P7 文档产出（Antigravity）
按需加载 `templates/` 下对应模板：
- P2 → `templates/01-开发计划.md`
- P3 → `templates/06-任务卡.md`（产出到 `tasks/T0N-*.md`）
- P4 → `templates/02-任务编排器.md`
- P5 → `templates/03-流程与状态路由.md`（非 UI/路由类任务可裁剪或改为状态流转说明）
- P6 → `templates/04-多Agent任务执行器.md`（zcode 适配版）
- P7 → `templates/05-执行恢复检查点.md`（含 zcode 会话恢复）

---

## 4. 文档体系与命名

目录：`CHANGELOGS/<YYYYMM>/<主题>/`

```text
CHANGELOGS/202612/<主题>/
├── 01-开发计划.md
├── 02-任务编排器.md
├── 03-流程与状态路由.md          # 非 UI 流程可裁剪；若已有项目流程图直接引用
├── 04-多Agent任务执行器.md
├── 05-执行恢复检查点.md
└── tasks/
    ├── T01-<名称>.md
    └── …
```

规则：文档一律编号 + 稳定文件名，跨文档使用相对链接互相引用。

---

## 5. 执行协议（Orca + zcode 父 Agent + subagent）

### 5.1 一键交接 Prompt（默认首选，复制到另一个 AI Agent 会话即可）

Antigravity 完成 P0–P7 规划并跑完门禁后，**必须直接输出下面这一整段「一键交接 Prompt」**（已把“拉起 zcode”与“喂入父 Agent 指令”合并为一步）。用户只需复制这一段粘贴到另一个 AI Agent 会话（如 Orca 中新开的 Antigravity / Claude / Codex），由该会话自动通过 `orca-cli` 拉起 `zcode` TUI 并发送执行指令，无需手动分两步操作：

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

### 5.2 启动 zcode 的核心参数与手动备用方式（避免踩坑）

- **强推荐参数 1：`--agent-always-background off`**
  `zcode` 默认将 subagent 放在后台运行（`--agent-always-background on`），容易破坏“单写入队列”或导致非交互模式提前退出。跑本流水线时显式关闭后台模式，确保父 Agent 同步等待每个 subagent 完成并验收。
- **强推荐参数 2：`--mode yolo`（默认给最大权限）**
  长任务流水线需要连续执行工作区文件写入（Write / Edit / Bash）以及 MCP 工具读取（如 Figma MCP），默认权限会在每个任务卡授权。启动时**必须默认给最大权限**：
  - CLI 启动显式加 `--mode yolo`；
  - 在 Orca 中将 **Settings → Agents → Agent Permissions** 设为 **Yolo**（若单独改过 ZCode 参数，确保包含 `--mode yolo`）；
  - 若已在交互会话中遇到权限阻塞，直接输入 `/mode yolo` 切换（并可用 `/mcp status` 确认所需 MCP 已连接）。
  - *(注：开启 `yolo` 后修改与命令会自动执行，开工前务必先保证 `git status` 基线清晰或先 `git commit` 留还原点。)*
- **强推荐参数 3：`--model account:bigmodel-individual-coding-plan/GLM-5.3-Flash`（默认指定 GLM 5.3 Flash）**
  默认显式指定 **GLM-5.3-Flash** 执行长任务流水线（`--model` 仅作用于当前会话，不改全局默认配置；若用户另有指定模型则按用户要求替换，若账号 provider 不同则替换为对应 `<provider>/GLM-5.3-Flash`）。进入 TUI 后也可用 `/model` 核对或切换为 `GLM-5.3-Flash`。
- **默认且首选：TUI 交互模式（长任务禁止优先用 `-p`）**
  - **为什么不用 `-p` / `--prompt`**：`-p` 无头模式在执行期间不会展示实时步骤和 subagent 进度，终端只会刷出 `ZCode Built-in skipped (not-due)` 之类后台日志，直到全部任务结束才一次性输出结果，既看不清进度也无法在遇到业务阻塞时现场回复。
  - **手动分步启动命令（备用，不想用 §5.1 一键交接时）**：在 Orca 终端中启动全屏 TUI，进入后再粘贴 `§5.1` 中的父 Agent 启动指令（TUI 中可按 `Ctrl + O` 展开/折叠工具调用详情）：
    ```bash
    zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo
    ```
  - **仅限脚本/短演练的兜底（无头模式）**：仅在明确需要非交互脚本调用时使用 `-p`，且必须加 `--verbose` 才能看到过程日志：
    ```bash
    zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo --verbose -p "请阅读 <路径>/04-多Agent任务执行器.md 并按其中 §1 的启动指令执行 T01–T0N。"
    ```
- **不要把几千字任务塞进命令行参数**：所有指令与上下文都在 `04-多Agent任务执行器.md` 与 `tasks/T0N-*.md` 中，喂给 zcode 的启动指令保持简短。

### 5.3 职责划分

| 角色 | 谁来担任 | 做 | 不做 |
| --- | --- | --- | --- |
| 规划与终审 Agent | Antigravity | P0–P7 拆解文档、跑文档门禁；P9 可选做最终 diff 复核 | 规划阶段不写业务代码 |
| 父 Agent | zcode 主会话 | 维护任务表与检查点、下发任务单、逐条验收、派发返修、升级业务阻塞、派发集成验收 | 不自己写业务代码 |
| 开发 subagent | zcode 子代理 | 按任务单与任务卡实现、跑自检、按格式回报 | 不越界改文件、不扩范围、不依赖父会话历史 |
| 集成验收 subagent | zcode 只读子代理 | 全部任务完成后只读复核跨任务一致性与关键路径 | 不修代码 |

### 5.4 针对 zcode 的关键适配规则

1. **工具名不硬编码**：执行器文档使用行为约束（“调用当前环境内置的 subagent 工具创建独立子代理，不继承父会话历史”），不写死其他平台的伪代码签名（如 `fork_turns`）。
2. **单写入队列 + 同步等待**：同一时间只运行一个写入型 subagent；启动 zcode 时使用 `--agent-always-background off`，防止后台并发双写。
3. **返修双模式兜底**：验收失败时，**优先**将不合格项发回原 subagent 修复；若当前 zcode 运行时不支持对已完成 subagent 续聊，则新开返修 subagent，并在任务单中附带：**原任务卡路径 + 当前 `git diff` + 验收失败项清单**。
4. **回报结构化 + 实跑验收**：父 Agent 验收不能只看 subagent 自述，必须核对 `git status --short` / `git diff` 并确认自检命令实际通过。
5. **不可用即阻塞**：真源读不到、信息不足、依赖缺失 → 标记业务阻塞并说明原因，禁止猜测。

---

## 6. 中断与恢复协议

**把“任务状态”和“运行状态”分开持久化**：任务状态在 `02-任务编排器.md`；运行状态（含 `zcode sessionId`）在 `05-执行恢复检查点.md`。

恢复时推荐直接复制「一键恢复交接 Prompt」到另一个 AI Agent 会话（由其用 `orca-cli` 自动恢复 zcode 会话并发送恢复指令）：

```text
请帮我恢复中断的 zcode 长任务（<主题>），你不要自己写业务代码：
1. 先检查 <路径>/05-执行恢复检查点.md 的租约与运行状态，确认当前没有仍在运行的写入型 zcode/subagent。
2. 用 `orca-cli` 在 <项目根目录> 新开终端，优先执行同会话续跑命令：
   zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo -c
   （如已知具体 sessionId 则改用 `--resume <sessionId>`；若原会话不可恢复则去掉 `-c` 新开会话）。
3. 等待 zcode TUI 就绪后，发送以下恢复指令并回车：
   读取 <路径>/05-执行恢复检查点.md 与 02-任务编排器.md，检查上一次执行是否完成。先确认没有仍在运行的写入型 subagent，再根据检查点、任务状态和工作区实际 diff 决定续跑或返工。
```

手动恢复也有两条路径：
1. **同会话续跑（优先）**：若只是中断了当前终端，先用 `zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo -c`（续跑当前目录最近会话）或 `--resume <sessionId>` 恢复原 zcode 会话，再发送恢复指令。
2. **新会话续跑**：若原会话不可恢复，新开 `zcode --cwd "<项目根目录>" --model account:bigmodel-individual-coding-plan/GLM-5.3-Flash --agent-always-background off --mode yolo`，发送恢复启动指令：
   ```text
   读取 <路径>/05-执行恢复检查点.md 与 02-任务编排器.md，检查上一次执行是否完成。
   先确认没有仍在运行的写入型 subagent，再根据检查点、任务状态和工作区实际 diff 决定续跑或返工。
   ```

租约与幂等规则与原版保持一致：租约有效期内（15 分钟）不启动新写入者；重做前先看工作区实际 diff，已完成步骤不重复执行。

---

## 7. 门禁检查（交棒前必跑）

见 `references/门禁与检查命令.md`。Antigravity 在把文档交给 zcode 之前必须全量通过：
- 文档齐备、任务数一致、编号连续无空号、内部链接可达；
- 旧命名残留为零；
- 每个真源被任务覆盖，且已标注 zcode 侧可达性；
- 无临时资源 URL；
- 执行器包含 zcode 适配要素（独立上下文约束、串行写入队列、返修兜底、检查点租约）；
- `git diff --check` 无空白错误、未误改基线文件。

---

## 8. 模板索引（按需加载）

- `templates/01-开发计划.md`（P2）
- `templates/02-任务编排器.md`（P4）
- `templates/03-流程与状态路由.md`（P5）
- `templates/04-多Agent任务执行器.md`（P6，zcode 适配版）
- `templates/05-执行恢复检查点.md`（P7，含 zcode session 恢复）
- `templates/06-任务卡.md`（P3，产出到 `tasks/T0N-*.md`）
- `references/门禁与检查命令.md`
