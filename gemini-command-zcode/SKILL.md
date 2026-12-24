---
name: gemini-command-zcode
description: 封装派发任务给 zcode 执行的标准调用方式（app-server 启动参数、会话驱动、指定 glm-5.3-flash 模型、观测验收与中断恢复）。当用户要求"让 zcode 执行任务 / 交给 zcode 做 / 用 zcode 跑一下 / 恢复 zcode 会话"或需要当前 Agent 派发任务给 zcode 并在完成后评审时使用。
user-invocable: true
whenToUse: 当用户要求由 zcode 执行开发或修改任务、拉起或恢复 zcode 会话，或采用「当前 Agent 派发 + zcode 执行 + 当前 Agent 评审」协作模式时使用。
---

# 调用 zcode 标准规范

本 skill 封装在任意 Agent 环境中启动、驱动、观测与恢复 `zcode` 执行任务的统一方式。

核心原则：
- **在 Orca 可见终端里拉起交互式 zcode tui**，让用户能实时看到执行过程，不默认使用 `-p` 无头模式。
- 默认使用 **`zcode app-server`**（ZCode Protocol stdio app server）启动并驱动会话（如在 Orca 环境中，由 Orca 可见终端承载交互式 `zcode` 会话）。
- **固定指定模型为 `glm-5.3-flash`**（按 provider 实际 modelId 为 `GLM-5.3-Flash` 或 `glm-5.3-flash`）；`zcode` CLI 不支持 `--model` 参数，必须在会话建立后通过协议 `session/setModel`（或会话内 `/model`）切换，不要静默使用其他默认模型。
- `zcode` 执行期间，调用方**不并发修改同一工作区**。
- 默认要求 `zcode` **不执行 `git commit`**，改动留在工作区供评审或用户确认。

---

## 1. 标准启动命令与协议格式

```bash
zcode app-server --cwd "<项目根目录>"
```

参数说明与注意事项：
- `app-server`：启动 ZCode Protocol stdio app server，通过标准输入输出按行（NDJSON）收发 JSON 消息。
- `--cwd "<项目根目录>"`：显式指定目标仓库或工作区目录。
- **不要传 `--model`**：`zcode` CLI 无 `--model` 选项，传入会报 `Unknown option '--model'`。
- **不要给 `app-server` 传 `--agent-always-background`**：该参数仅适用于 `--prompt` / `--target` / `tui`。
- **JSON 消息格式**：不带 `"jsonrpc"` 字段：
  - 客户端请求：`{"id": 1, "method": "<method>", "params": {...}}`
  - 服务端响应：`{"id": 1, "result": {...}}` 或 `{"id": 1, "error": {...}}`
  - 服务端事件推送：`{"method": "<event>", "params": {...}}`
  - 服务端反向请求：`{"id": "<serverReqId>", "method": "<method>", "params": {...}}`（客户端须按相同 `id` 回复 `{"id": "<serverReqId>", "result": {...}}`）

---

## 2. 标准使用流程

### 第 1 步：开工快检

1. 确认 `<项目根目录>` 正确。
2. 确认当前没有其他写入型 Agent 正在操作同一工作区。
3. 运行 `git status --short` 记录工作区基线；若已有用户未提交改动，在发给 `zcode` 的指令中明确列出这些文件，要求不得触碰或回退。

### 第 2 步：在 Orca 可见终端里拉起交互式 zcode tui（或启动 `app-server` 建立会话）

- 优先**在 Orca 可见终端里拉起交互式 zcode tui**，由 Orca 承载终端界面与交互过程，方便用户实时观察。
- 通过 `app-server` 协议驱动时：
  1. 执行 `zcode app-server --cwd "<项目根目录>"`，等待服务端推送 `startup/storageState` 且 `params.phase == "ready"`。
  2. 发送 `session/create` 创建会话：
     ```json
     {"id": 1, "method": "session/create", "params": {"workspace": {"workspacePath": "<项目根目录>", "workspaceKey": "<项目根目录>"}}}
     ```
  3. 创建过程中，服务端会发出反向请求 `session/requestRuntimePreferences`，客户端需立即回复（否则 15 秒超时）：
     ```json
     {"id": "<serverReqId>", "result": {"nativeSearchEnhancementsEnabled": false}}
     ```
  4. 从 `session/create` 响应的 `result.session.sessionId` 中取出 `<sessionId>`。

### 第 3 步：指定 `glm-5.3-flash` 模型与 `yolo` 权限模式

1. **切换模型为 `glm-5.3-flash`**（必做）：
   ```json
   {"id": 2, "method": "session/setModel", "params": {"sessionId": "<sessionId>", "model": {"providerId": "bigmodel-api", "modelId": "GLM-5.3-Flash", "options": {"reasoningLevel": "max"}}}}
   ```
   - 默认使用 API Key 版的 `providerId: "bigmodel-api"`、`modelId: "GLM-5.3-Flash"`，`options.reasoningLevel` 默认设为 `"max"`（该模型支持三档：`"low"` / `"high"` / `"max"`，不支持 `"off"` / `"medium"` / `"xhigh"`）；若当前环境配置了其他支持 `glm-5.3-flash` 的 provider，按实际 `providerId` 与 `modelId` 替换。
   - 若 `session/setModel` 返回 `Provider Registry 中不存在 Model` 或缺少参数错误，先检查 `~/.zcode/v2/provider_config.json` 中是否已配置对应静态 provider，不要静默使用其他默认模型。
2. **设置权限模式为 `yolo`**（默认放行文件写入、命令执行与 MCP 调用）：
   ```json
   {"id": 3, "method": "session/setMode", "params": {"sessionId": "<sessionId>", "mode": "yolo"}}
   ```

### 第 4 步：订阅事件并发送任务指令

1. 调用 `session/subscribe` 订阅当前 `<sessionId>` 的实时事件流。
2. 调用 `session/send` 发送任务指令：
   ```json
   {"id": 4, "method": "session/send", "params": {"sessionId": "<sessionId>", "content": "<任务指令>"}}
   ```

指令组织要求：
- **简短清晰**：复杂任务先落成文档（或直接引用已有任务文档路径），在指令中让 `zcode` 读取该文件。
- **写明关键约束**：
  - 真源位置（设计稿链接/节点、需求文档、目标文件路径），要求现场读取；
  - 允许修改的范围与禁止触碰的基线文件；
  - 明确**不要执行 `git commit`**；
  - 明确完成前必须运行的校验命令（如静态分析、单元测试等）及期望汇报内容。
- **避免重复发送**：发出后通过事件流确认已进入执行，不要盲目重发。

### 第 5 步：观测、等待与收口

按用户意图选择对应收口方式：

1. **派发后由当前 Agent 评审（如“让 zcode 执行，执行完你负责评审”）**：
   - 执行期间绝不与 `zcode` 并发修改工作区。
   - 持续监听事件流等待当前轮次结束，并用 `session/messages` 读取最终回复：
     - 遇到需要用户确认的业务阻塞、登录或权限问题：立即向用户汇报 `<sessionId>` 与阻塞点；
     - 已完成：切回本地做独立评审——检查 `git status --short` 和 `git diff`、对照需求或设计稿逐项核对、实跑分析与测试命令，再向用户汇报评审结论；如需返修，直接向同一 `<sessionId>` 继续发送 `session/send`；确认收口后调用 `session/close` 关闭会话。
2. **仅拉起并移交**：
   - 确认 `zcode` 已开始读取真源并推进任务后，向用户汇报 `<sessionId>` 和当前状态即可。

---

## 3. 中断与恢复（续跑）

- **同会话续跑（优先）**：启动 `zcode app-server --cwd "<项目根目录>"` 后，先用 `session/list`（`params: {"workspace": {"workspacePath": "<项目根目录>", "workspaceKey": "<项目根目录>"}}`）查最近会话，或直接用已知 `<sessionId>` 调用 `session/resume` 恢复，再确认模型仍为 `glm-5.3-flash`、权限为 `yolo` 后继续 `session/send`。
- **新会话续跑**：若原会话不可恢复，按第 2 节重新 `session/create` 并切好 `glm-5.3-flash` 与 `yolo`，指令中要求 `zcode` 先查看 `git status --short` / `git diff`，已完成的部分不重复执行。

---

## 4. 无头模式（`-p`）的限制与兜底

**默认禁止使用 `-p` / `--prompt` 无头模式**：
- 执行过程中不展示实时步骤和 subagent 进度，终端只会刷出 `ZCode Built-in skipped (not-due)` 等后台日志，直到全部结束才一次性输出；
- 无法在 CLI 参数中传 `--model`，且遇到权限确认、MCP 异常或业务阻塞时无法现场交互回复。

仅当用户明确要求非交互脚本化执行，或明确同意降级时才允许使用，且需先确认当前默认模型已为 `glm-5.3-flash` 并带上 `--verbose`：

```bash
zcode --cwd "<项目根目录>" --agent-always-background off --mode yolo --verbose -p "<简短指令>"
```

---

## 5. 会话内常用操作与排障

- `session/setModel`（或交互会话内 `/model`）：确认或切换为 `glm-5.3-flash`。
- `session/setMode`（或交互会话内 `/mode yolo`）：确认或切换权限模式为 `yolo`。
- `mcp/list`（或交互会话内 `/mcp status`）：检查所需 MCP 是否已连接；若真源依赖的 MCP 不可用，应停止执行并告知用户，禁止靠猜测继续。
- `session/stop` / `session/close`：中断当前轮次或关闭会话释放资源。
