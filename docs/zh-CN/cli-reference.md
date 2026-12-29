# session-peer CLI 参考

2026-11-02 源码检查时点：下述 v1.4.0 源码功能是在已发布 v1.3.3 的基础上准备的内容，并非可用性公告。使用前请查看[发布说明](releases/v1.4.0.md)及实际 GitHub/PyPI 发布状态。

[返回概览](../../README.zh-CN.md)

以下是详细的命令行为、安装选项、传输限制和历史验证记录。
程序化使用者还应遵循[v1兼容性契约](compatibility-v1.md)。

[![PyPI](https://img.shields.io/pypi/v/session-peer)](https://pypi.org/project/session-peer/)
[![CI](https://github.com/abruption/session-peer/actions/workflows/ci.yml/badge.svg)](https://github.com/abruption/session-peer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/pypi/pyversions/session-peer)](https://pypi.org/project/session-peer/)

通过单个 CLI 在本地或经由 SSH 向 **Claude Code 和 Codex 会话**发送消息。Claude 目标使用其原生收件箱套接字/管道；Codex 目标使用 `codex queue`。SSH 会在目的地运行相同的 Python 脚本，因此无需在目标端安装 session-peer 即可接收发送或列出请求。

本项目延续自 cc-peer，并保留了其 Git 历史记录和议题编号。session-peer 发布版本托管于 [PyPI](https://pypi.org/project/session-peer/) 和 [GitHub](https://github.com/abruption/session-peer/releases)；旧的 PyPI cc-peer 项目在发布最终的 0.5.1 版本后已归档。有关明确的迁移步骤，请参阅[从 cc-peer 迁移](#moving-from-cc-peer)。

## 支持与安全

- **错误与功能请求：** 请使用[议题模板](https://github.com/abruption/session-peer/issues/new/choose)。请先搜索现有议题。
- **安全漏洞：** [私下报告](https://github.com/abruption/session-peer/security/advisories/new)。参见 [SECURITY.md](../../SECURITY.zh-CN.md)。
- **私人咨询：** 发送邮件至 [support@abruption.dev](mailto:support@abruption.dev?subject=%5Bsession-peer%5D%20Support)，并在主题中注明 `[session-peer]`。如果您无法使用私下漏洞报告功能，电子邮件也是一种替代途径。

公开议题对所有人可见。请提供最小化、已脱敏的复现步骤；切勿附带对话历史记录、会话数据库、身份验证文件、令牌或私钥。电子邮件由人工审核，不会自动发布为议题。技术支持尽力而为，不保证响应时间。欢迎使用英文和韩文提交报告。

## 快速开始

使用 `pipx install session-peer` 或 `uv tool install session-peer` 安装 CLI。有关独立 CLI 加 Claude 技能的说明，请参阅[安装](#install)。

```bash
session-peer list                              # Claude, Codex + registered Antigravity
session-peer list --agent claude                # Claude-only filter
session-peer list --agent codex                 # saved Codex threads
session-peer list --agent codex --host worker   # saved threads on an SSH host

session-peer send --to api-worker --message "message"     # Claude name or PID
session-peer send --to 'codex:<full-thread-uuid>' --message "message" --output-format json
session-peer send --host worker --to 'codex:<full-thread-uuid>' --dry-run -m "message"
```

开发中的源码选项 `list --agent codex --codex-source-limit N` 显式限制本地Codex列表（N: 1–20,000）；拒绝host/device路由及其他智能体选择。省略时保持普通CLI发现行为。每个规范home最多实体化N+1行，全局合并也最多保留N+1行，顺序为数值更新时间降序、规范home、BINARY ID。同一home的别名合并，不同home中的相同ID保留。Python保留行对象为O(N)，另加home诊断；此选项不限制行字节宽度及SQLite扫描、排序资源。 UTF-8数据库使用显式BINARY ID排序；UTF-16数据库使用连接内的Python字符串排序，避免编码字节顺序改变全局前缀。

匹配行超过N时，`discovery.codex.truncated=true`，最后返回的行是超限检测sentinel。这是有界源窗口，不是完整清单或游标页。各home的 `sessionCount` 是实体化行数（最多N+1），`truncated` 表示是否超过N。成功读取即使截断仍可能保持成功退出状态，须检查证据。home错误仍报告发现不完整，并保留正常home的结果。

只读查询检查全部匹配行的ID/时间SQLite存储类型，包括保留窗口之外，但不会实体化全部行。这仍可能扫描全部元数据。其他字段值、文本解码及未访问页面的数据库损坏不会得到完整验证；有界窗口不是完整性检查。每个home的模式、元数据检查和行读取共用一个只读事务，但多个home不是原子快照。归档过滤器不变，不创建或修改索引及数据库。

将 `<full-thread-uuid>` 替换为目标端 Codex 列表中的完整 ID。`list` 默认包含所有已注册的适配器。Antigravity 仅列出活跃的、显式注册的桥接器。**请使用 `--agent codex` 进行过滤，而非 `--codex`**：`--codex` 不是受支持的标志，且与 `--codex-home` 和 `--codex-bin` 存在歧义。`send` 根据其目标选择代理，而非通过 `--agent` 标志。

**已投递/已入队并不代表已确认。** 已保存的 Codex 线程不一定正在运行。普通的发送不会激活会话；[显式 `--wake`](wake.md) 是可选功能，且不确认消息已被消费或回复。

<a id="delivery-explanation"></a>

<a id="传递说明开发中"></a>

### 传递说明（v1.3.0）

此功能从 v1.3.0 起可用。在 `send --dry-run` 中添加 `--explain`，即可查看所选本地、SSH 或配对设备目标、现有验证结果、传递方式及观察限制。`doctor --explain` 说明现有诊断快照和声明的支持能力，不验证特定目标是否已准备好接收提交。`handoff status --explain` 说明现有 intent 中保存的证据。每个已处理的 SSH 目标都会单独显示说明；意外错误仍可能中断现有的主机循环，导致后续目标未被处理。

```bash
session-peer send --host worker --to 'codex:<full-thread-uuid>' --message "Review the patch" --dry-run --explain
session-peer send --device RECEIVER_FINGERPRINT --to review --message "Review the patch" --dry-run --explain
session-peer doctor --explain
session-peer handoff status --correlation-id PREPARED_UUID --explain
```

说明复用所选命令的现有结果，不增加诊断、native 版本或 SSH 探测，也不激活目标或另行执行 `list`。原有 dry-run 本身可能包含版本检查。实际发送时会重新验证，因此预览成功不代表预留目标，也不保证提交、消费或完成。声明的支持能力、实际检查结果和未知事实会分别显示。未指定 `--wake` 时，不检查唤醒资格；指定后也只说明原有预检结果。

配对 dry-run 保留现有的、遵循接收端策略的 `resolve` 操作。现有连接探测只会与声明支持该功能的接收端协商可选的说明 context。此内部 context 带有版本，严格校验允许的字段，大小限制为 8 KiB；不会新增通用 JSON 输出，也不引入新的 handoff schema。只有接收端实际报告且通过验证的代理、目标和 home 才会显示，绝不根据发送端配置猜测。旧接收端仍保留独立确认的 native 结果，未报告的 context 保持未知，不尝试回退、额外探测或重发。

Handoff status 复用只读快照，不创建 intent、receipt capability、wait 或 collector，也不写入账本。提交、输入注入观察、显式 receipt 和最近保存的 wait 分别显示；即使 receipt 已 acknowledged，也不证明任务完成。保存的观察可能已经过时。只有已报告的 receipt 观察时间才会作为观察时间说明；说明生成时间或诊断快照时间不代表传递观察时间。普通发送不会因此获得 receipt ACK 支持。

此范围仅支持文本输出：将 `--explain` 与 `--json` 或 `--output-format json` 组合使用会报告用法错误。只有 `send --explain` 必须指定 `--dry-run`，`doctor --explain` 和 `handoff status --explain` 不需要。Send 仍会在读取消息或执行目标、账本操作前，拒绝将实验性 handoff 的 `--correlation-id`、`--request-ack`、`--observe-delivery`、`--wait-for` 与 `--explain` 组合使用。不使用新选项的现有命令保留原有输出、JSON 和退出契约；说明不会将状态查询成功变成 ACK 证据，也不会改变原命令退出结果的含义。

Send 的消息输入要求和限制保持不变。按原有方式使用 `--message`、`--message-file` 或 stdin，不自动生成占位正文。说明字段不包含正文或 receipt 秘密值。常规说明输出到 stdout，失败结果或意外提交证据的说明输出到 stderr，不改变现有摘要和错误的输出位置。未知证据仍显示为未知，实际发送结果不确定时禁止自动重发。

<a id="尚未发布的-v140-候选版本结构化发送预览-357"></a>

### 请求 ID 和重试

仅在使用 `--device` 或通过 `--antigravity-generation` 固定桥接代次时使用 `send --request-id UUID`。向 Claude 或 Codex 发送的普通本地和 SSH 消息没有接收端去重机制。早期版本可能会静默忽略此 ID。现在这类发送会在提交前返回 `unsupported_request_id` 并以状态码 1 退出，试运行也是如此。交接使用单独的 `--correlation-id` 来核对结果。如果上次尝试的结果未知，请先向接收端核实。请勿自动重试。

### v1.4.0 源码：结构化发送预览 (#357)

`send --dry-run --explain-json` 可为本地或 SSH 验证选择带有版本且仅含允许字段的 JSON 说明。它与文本预览使用相同的分类，并基于 SSH 适配器加工前的原生响应。普通消息输入要求和限制仍适用，不会生成占位正文。输出不包含消息内容、原始错误和路径。结果未知或存在意外提交证据时，验证失败，且不会授权自动重试。

`--explain-json` 可与 `--json` 一起使用，但必须指定 `--dry-run`，且会在读取消息或处理目的地之前拒绝与 `--explain`、配对设备及实验性 handoff 模式组合使用。现有 `--explain` 仍仅支持文本，普通 CLI JSON 保持不变。现有 dry-run 检查可能启动本地或版本查询进程、建立 SSH 连接，但此模式不会入队、投递至 inbox、启动模型、预留唤醒额度或创建 handoff 授权。预览通过仅表示检查时点的结果，不代表批准、预留、后续发送安全、消费或 ACK。

### 可选配对设备与 Antigravity (v0.9)

这些功能自 PyPI v0.9.0 起提供。Antigravity 仍处于实验阶段，配对传输仍处于 Beta 阶段；仍需进行操作验证。使用 `pipx install 'session-peer[relay]'` 安装额外组件。`[relay]` 额外组件（Unix、Python 3.11+）支持通过直接连接或自建 WSS 中继进行经过身份验证的配对设备传递。配对会固定设备身份；单独的操作员策略允许特定的代理目标和操作。盲中继无法解密应用消息。在公开端点之前，请遵循[配对设备设置与操作指南](paired-devices.md)。该测试版不提供 NAT 穿透或托管公共服务。

`list --paired` 会连接指定的现有私有状态目录中已配对的多个接收端。结果排除本地会话。仅查询单个接收端时，请使用 `list --device`。普通 `list` 和 `--all` 保留原有范围。

```sh
session-peer list --paired --device-state /private/client-state --device-route direct --json
```

使用 Direct 时，必须能访问接收端的私有 TCP 端口。Abruption 托管的 Relay 已于 2026-11-27 停用。仍可自行部署中继。[停用公告](https://github.com/abruption/session-peer/issues/413)

Antigravity 需要在现有 TUI 内显式启动桥接器；参见 [Antigravity 设置](antigravity.md)。它是可选的，不会改变 Claude/Codex 发现机制；活跃的 Antigravity 注册项也会出现在未过滤的列表中。常规的本地和 SSH 命令保留其仅依赖标准库的安装方式。参见 [v0.9 发布说明](releases/v0.9.0.md)。

### 消息输入与结果输出

#### 固定接收会话代次的前置条件（开发中）

`list --with-target-generation --json` 为每行添加 `targetGeneration` 和
`generationStatus`。对于能核实操作系统进程创建信息的 Claude 接收端，可将 `tg1:`
标记传给 `send --target-generation TOKEN`；`--dry-run` 和 SSH 也使用原目标的标记。
它是发送前置条件，不是秘密、权限、ACK 或重发、去重凭据。不使用时保留现有输出和行为。

发送前重新核实注册记录、进程创建信息和接收端，再核实已连接的套接字或管道服务器 PID，
之后才写入消息和 Windows 认证行。名称、PID 被复用或接收端变化时以 `stale_target`
拒绝；无法证明身份时不作猜测。同一代次进程的状态或名称更新本身不会使标记失效。
此功能不认证模型身份，也不防范同一 OS 账户的恶意进程；缺少所需 OS API 时不可使用。
创建信息的精度取决于 OS（Linux 使用启动 ID 和开始时间的 clock tick），并不保证全局唯一、
防克隆的身份或密码学上的 SSH 主机密钥连续性。

`stale_target` 拒绝结果包含 `lastSeenTarget`，记录原请求指定的 Claude 代次，
不是重新查找后继进程的结果。这一有限元数据不包含进程创建值、路径、用户名或主机名。

`{"status":"refused","reason":"stale_target","submitted":false,"retryAllowed":false,"lastSeenTarget":{"agent":"claude","targetGeneration":"tg1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}`

`target_generation_unavailable` 表示无法核实原生目标的身份信息；
`unsupported_target_generation` 表示目标不支持该前置条件。
这两种结果均不包含 `lastSeenTarget`，也不授权重发。
源码传输与重启回归测试使用专用协议收件箱和本地 SSH 替身，
不代表实际远程主机或原生代理的验证。

交接发送时，如果指定了无效或不受支持的 `--target-generation`，命令会在准备发送意图或连接远端前拒绝请求。已配对的设备使用独立的身份校验规则。

Codex 队列、Antigravity 和配对设备不具备此接收进程代次保证。通用代次固定请求会在入队、
wake 前拒绝，并保留各自既有契约。重新核实 Codex 写入进程，不能原子地限制之后消费
持久队列的进程。#180 的完整工作仍未完成；该功能尚未在 v1.0.4 发布，不会自动回退或重发。

2026-10-15 对 native Codex [0.162.1](https://github.com/openai/codex/tree/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs) 的队列输入路径进行了审查，但未找到可用的、原子检查原始写入进程代次的前置条件。在已检查的源码中，获取锁的路径不写入代次令牌，线程的 `sessionId` 在恢复后保持不变，而 `thread/queue/add` 接受线程、输入和客户端消息 ID，而非代次前置条件。已检查的 `turn/steer` 路径在活动轮次锁内检查 `expectedTurnId`，但 session-peer 不将这种轮次专用检查用作写入进程代次。这些结论仅限于固定的源码路径，并不证明所有 native API 或未来版本都不存在该功能。PID、启动时间和锁的复查、队列 ID、`canAcceptDirectInput`、`sessionId` 不能确立所需的原始代次保证，因此 Codex 的 `targetGeneration` 继续报告为 `unsupported`。#180 保持未完成，以等待另行验证的 native 契约。

`--message TEXT`（短形式 `-m`）指定发送到目标端的文本。`--output-format text|json` 选择命令结果的格式，而非消息格式。它适用于 `list`、`send`、`doctor` 和 `update`；默认值为 `text`。现有的 `--json` 保留为 `--output-format json` 的别名。

```bash
session-peer send --to worker --message "Report progress" --output-format json
session-peer send --to worker -m - --output-format json < message.txt
session-peer list --output-format json
```

传统的按位置传入消息和省略消息的 stdin 输入方式仍然有效。请使用位置参数消息或 `--message` 之一，切勿两者并用。`--message -` 从 stdin 读取；显式的空消息仍然会被拒绝。要发送以破折号开头的文本，请使用 `--message='--literal text'` 或 stdin。内部 SSH `--b64` 输入不能与任何一种公开消息形式结合使用。

`--json --output-format json` 是合法的；无论先后顺序，将 `--json` 与 `--output-format text` 组合都会报错。无效或矛盾的输出选项属于 argparse 用法错误（stderr，退出码 2）；消息来源冲突属于普通命令错误（请求时为 JSON，退出码 1）。无论哪种情况均不会提交任何消息。JSON 结果仍然描述提交情况而非接收情况；这些标志并未引入结构化的 JSON 消息输入协议。

<a id="route-presets"></a>

<a id="本地路径预设开发中"></a>

## 本地路径预设（v1.3.0）

此功能从 v1.3.0 起可用。可选的 `preset` 命令保存的是连接路径，而不是接收者。在 Mac/Linux 上，使用 `--preset` 选择一个本地或 SSH 路径，用于常规 Claude Code、Codex 会话列表查询或发送。Windows 预设操作会被拒绝，现有 Windows 命令保持不变。

```bash
session-peer preset add work-mac --host user@work-mac --agent codex --codex-home /Users/user/.codex
session-peer preset list
session-peer preset show work-mac --json
session-peer list --preset work-mac
session-peer send --preset work-mac --to 'codex:<full-thread-uuid>' --message "Review the patch" --dry-run
session-peer send --preset work-mac --preset-revision 'dp1:<HASH>' --to 'codex:<full-thread-uuid>' --message "Review the patch"
session-peer preset replace work-mac --expect-revision 'dp1:<HASH>' --host user@new-mac --agent codex --codex-home /Users/user/.codex
session-peer preset remove work-mac --expect-revision 'dp1:<CURRENT-HASH>'
```

将 UUID 替换为当前列表中确认的值，将哈希替换为所选预设显示的准确 revision。实际发送必须提供 `--preset-revision`，dry-run 可以省略。`dp1:` 哈希仅涵盖预设名称和已验证路径的准确值，不证明 DNS、SSH 配置、主机密钥、native 所有权、权限、代际或 ACK。路径值变化后必须重新确认；恢复相同值会得到相同哈希。修改、删除需要 `--expect-revision`，重复名称的新增操作会被拒绝。

接收者的名称、PID、UUID、代际令牌均不保存。`--to` 仍然必填；名称按现有规则重新查找当前目标，并非绑定到先前会话的地址。现有显式 `--target-generation`、writer 和存储检查，以及结果不确定时禁止自动重发的原则保持不变。预设名称不证明人员身份或消息已送达。

存储位置为 `$XDG_CONFIG_HOME/session-peer/destinations.json`；变量未设置时使用 `~/.config/session-peer/destinations.json`。指定的基础路径必须是绝对路径。应用目录采用仅所有者可访问的 0700 权限，文件采用仅所有者可访问的 0600 或更严格权限。符号链接、不安全的所有权或权限、重复或未知 JSON 键、无效 UTF-8、超过 128 项或超过 64 KiB 的文件均被拒绝，不回退到其他路径。名称格式为 `[a-z][a-z0-9_-]{0,63}`。模式仅保存传输方式、代理类型、需要时的一个 SSH 主机，以及 Codex 路径的绝对 home:

```json
{"schemaVersion":1,"presets":{"work-mac":{"transport":"ssh","agent":"codex","host":"user@work-mac","codexHome":"/Users/user/.codex"}}}
```

预设不能与显式 `--host`、`--codex-home`、`--agent`、`--ssh-opt` 或 `--codex-bin` 组合，即使值相同也不例外；Reply-To URI、配对设备、Antigravity、wake 和实验性 handoff 组合也不在范围内。不保存凭据、可执行文件路径、SSH 命令或选项、审批设置或 receipt 秘密值。现有操作员拥有的 SSH 配置仍然适用。

`preset list` 和 `preset show` 只读取配置，不执行 native 发现、SSH、更新通知或后台刷新，也不会因读取而初始化缺失的存储。相比之下，`list --preset` 会显式执行所选单一路径的常规发现，包括现有的远程探测和部分失败处理。不会连接其他预设，也不会添加群组广播。

文本列表查询和发送会在现有操作之前，将所选路径和 revision 输出到 stderr。现有 native 结果 JSON、stdout 和退出契约保持不变；预设标志、revision 和本地文件路径不会通过 SSH 转发。每次调用使用一次读取的快照。之后修改或删除预设不会取消已展开的调用，实际提交仍会重新验证 native 目标。这不保证存储或所有权的原子证明、接收侧去重、消费、ACK 或任务完成。

`preset_commit_unconfirmed` 表示原子替换可能已经可见，但无法确认其持久性。重试前请检查当前配置；不会自动回滚。

受检上级路径必须归 root 或当前用户所有，且不能由其他用户写入；root 所有的 sticky 临时目录除外，配置的直接父目录必须归当前用户所有。打开所有路径组成部分时均不跟随符号链接。专用存储中的扩展 ACL 条目会被保守地拒绝；macOS 上级路径允许 deny-only ACL，但 allow 条目或无法验证的 ACL 会被拒绝，同时也会检查 Linux POSIX ACL。空值或相对路径的 `XDG_CONFIG_HOME` 会被拒绝，不会静默改用其他位置。不会自动修复现有权限：请选择安全的用户专用绝对配置路径，或保留私有备份后离线检查、修复无效配置；不要公开其内容。

在 macOS 上，忽略所有权的挂载会以 `preset_ownership_unenforced` 被拒绝，无法查询或验证挂载状态时则以 `preset_mount_unverifiable` 被拒绝。不会仅凭模式位断定所有权已强制执行。Linux 也会拒绝上级路径中的 ACL，以及无法验证 ACL 状态的文件系统。中断管理命令后请检查当前配置，因为更改可能已经可见；目录同步失败不会被静默当作成功。

<a id="尚未发布的-v140-候选版本mcp-预设-359"></a>

### v1.4.0 源码：MCP 预设 (#359)

输入签名: `list_sessions(destination="local", agent=null, include_inactive=false, preset=null, preset_revision=null)`; `send_message(destination, target, message, dry_run=false, wake=false, wake_timeout=30, preset=null, preset_revision=null)`; `preflight_send(destination, target, message, wake=false, wake_timeout=30, preset=null, preset_revision=null)`.

MCP 预设查询和选择使用操作员的显式允许列表及现有安全快照读取函数，不新增 CLI 预设管理命令或自动选择。参见 [MCP 预设策略与限制](mcp.md)。MCP 选择会展开已批准的路径，而不会将 CLI `--preset` 与显式路由选项组合。现有 CLI 输出、修订令牌和文件系统安全约定保持不变。

对于 MCP `list_sessions`、`preflight_send` 和 `send_message`，可选的 `preset`、`preset_revision` 输入既需要现有操作权限，也需要 `presets`。实际发送必须提供当前 `dp1:` 修订令牌和明确目标。与 wake 或 Reply-To URI 的组合会被拒绝。修订令牌在查询时检查，不代表目标代次或权限；之后的修改也不能取消已为调用展开的路径。

新增的 64 KiB 工具结果限制仅适用于 `list_presets` 元数据查询。预设仅作为现有操作的路由选择器，仍要求相同的操作授权及与策略路由完全匹配。成功的 `list_sessions` 和 `send_message` 响应保留现有 CLI 模式与原生载荷，不增加预设元数据、新命令名或额外的数据投影。现有原生证据和传输限制保持不变，实际发送不会新增合计 64 KiB 的限制。请通过 `list_presets` 单独检查修订令牌。选择预设的 `preflight_send` 只能额外包含安全的预设元数据：`name`、`agent`、`transport` 和 `revision`。

任一已批准项缺失或其路由与策略不匹配时，整个元数据查询都会被原子拒绝。固定的选择拒绝代码包括 `preset_platform_unsupported`、`preset_route_unsupported`、`preset_revision_mismatch` 和 `preset_storage_unavailable`；不会尝试管理操作或文件系统修复。元数据查询错误发生在调用之前。调用后的 I/O 错误或实际发送响应的解码失败可能发生在提交之后，因此必须报告 `outcome_unknown` 和 `retryAllowed=false`，切勿自动重试。已确认的原生排队或提交证据必须保留。

<a id="接收者地址簿开发中"></a>

### 接收者地址簿（v1.3.0）

此功能从 v1.3.0 起可用。路径预设仍只保存路径。单独启用的地址簿将用户提供的显示标签绑定到在本地或 SSH Mac/Linux 路径上明确选择的 Claude Code 或 Codex 接收者。标签不认证人员身份。配对设备、Antigravity 和 Windows 均被拒绝。未显式执行地址簿操作或使用 `--address` 的命令不会读取地址簿配置，也不添加自动迁移或回退。

```bash
session-peer address resolve --preset work-mac --to 'codex:<full-thread-uuid>' --json
session-peer address add review --label Review --preset work-mac --to 'codex:<full-thread-uuid>' --expect-selection 'as1:<HASH>'
session-peer address discover --address review --json
session-peer send --address review --dry-run --message 'Review the patch'
session-peer send --address review --address-revision 'ab1:<HASH>' --confirm-target 'codex:<full-thread-uuid>' --message 'Review the patch'
session-peer address reselect review --expect-revision 'ab1:<OLD_HASH>' --to 'codex:<new-full-thread-uuid>' --expect-selection 'as1:<NEW_HASH>'
session-peer address remove review --expect-revision 'ab1:<HASH>'
```

请将占位符替换为实际报告的准确值。在 `add` 前检查 `address resolve` 的结果，并使用其中的 `as1:` 观察 revision。在 `reselect` 前，先使用同一预设再次 resolve 所需的新目标，并检查新的 `as1:` 值。`as1:` 是所观察到的选择元数据的 revision，不是授权、native epoch 或消费证据。每次成功新增或重新选择都会生成新的 `bindingId`，并将其纳入 `ab1:` 地址 revision。因此，即使删除后重建完全相同的地址，也不能复用旧 revision。路径的 `dp1:` 仍是值的哈希：恢复相同预设值会得到相同哈希，而不是新的 epoch。

`address list` 和 `address show` 只读取配置。`address resolve` 和 `address discover` 显式检查所选接收者的元数据，不生成占位消息、不执行 native CLI 或版本探测，也不激活模型或会话；现有的 OS 进程元数据检查仍可能运行。Discover 最多接受 16 个不同的 `--address` 名称，仅在路径、home 和固定的 SSH 密钥 context 完全相同时分组，每组检查一次。它保留每个地址的部分失败；只要有一个选择检查失败或不再匹配，就返回退出码 1。它不会扫描网络或进行群组广播。引用的预设缺失，或路径、revision 发生变化时会被拒绝，绝不回退到保存的旧路径。

Claude 地址保存选定的 `tg1:` 代次，并在提交前使用现有的连接对端前置检查。Codex 地址保存完整线程 UUID、准确的 home 和 `aw1:` writer 观察，并在产生副作用前重复现有检查。Codex 代次仍**不受支持**：writer 观察和重新验证并不提供对原有 native 实例代次的原子验证保证。Writer 已更改或无法确认时，必须显式重新选择，不会自动改选目标或重放。SSH 选择要求在实际连接上验证主机密钥，并在实际发送时固定使用同一密钥。这既不认证人员身份，也不证明 SSH 配置或 SQLite 存储的同一性。

实际发送必须同时提供当前 `--address-revision` 和准确的 `--confirm-target`，dry-run 可以省略。`--address` 不能与 `--to`、`--preset`、显式主机、native 或 SSH 覆盖项、配对设备、wake、handoff 或 Reply-To URI 路由组合使用。常规消息输入和限制保持不变。结果未知时也不允许自动重发。提供常规消息输入后，可使用 `send --address NAME --dry-run --explain` 查看纯文本传递预览。`--explain` 不能与 JSON 输出组合使用，`--address` 的 wake 和 handoff 限制仍然适用。

存储是位于 `destinations.json` 旁的独立 `addresses.json`，采用 `schemaVersion: 1`，大小限制为 64 KiB，最多 128 项。它使用与预设相同的所有者、权限、ACL、挂载和不跟随符号链接的路径检查，不自动修复或迁移文件。地址名称遵循预设名称语法；显示标签会规范化为 NFC，最多 128 个字符，并拒绝控制字符、双向控制字符和格式字符。管理操作的 commit 未确认时，更改也可能已经可见，重试前请检查当前配置。绑定 revision 不增加接收侧去重、ACK 或任务完成证据。

<a id="install"></a>
## 可选的交互式短命令

在包含这些文件的版本中，Bash/zsh 和 PowerShell 用户可以自行启用仅在当前 shell 生效的 `sp` 别名。它调用当前选中的 `session-peer` 命令，保持参数、标准输入、输出、退出码和权限不变。它不是独立的参数解析器，也不是 Python/TypeScript 选择器。脚本、SSH 请求和自动生成的回复指令仍应使用正式命令。不要同时安装两个实现；切换时使用原安装管理工具，并确认 shell 优先找到哪个命令。

wheel 和源码发行包在 `session_peer_shorthand` 中包含启用脚本。安装不会自动启用，也不会修改配置文件或 PATH。请使用所选安装对应的 Python 解释器定位文件：已激活的 pip 虚拟环境解释器，或通过 `pipx environment --value PIPX_LOCAL_VENVS`、`uv tool dir` 查到的工具环境解释器。Unix 工具环境通常包含 `session-peer/bin/python`，Windows 使用 `session-peer/Scripts/python.exe`。请查看实际环境，不要猜测位置。模块只输出文件路径；在 shell 中加载前请先审阅文件。

```bash
asset=$("/path/to/tool/python" -I -m session_peer_shorthand bash)
source "$asset"
sp --version
source "${asset%/*}/sp-remove.sh"
```

```powershell
$asset = & 'C:\path\to\tool\Scripts\python.exe' -I -m session_peer_shorthand powershell
. $asset
sp --version
. $asset -Remove
```

如果已有 `sp` 可执行文件、别名或函数，脚本会拒绝启用而不会覆盖。PowerShell 通常已将 `sp` 定义为 `Set-ItemProperty` 的别名，因此默认会拒绝启用；除非您明确决定自行处理冲突，否则请继续使用正式命令。Bash/zsh 必须通过 source 加载，PowerShell 必须通过 dot-source 加载。不支持 cmd.exe。别名遵循 shell 的正常展开规则；Bash 在非交互脚本中默认关闭别名展开，因此脚本应使用正式命令。

如果此方式创建的别名没有被修改，重复启用会成功且不产生额外变更。移除操作只针对同一 shell 中创建的别名；若已被替换成其他别名或命令，则拒绝移除。关闭 shell 也会清除别名。通过原管理工具升级后，别名仍指向正式命令，而非复制的运行时。在卸载或切换实现前请先移除别名；包卸载不会修改正在运行的 shell。除非您愿意自行负责持久配置及其移除，否则不要把这些文件加入 shell 配置文件。

standalone 安装方式不变，不会自动安装这些文件。如果要搭配 standalone 使用，请从已审阅的检出目录取得文件，或从对应版本经过验证的源码发行包提取 `session_peer_shorthand`。遵循[发行验证](../../RELEASING.zh-CN.md)流程，不要直接加载未经验证的下载。确保 PATH 能找到正式命令，再直接加载审阅后的本地文件。手动选择文件的更新和移除由您负责，不会改变 standalone、pipx、uv 或 pip 的管理归属。冲突检查仅覆盖当前 shell 和 PATH 中可见的命令，不覆盖其他 shell 或将来的 PATH 变更。

## 安装

Python 3.9+，仅限标准库 —— 无外部依赖。

### pip

在激活的虚拟环境中：

```bash
python -m pip install session-peer
```

或者使用 [pipx](https://pipx.pypa.io/) 进行隔离安装：

```bash
pipx install session-peer
```

或者使用 `uv tool install session-peer`。包管理器会安装 `session-peer` 命令，但不会安装[代理技能](#the-skill)。请从专用仓库安装 Claude Code、Codex 和 Antigravity 技能：

```bash
npx -y skills@latest add abruption/session-peer-skill \
  --skill session-peer --global \
  --agent claude-code --agent codex --agent antigravity \
  --copy --yes
```

<a id="installsh"></a>
### install.sh

验证独立安装需要支持证明验证的近期GitHub CLI。验证不可变发行发布前请使用pipx/uv/pip；历史v1.0.2没有经过验证的独立资产。执行下载代码前按[引导步骤](../../RELEASING.zh-CN.md)认证安装程序。以下命令假定已有可信安装程序检出，默认仍下载最新验证发行。本地文件需要明确 `--local-source`，未经验证的开发main需要明确 `--main`。

一步安装命令和技能。适用于隔离环境主机或通过 SSH 远程部署：

```bash
git clone https://github.com/abruption/session-peer && cd session-peer

./install.sh                          # this machine
./install.sh --host build-server      # a remote machine, over SSH
./install.sh --host web-01 --host db  # several at once
```

这会将 `session_peer.py` 放置在 `~/.local/share/session-peer/` 中，将 [session-peer 技能](https://github.com/abruption/session-peer-skill/blob/main/session-peer/SKILL.md)的兼容副本安装在 `~/.claude/skills/session-peer/` 和 `~/.agents/skills/session-peer/` 中，并建立链接 `~/.local/bin/session-peer`。由其他管理器安装的技能、符号链接及现有 cc-peer 文件均会保留。`./install.sh --uninstall [--host ...]` 只移除安装器拥有的文件；没有所有权标记的旧技能会保留。

`session-peer update` 会从最新的 GitHub Release 刷新独立程序。`./install.sh --host <host>` 验证最新发行并通过SSH推送其程序和技能。当已安装版本不同或不存在时，`session-peer update --host <host>` 仅推送程序；添加 `--check` 仅报告而不作任何更改。有关包管理器安装和远程限制，请参阅[更新](#updating)。

**远程安装直接通过 SSH 连接本身推送文件**，因此目标端无需互联网访问权限。安装独立文件需要 `python3` 和 SSH 访问权限。收发消息还需要目标端上存在所选代理的原生收件箱或队列。

对于明确信任的本地开发源码：

```bash
# Explicitly trust reviewed local source for development only.
./install.sh --local-source
```

<a id="the-skill"></a>
### 技能

公开技能的正式版本由 [session-peer-skill 仓库](https://github.com/abruption/session-peer-skill)维护。独立安装程序为隔离网络和 SSH 安装保留兼容副本，并将其分别放置在 Claude Code 的 `~/.claude/skills/session-peer/SKILL.md` 和 Codex 的 `~/.agents/skills/session-peer/SKILL.md` 中。Claude 路径依次遵循 `CLAUDE_CONFIG_DIR`、`ANTHROPIC_CONFIG_DIR` 和默认位置。安装器不会覆盖或删除由其他管理器维护的技能。若要为 Claude Code、Codex 与 Antigravity 进行全局安装，请使用上面的 Skills CLI 命令。技能负责指导目标和消息选择，Python 程序负责发现与传输。安装不会改变任何代理的权限或入站设置。

## 用法

```bash
session-peer list                                  # Claude + Codex on this machine
session-peer list --host web-01                    # Claude + Codex over there
session-peer list --host web-01 --all              # Claude stale records / no inbox
session-peer list --agent codex --all              # include archived Codex threads
session-peer doctor                                # local inbox/tool/home diagnostics
session-peer doctor --host web-01                  # run the same checks there
session-peer doctor --host web-01 --check-return-route  # also test SSH back here

session-peer send --to api-worker "message"        # local session
session-peer send --host web-01 --to api-worker "message"
session-peer send --host deploy@web-01 --to api-worker "message"  # explicit SSH user
session-peer send --host web-01 --to 4011 "message"          # address by pid
git log --oneline -5 | session-peer send --host web-01 --to api-worker -   # stdin

session-peer send --host web-01 --to api-worker --dry-run "x"   # resolve only
session-peer list --host web-01 --json             # machine-readable
session-peer list --no-update-notice                # disable cached update notices/checks

session-peer send --host web-01 --ssh-opt=-p --ssh-opt=2222 --to api-worker "..."   # note the '='

# Envelope. Sends identify the Claude/Codex sender and how to answer when the
# current agent session and a return route can be detected.
session-peer send --host web-01 --to api-worker --no-reply-to "..."         # no return address
session-peer send --host web-01 --to api-worker --no-from "..."             # no From: header
session-peer send --host web-01 --to api-worker --reply-to 100.64.0.5 "..." # state the address
```

在代理会话内部，默认信封显式标识发送者：

```text
From: codex:01a08dd6-d3f6-7783-a62b-52c1fd049181 @ abruptly@mac-mini-m4.example.ts.net

message

---
Reply-To: session-peer://v1/reply?agent=codex&session=01a08dd6-d3f6-7783-a62b-52c1fd049181&transport=ssh&host=abruptly%40mac-mini-m4.example.ts.net
Reply: python3 /path/to/session_peer.py send --host abruptly@mac-mini-m4.example.ts.net --to codex:01a08dd6-d3f6-7783-a62b-52c1fd049181 --no-reply-to
```

Claude 发送者在相同位置使用 `claude:<session-name>`。该身份是从当前进程环境中推导出的尽力而为文本；它并非经过身份验证的声明。普通的 shell 没有可通告的代理身份。当原始目标位于同一台机器上且自动检测到了回复路由时，生成的命令会省略 `--host` 并进行本地投递。当显式的 `--reply-to` 或配置的回复主机指定为本机器上的当前操作系统用户时，它也会被规范化。其他显式路由和实际的远程发送则继续通告 SSH 路由。

`Reply-To` 是规范的、带版本的地址。将完整的 URI 作为 `--to` 传回；session-peer 会验证每个字段并选择本地或 SSH 投递：

```bash
session-peer send --to 'session-peer://v1/reply?agent=claude&session=api-worker&transport=local' 'done'
```

如果 Claude 会话名仅由十进制数字组成，请使用提供的 `Reply-To` URI 或 `Reply:` 命令回复。由于 `--to` 将十进制数字解释为 PID，这两种方式都使用发送方的进程 ID。重名时也可能使用 PID。如果当前列表无法唯一确定发送方，session-peer 会省略回复提示。进程退出后，PID 可能会被重用。

保留 `Reply:` 命令是为了保持兼容性。应将这两种形式均视为不受信任的输入：请配合 session-peer 使用该 URI，而不是直接对其进行求值（evaluate）或 source 执行。指向本机器当前操作系统用户的 URI 会规范化为本地投递，从而避免不必要的自身 SSH 认证流程。当发送者环境能够识别时，Codex 地址可能包含编码后的 `codexHome`。

在 Windows 上进行本地回复时，PowerShell 的 `Reply:` 命令会将编码后的 URI 传给 Python。
从其他主机回复 Windows 发送方时，请在接收主机上使用已安装的 session-peer 和 `Reply-To`。
在 Windows 上直接向本地 Claude 会话发送消息时，如果发送者信息与回复均已启用，也可提供原生回复路径。

重复使用 `--host` 可对多个 SSH 目的地进行操作。`--json` 在 `list`、`send`、`doctor` 和 `update` 中可用。

### JSON 响应契约

`list`、`send`、`doctor`、`update` 的普通 `--json` 结果使用以下带模式版本的信封。可选的 `--explain-json` 输出（`send.preflight`）及 MCP 元数据和预检响应使用各自文档规定的模式，并有意省略 `host`；不要补入主机，也不要因字段缺失而推断路径：

```json
{
  "schemaVersion": 1,
  "ok": true,
  "host": "mac-mini.example.ts.net",
  "command": "list",
  "sessions": [],
  "version": "0.8.0"
}
```

- `schemaVersion` 对通用信封进行版本控制。特定命令的嵌套模式（如 `clientUpdate` 和 `codexHomeResolution`）带有它们自己的版本。
- `ok` 在每次成功和失败时都会出现。非零的进程退出码仍可能包含针对其他主机的成功结果。
- `host` 标识该结果适用的目的地。本地结果使用操作系统主机名。由 Tailscale 解析的目的地使用经过验证的 MagicDNS 身份；若调用者提供了不同的 SSH 别名，则 `sshHost` 会保留该别名。
- `command` 为 `list`、`send`、`doctor` 或 `update`。其余字段为该命令的有效负载，失败时会添加 `error` 以及任何结构化的诊断字段。

本地或单主机调用会输出一个对象。重复使用 `--host` 会按请求顺序输出包含这些相同、可独立归属对象的数组。在连接之前发生的失败（如无效的消息输入）仍会针对每个请求的目的地输出一次。所有四个命令共享这种基数关系，因此使用者只需根据对象还是数组进行分支处理，然后使用相同的信封字段即可。

常规命令会读取专用的 24 小时更新缓存。缺失、过期或无效的缓存会启动一次分离的、尽力而为的 GitHub 刷新，且绝不延迟或更改所请求的命令。当最新的缓存证明调用的 CLI 落后于稳定版本时，JSON 结果会添加 `clientUpdate`：

```json
{
  "clientUpdate": {
    "schemaVersion": 1,
    "status": "available",
    "current": "0.7.0",
    "latest": "0.7.1",
    "checkedAt": "2026-09-16T10:00:00Z",
    "source": "github_release_cache",
    "command": "session-peer update"
  }
}
```

人类可读的输出会在 stderr 上获得相同的简短提示。当客户端为最新版本、缓存不可用或过期、主机离线或禁用了通知时，该字段会被省略，因此仅凭缺少该字段并不能证明客户端为最新版本。对于多主机命令，这一事实仍局限于单个调用的 CLI，并会被复制到每个结果对象中；目的地的 `remoteVersion` 字段保留各自独立的含义。远程子进程不会执行自己的刷新。

启用 MagicDNS 时，session-peer 将 `tailscale status --json` 中的短 DNS 名称、完整 DNS 名称和已分配的 Tailscale IP 用作路由提示。设备自行报告的名称不参与目的地选择。显式 SSH 选项优先。匹配映射时，session-peer 会在自动路由前用 `ssh -G` 检查实际生效的 OpenSSH 配置。等价的 IPv6 地址使用相同的查询值。当 `HostName` 指向其他目的地，或已显式指定或配置代理路径时，保留原始 SSH 目的地，并保留已配置的 `HostKeyAlias`。

配置检查有时间限制。检查失败时，普通命令保留指定的 SSH 目的地和选项。当自动路由需要这项检查时，限时交接要求检查成功。

自动路由时，`host` 显示当前 MagicDNS FQDN。SSH 接收原始别名，若该别名与 FQDN 不同，则会单独显示为 `sshHost`。所选对等节点离线或名称有歧义时会在连接前停止。包括 `none` 在内的显式 `ProxyJump` 设置会保留原始 SSH 别名。显式回复主机名会保持原样，省略登录用户时使用本地用户名。

主机身份不提供登录账户：`known_hosts`、Tailscale 对等节点和 MagicDNS 名称标识的是机器，而不是其操作系统用户。请将账户指定为 `--host USER@HOST`，或为原始别名进行配置：

```sshconfig
Host web-01
    User deploy
```

显式的 `USER@HOST` 具有最高优先级。否则 session-peer 会使用相同的别名和选项运行 `ssh -G`，以报告生效的 OpenSSH 配置或本地用户默认值。它绝不会根据其他机器进行推测，也不会尝试使用不同的用户名重试失败的登录。

成功的远程结果和 SSH 连接失败会添加 `sshUser` 和 `sshUserSource`；当 `ssh -G` 无法解析时，来源为 `explicit`、`ssh_config_or_local_default` 或 `unknown`。连接失败还会添加 `sshFailure`，分类为 `authentication_failed`、`host_key_failed`、`timeout` 或 `transport_failed`。认证错误会指引调用者使用 `--host USER@HOST` 或原始别名的 SSH `User` 设置，并且绝不会进行重试。

退出码：`0` 命令成功（包括列出或预检运行 dry-run），`1` 操作错误，`2` CLI 用法错误或未解析的目标被报告为 no-target，以及 `130` 中断（Ctrl-C）。Codex 队列拒绝（包括缺失 rollout）属于操作错误（`1`）；预检运行期间缺失已保存的线程返回 `2`。发送操作退出码为 `0` 并不确认消息已被消费或回复。

<a id="限时-handoff-观察v13-候选版本"></a>

### 限时 handoff 观察（v1.3.0）

```sh
session-peer handoff status --correlation-id PREPARED_UUID --json
session-peer handoff watch --correlation-id PREPARED_UUID --watch-timeout 30 --interval-ms 1000 --json
```

使用本地所有者 POSIX 记录中已有的准备 UUID。状态查询仍为一次快照；观察运行 1..60 秒（默认 30），间隔 1000..5000 毫秒（默认 1000），仅接受 ASCII 整数，最多采样 61 次。观察仅在预算允许生成有效公开结果时输出初始快照，随后仅输出公开元数据/historyPhase 的变化；可能不输出任何快照。JSON 观察输出使用通用 schemaVersion 1 NDJSON 封装，其中 operation 为 watch，event 为 snapshot 或 end，快照嵌套原有 handoff 对象；status JSON 不变。到期完成的退出码 0 仅表示观察完成，并非 ACK 或等待成功；SIGINT 为 130，历史、输出故障为 1，无效参数为 2。历史缺失、损坏或 ledgerEpoch 改变会停止观察。 historyPhase 为 prepared、attempted、terminal、tombstone 或 quarantined；attempted 表示已持久保存的尝试屏障，不表示正在执行。

观察为只读操作，不创建意图、等待、接收确认回执，不写入记录、提交或唤醒。不增加主机、设备、Windows 路径或 Codex ACK。每帧上限为 16 KiB，总量为 256 KiB，并预留 2 KiB 用于结束帧。真实文件描述符标准输出使用一个专属、隔离的 Python 输出辅助进程；它仅接收有界的已序列化公开字节，不更改共享描述符标志，也不读取记录或原生数据。父进程将 IPC 纳入原始总预算，开始新的记录读取或验证阶段前也检查期限；总时间内预留 100 ms 用于最终输出和清理，因此采样可能提前结束。超时、SIGINT 或错误时终止并回收辅助进程，但不可中断的 OS 操作不具备严格实时保证。部分写入或无完成回复后禁止后续帧、结束帧；消费方必须拒绝被截断的最后一行 NDJSON。辅助进程完成仅表示 OS 写入完成，不证明接收者消费。快照并非无损事件流，本地 UTC 观察不证明 ACK 到达顺序。有关隐私、保留的提交/ACK/等待含义、只读收集器查询及现有隔离限制，参见 [handoff 运行时指南](handoff-runtime.md)。观察不启动原生消息进程或收集器。不公开载荷或权限摘要，公开 targetGeneration 保持既有约定。 只读记录在读取不可变快照字节后、解析和验证前释放共享锁。 中断后的最终输出和清理在剩余总预算内最多使用 100 ms。 整体成功需要完整的成功结束帧和退出码 0：该帧之后清理仍可能失败。非零退出表示整体失败，不表示 ACK 升级、丢弃独立有效的提交事实或允许重试。

<a id="可信本地-ssh-配置v13-候选尚未发布"></a>

### 可信本地 SSH 配置（v1.3.0）

在 Linux 和 macOS 上，显式指定 `--host` 的本地 CLI `list`、`send`、`doctor` 或 `update` 调用可以同时使用 `--ssh-config ABSOLUTE_PATH` 和 `--trust-ssh-config` 选择现有 OpenSSH 配置。两个标志缺一不可。以下为示例路径，支持用引号包裹的空格：

```bash
session-peer list --host worker --ssh-config '/home/alice/SSH Profiles/work.conf' --trust-ssh-config
session-peer doctor --host worker --ssh-config '/home/alice/SSH Profiles/work.conf' --trust-ssh-config --check-return-route
```

此选择赋予配置本地代码执行权限：即使在 `ssh -G` 用户查询或 `send --dry-run` 中，`Match exec` 也可能执行。操作者还必须信任 `Include` 文件、`ProxyCommand` 及其他外部依赖。验证不是配置沙箱，也不会递归验证这些依赖。不会编辑任何现有配置档案或配置文件。

路径必须是绝对路径，不得包含 `..` 路径段、控制字符或任何路径组件中的符号链接。所选文件必须是当前有效用户拥有的普通文件，硬链接数恰好为 1，大小不超过 64 KiB，且不得具有组或其他用户写权限以及 setuid/setgid/sticky 位。祖先目录须由 root 或当前有效用户拥有，且不得允许组或其他用户写入；root 拥有的 sticky 目录除外。Linux 拒绝扩展访问 ACL 和目录默认 ACL；macOS 拒绝 allow ACL 条目以及禁用所有权的卷。无法验证 ACL 或所有权时也会拒绝。这是保守检查，并非完整的有效权限解释器。

同一次 CLI 调用会在本地 `ssh -G` 查询、doctor、远程列表与版本检查、更新探测/安装/验证，以及 send/handoff SSH 调用中复用同一选择。每次启动 SSH 前都会重新验证文件身份、元数据、内容哈希及存储安全性。检测到变更时拒绝操作，不回退至默认配置。OpenSSH 打开原始路径；这不是不可变字节快照，验证与 OpenSSH 读取之间仍可能发生同一用户修改文件的竞态。

此模式强制 `StrictHostKeyChecking=yes`、`UpdateHostKeys=no`、`ForwardAgent=no`、`PermitLocalCommand=no` 和 `BatchMode=yes`，并禁用连接复用。现有显式主机密钥固定仍具有优先级。`--ssh-opt` 允许列表不变，其中的 `-F` 和 `ProxyCommand` 仍被禁止。所选本地路径不会传给远程命令、回复路由或公开 JSON。反向 doctor 使用远程机器自身的配置，绝不继承此路径。正向成功不能证明反向认证、消息消费或 ACK。

环境变量、MCP 请求、ReplyTo 地址和已存储预设不能选择此模式。Windows、`setup`、配对设备路由、预设组合、回复 URI 目标以及未指定 `--host` 的调用，会在读取配置或启动 SSH 前被拒绝。省略这对标志时保留现有默认 SSH 行为。

<a id="一次性配对链接v13候选"></a>

### 一次性配对链接（v1.3.0）

两端都需要 `pairing-offer-v1` 及现有Unix Python 3.11+ relay额外依赖。以下命令从 v1.3.0 起可用：

```sh
session-peer device rotation-status --state /private/client-state
session-peer device offer --state /private/device-state --peer-key CLIENT-CURRENT-64-HEX-KEY --direct PRIVATE-IP:3770 --show-link
session-peer device pair --state /private/client-state --link --route direct
session-peer device offer-status --state /private/device-state --offer-id OFFER-UUID
session-peer device offer-cancel --state /private/device-state --offer-id OFFER-UUID
```

创建时核对双方身份，只在所有者终端显示链接。`--link` 不接值；链接采用长度受限的不回显输入。客户端会要求输入经可信独立渠道获取的接收端当前密钥指纹，并在暂存信任信息或联网前核对是否匹配。无终端时拒绝，不改为回显或自动批准。不要把链接放进参数、浏览器历史、日志或Issue。设置向导提供链接/私密文件选项，现有文件命令仍受支持。取消只影响该提议的待定信任；已完成的配对须显式吊销。没有历史的过期链接会被拒绝，只有完全匹配的保存上下文才能核对已经完成的认证结果。配对不替代接收目标策略或原生审批。密钥轮换限制、有效期、频率限制、中断与威胁模型见[配对设备指南](paired-devices.md)。

<a id="updating"></a>
### 更新

在 macOS/Linux 上，可以隐藏指定稳定版本的自动运行时通知，或清除此设置：

```bash
session-peer update --dismiss-runtime-notice 1.3.1
session-peer update --clear-runtime-notice-dismissal
```

上述版本仅为示例，并非发行公告。这两个命令只离线修改本地设置，不检查、安装或批准发行版，不能与远程/SSH 选项或检查选项组合使用。只有规范化后完全匹配的版本才会隐藏；后续版本仍可能显示通知，清除后恢复通常行为。显式本地检查仍报告真实的最新版本及是否过时，通知设置作为独立信息提供。远程检查、技能通知和现有的全局关闭通知设置均不变。远程命令仍可能显示调用方 CLI 自身的缓存通知；此时只读取一次本地设置，而不是按目标分别读取。该设置不会隐藏远程版本或结果。

设置独立于更新缓存，保存到 `$XDG_CONFIG_HOME/session-peer/update-notices.json`；环境变量未设置或为空时使用 `~/.config/session-peer/update-notices.json`。目录和文件必须具有安全的所有权和私有权限。不安全的路径会被拒绝，不会自动修复或改用其他路径。无效的设置文件或采用未来版本模式的设置文件不会隐藏任何通知，两个命令也不会覆盖这些文件；请先检查专用设置文件。Windows 暂不支持按版本设置，但仍可使用普通更新、检查和全局关闭通知功能。

安全检查覆盖 POSIX 所有者和权限位，并非完整的 ACL（附加访问权限）审计或物理存储介质持久性认证。祖先路径中的符号链接和显式指定的相对配置路径会被有意拒绝，不会回退。文件系统必须支持基于目录的输入输出、文件锁和目录 fsync（同步）。检查并备份损坏的设置后，操作人员可手动删除该专用 JSON 文件（仅此文件），然后再次运行设置命令；可能仍有写入进程运行时，不要删除锁文件。系统不会自动修复。

对于通过包管理器安装的版本，请使用安装该命令的同一包管理器：

```bash
pipx upgrade session-peer
# or: uv tool upgrade session-peer
# or, in its virtual environment: python -m pip install --upgrade session-peer
```

对于这些安装，本地 `session-peer update` 会打印包管理器指引，而不会替换包管理的文件。`session-peer update --check` 检查最新的稳定 GitHub Release，刷新共享缓存并报告确切的升级命令，但仍不会替换这些文件。

对于独立程序：

```bash
session-peer update --check                       # check the latest GitHub release
session-peer update                               # update the local program
session-peer update --host web-01 --check         # inspect the remote standalone copy
session-peer update --host web-01                 # push this program if versions differ
```

远程更新是与**本地程序的版本**进行比较，而非最新的 GitHub Release。仅在远程副本不存在或更旧时推送，若远程版本较新则保持不变。在分发之前，请先检查并更新本地程序。远程副本不会从 GitHub 获取更新。远程版本探测仅检查 `~/.local/share/session-peer/session_peer.py`，不检查 pip/pipx/uv 安装；远程更新会安装该独立路径及其 CLI 链接。对于通过包管理器安装的远程 CLI，请改用该主机上自带的管理器进行升级。

无论是本地还是远程的 `update` 都不会刷新 Claude 技能。从所需发布版本的检出目录重新运行 `install.sh` 可同时刷新独立程序和技能。本地的 `session-peer update --check` 和 `session-peer update` 也会填充自动通知所使用的相同缓存。

### Orca 管理的 Claude 配置档案

在 macOS 上，未指定 `CLAUDE_CONFIG_DIR` 和 `ANTHROPIC_CONFIG_DIR` 时，搜索包含
`~/.claude/sessions` 和同一用户拥有的已知 Orca 目录
`~/Library/Application Support/orca/claude-profiles/*/home/sessions`。
显式指定目录时保留原有优先级和范围，不扩展到其他档案。只检查一个档案可用
`CLAUDE_CONFIG_DIR="/path/to/profile/home" session-peer list --agent claude --json`。
安装路径不变。

所有平台的默认及显式注册目录搜索合计最多 4,096 项，每个注册文件最多 1 MiB。
只有额外的 Orca 档案枚举为 macOS 专用，最多 128 个直接子项。自动搜索的档案目录
拒绝符号链接、重解析点及其他用户所有权。搜索和 doctor 不读取凭据、收件箱密钥或对话记录。
同一实际注册目录的别名只搜索一次。不同记录声称同一存活 PID 或收件箱时，
即使公开元数据相同也视为冲突。

部分错误时保留正常列表，但**任何搜索错误（包括存活会话冲突）都会拒绝所有目标选择，
即使目标是无关的正常 PID**。此规则适用于 dry-run、发送和 handoff。
显式目录可隔离其他档案的错误，但不能修复所选目录内部的冲突或搜索限制。
保留原有单目录对无效记录的处理方式。核对所选记录和端点证据时不会重新搜索其他档案。
保留普通 Unix 套接字别名支持及其既有可选代际检查限制；代际令牌不是发送权限或 ACK。
这些检查不验证模型身份，不消除所有文件系统竞争，也不证明收件。
不会自动搜索其他 Orca 布局或任意配置目录。

### 环境变量

| 变量 | 作用 |
| :-- | :-- |
| `SESSION_PEER_REPLY_HOST` | 覆盖所通告的回复主机：`--reply-to` → `SESSION_PEER_REPLY_HOST` → `CC_PEER_REPLY_HOST` → 自动检测的 Tailscale MagicDNS 名称或 IP。要生成回复行，仍需要可检测到的 Claude 或 Codex 发送者会话。 |
| `CC_PEER_REPLY_HOST` | 遗留回退选项；对于新配置，建议优先使用 `SESSION_PEER_REPLY_HOST`。 |
| `CLAUDE_CONFIG_DIR` | Claude Code 保存其配置的目录（默认为 `~/.claude`）。`session-peer list` 会遵循此目录以进行会话发现，`install.sh` 也会遵循此目录以放置技能。 |
| `ANTHROPIC_CONFIG_DIR` | 当 `CLAUDE_CONFIG_DIR` 未设置时的回退项。 |
| `CODEX_HOME` | Codex 发现/队列目录（默认为 `~/.codex`）；可由 `--codex-home` 覆盖。 |
| `SESSION_PEER_CODEX_HOMES` | 在隐式发送/预检运行之前，用于检查重复线程 UUID 和稳定活跃写入者的额外目标目录。由绝对路径（或 `~/…`）组成的 JSON 数组，不是 shell 命令或以路径分隔符分隔的列表。它不会合并列表；明确的活跃写入者可能会更改隐式发送目录。 |
| `SESSION_PEER_NO_UPDATE_NOTICE` | 设置为 `1`、`true`、`yes` 或 `on` 以禁用自动缓存更新通知和后台刷新。每个命令的等效标志为 `--no-update-notice`。显式的 `session-peer update --check` 仍会进行检查。 |
| `XDG_CACHE_HOME` | 更新缓存的基础目录；否则使用 `~/.cache/session-peer/update.json`。 |

使用 `--host` 时，发现过程使用目标端环境；本地环境变量不会自动转发。`--codex-home` 和 `--codex-bin` 显式选择该目标端上的路径。

## Codex 会话

Codex 发现使用只读 SQLite 连接读取 `state_5.sqlite`。此内部模式是实验性的，已在 macOS 上的 Codex CLI 0.154.0 上进行测试；跨平台测试夹具并不代表在所有操作系统上都进行了实时 Codex 验证。已保存的会话不一定处于活跃状态。`--all` 包含已归档的线程。

`--codex-home` 覆盖目标端的 `CODEX_HOME`（默认为 `~/.codex`）。`--codex-bin` 覆盖用于发送的 `codex` PATH 查找。在 SSH 上，这些是远程路径。发送需要具备 `queue` 命令的 Codex 可执行文件以及该目录下相应的已保存线程/rollout；仅凭列表并不能证明队列可以接受它。

### SQLite 存储边界

独立的 `list` 只查询元数据，不执行 Codex 或查询其版本；指定 `--codex-bin` 也不表示已确认发现流程所用的版本。因此，macOS 会在打开候选 SQLite DB 之前保守检查普通设置和强制设置。这能阻止旧版加载器下误读默认目录中的旧 DB，但也可能拒绝新版加载器实际忽略普通设置的正常环境。拒绝会作为错误返回，不会变成成功的空列表，也不会切换到其他 DB；其他代理的正常结果仍与发现不完整错误一同保留。诊断会说明存储配置存在歧义，并请操作人员核查已知配置层，包括有效的 `com.openai.codex` 配置、要求以及预期目录和存储布局。只更改 `--codex-home` 无法消除全局设置歧义。不要为消除错误而自动删除设置、管理配置或 DB。即使 native 加载器确实忽略该值，这种配置的发现流程仍保守视为不支持；准确的版本感知发现另作改进。send dry-run 内部发现复用已选择的发送策略，不新增版本查询。

发送及其内部 dry-run 检查所用的 macOS 设置检查策略取决于选定的 native 可执行文件。已审查的 Codex 0.162.1 仅读取强制设置，而 Codex [0.154.0](https://github.com/openai/codex/blob/6b9826e3aa83b1a5947db50f4332cb9c65f1b340/codex-rs/config/src/loader/macos.rs) 通过 `CFPreferencesCopyAppValue` 也读取普通设置。macOS 上的普通队列发送和 dry-run 会在选定目录和工作目录中运行一次 `--version` 子进程：查询限3秒，清理限2秒，标准输出限1 MiB，诊断输出限64 KiB。不回显输出内容；版本格式错误、不可获取或尚未审查时，保守检查普通设置，而非仅因版本而拒绝。无法确定清理完成时在提交队列前拒绝，中断在尝试限时清理后传播。仅精确匹配 `codex-cli 0.162.1` 时才只检查强制设置，不假定后续版本相同。handoff 重用现有版本查询和原始期限，并将所选策略保留到提交阶段。受支持的0.154.0 wake 路径即使仅向活动 writer 提交队列，也检查普通设置。在预留额度和启动子进程的边界再次检查存储和自定义标记。macOS 以外不新增版本查询，不缓存结果，也不扩大 wake 支持范围。已确认队列提交之后发生拒绝时保留已提交事实且不重发。这些是源码检查和模拟回归测试，并非新的 native 设置或 MDM 实测。

自行启动的队列和 wake 子进程使用严格解析后确实存在的物理工作目录，包括解析所有上级路径中的别名。项目搜索、子进程 `cwd`、POSIX `PWD` 和 wake 的 `thread/resume.cwd` 使用该目录。已保存的 consumer 目录仍存在时，使用相同的标记边界和自定义标记回退规则检查物理路径以及不同的逻辑路径，因此可能保守拒绝别名配置。consumer 目录已不存在时，仍保持没有配置层可检查的现有处理。这不证明运行中 writer 的启动配置，检查后别名或配置仍可能变化。 结果中的 `wake.cwd` 也采用该物理路径，因此可能不同于保存的别名。

native 加载器的层级列表注释提到 `<cwd>/config.toml`，但固定版本的[项目层构建代码](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/config/src/loader/mod.rs#L1652)实际加载 `.codex/config.toml`。本检查遵循实现，而非过时注释。Windows Known Folder 查询成功后，如果返回路径无效或超出长度上限，将拒绝而不是静默改用其他目录。

wake 在预留预算前检查已知存储设置，但如果预留后配置或写入进程证据发生变化，后续复查仍可能拒绝。转换后的 native 目录路径保持继承的 cwd，且不检查 Windows 消费端目录。

2026-10-09 的源代码调查核对了 native Codex [0.154.0](https://github.com/openai/codex/blob/6b9826e3aa83b1a5947db50f4332cb9c65f1b340/codex-rs/core/src/config/mod.rs) 和 [0.159.0](https://github.com/openai/codex/blob/687a119f0fcaace47e1f1abcc77cec6c813fd6da/codex-rs/core/src/config/mod.rs)。两版都依次从已配置的 `sqlite_home`、非空的 `CODEX_SQLITE_HOME`、`CODEX_HOME` 选择 SQLite 存储。环境变量中的相对路径以 native 解析后的工作目录为基准。[管理员要求](https://github.com/openai/codex/blob/687a119f0fcaace47e1f1abcc77cec6c813fd6da/codex-rs/core/src/config/requirements.rs) 可以替换存储设置，包括命令行覆盖。[native 队列路径](https://github.com/openai/codex/blob/687a119f0fcaace47e1f1abcc77cec6c813fd6da/codex-rs/tui/src/session_queue_commands.rs) 可能复用正在运行的共享服务器，因此新客户端的环境不能证明服务器使用的存储。这些是源码调查结果，并非新的实际投递或平台验证。

2026-10-15 对 native Codex [0.162.1](https://github.com/openai/codex/tree/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs) 的调查发现，存储优先级依次为管理员要求、合并后的配置层、`CODEX_SQLITE_HOME`、`CODEX_HOME`。可以设置 `sqlite_home` 的配置层包括系统文件、macOS 托管配置描述文件、用户的 `config.toml`、通过 `--profile` 选择的配置档文件，以及 native 进程工作目录的项目层（从工作目录到最近的默认 `.git` 根目录之间的 `.codex/config.toml`；未找到根目录时只检查工作目录，仅对受信任项目启用）。旧版 `[profiles.*]` 表没有存储键。如果目录中的 `app-server-control/app-server-control.sock` 上有接受连接的 app-server 守护进程在运行，`codex queue` 会通过该守护进程提交，否则通过内嵌服务器提交。除非通过 `--no-daemon` 等方式排除，native TUI 默认会自动启动此类守护进程。守护进程的 QueueStore 保留启动时选择的数据库，而 `config/read` 会重新读取当前磁盘上的配置层；`initialize` 会报告目录和平台，但已审查的 `initialize`、`config/read` 和队列 API 都没有证明启动时 SQLite 身份的稳定约定。线程 UUID 一致或连接到同一服务器并不代表存储相同（复制的数据库也可能包含相同的 UUID），队列 API 也没有预期存储或进程代次前置条件。消费队列消息的进程会轮询其自身存储中的队列。这些是源码调查结果，并非实际投递或平台验证。

如果继承的 `CODEX_SQLITE_HOME` 非空，或任何被检查目录的配置中存在根级 `sqlite_home`，session-peer 会在发现、预检或队列提交之前拒绝。即使配置路径等于所选目录也会拒绝，包括带引号或转义的根级键以及根级点分键和表。未选中的嵌套键不被视为根级存储设置。空环境变量覆盖会从 native 子进程环境中移除；POSIX 区分环境变量名称的大小写，Windows 不区分。现有的 native 目录路径转换保持不变，不新增迁移存储位置的支持。此外，如果系统配置和要求文件（`/etc/codex/config.toml`、`/etc/codex/managed_config.toml`、`/etc/codex/requirements.toml`，Windows 上为 Known Folder API 返回的 ProgramData 目录下的 `OpenAI\Codex\config.toml` 和 `requirements.toml`）或 macOS 托管配置值中存在根级 `sqlite_home`，无论项目是否受信任都会拒绝。队列提交会在被检查的目录中启动 native 进程，因此调用方所在目录不会增加项目层。预检在不启动队列或 app-server 子进程（wake 和 macOS 普通队列的预检仍可能运行 native 版本检查进程）的情况下检查相同的执行计划（目录、子进程工作目录、环境、已知配置层和消费目录），实际发送则在产生效果之前再次检查；两者都无法消除 native Codex 读取配置之前的时间差，因此预检通过并不保证之后发送时存储一致。根据用户策略，无论守护进程控制套接字是活动的还是遗留的，都不会成为拒绝原因，session-peer 也不会尝试连接；守护进程与内嵌服务器的选择仍由 native Codex 决定，且不声称已验证实际使用的存储。除转换后的 native 目录路径外，预检、队列提交和 wake 还会检查已保存线程目录的项目层，消费消息的写入进程或 wake 服务器通常从该目录启动；线程元数据无法读取或格式错误时会拒绝。wake 会在预留单目标预算之前执行这些存储检查。拒绝原因包括 `sqlite_environment_override`、`sqlite_home_configuration`、`sqlite_home_system_configuration`、`sqlite_home_managed_configuration`、`sqlite_home_project_configuration`、`consumer_directory_unverifiable`、`storage_config_unreadable` 和 `storage_config_unverifiable`。

被检查的 TOML 文件必须是不超过 1 MiB 的 UTF-8 常规文件，不能是符号链接。Windows 系统目录通过 `SHGetKnownFolderPath(FOLDERID_ProgramData)` 获取；API 失败时与 native Codex 一样使用固定的 `C:\ProgramData`，不使用 `ProgramData` 环境变量。macOS 通过 CoreFoundation 同步 Codex 配置域并释放所拥有的值。强制设置专用策略在复制后再次检查强制状态并忽略普通用户设置；按版本选择的保守策略也读取普通值，如上所述。选定的 base64 字符串最多为 2 MiB，解码后的 UTF-8 TOML 最多为 1 MiB。同步、类型、解码或大小错误均拒绝；TOML 文件或配置值不存在时允许继续。默认项目搜索在最近的非目录 `.git` 条目（仅检查 metadata）或含有 `HEAD` 的 .git 目录处停止；保守拒绝符号链接标记；没有根目录时只检查工作目录。`<cwd>/config.toml` 不是项目配置层。已知配置中存在根级 `project_root_markers` 覆盖时，保守检查所有上级目录，而不声称精确解释了自定义标记。API 已通过模拟测试验证；实际重新定位的 Windows Known Folder 和强制 MDM 配置描述文件尚未测试。无法读取、发生变化、超出大小限制或键语法无法分类的文件会被拒绝，且不会输出其内容。不依赖外部库的键分类器支持 Python 3.9，但不是完整的 TOML 或模式验证器；其他值仍由 native Codex 验证。队列和 wake 会在启动子进程前重新检查该边界。拒绝结果包含 `status=refused`、`submitted=false` 和 `retryAllowed=false`；正常的既有输出及写入进程所有权检查保持不变。SSH 在目标端检查，而不是检查发送端的环境。

转换后的 native 目录（WSL relay 接收端向 native Windows Codex 提交队列）保持现有提交约定，但不支持存储验证：此 POSIX 进程无法检查 Windows 侧的目录写法、大小写规则、环境以及系统、托管和项目层。今后可以由严格模式在产生效果前拒绝此类路径，但目前未实现。

这只是有限的防护增强，不能证明所有配置下的 native 存储一致。不检查的内容包括：软件包默认配置、企业云配置包、正在运行的共享守护进程启动时的存储、已在运行的写入进程的 `--profile` 选择、`-c` 覆盖和环境变量、在已保存线程目录以外启动或其目录已不存在的写入进程，以及转换后的 native 目录在 Windows 侧的系统、托管和项目层。最后一次检查后配置仍可能变化。不要仅凭检查成功推断存储一致。[#268](https://github.com/abruption/session-peer/issues/268) 保持开放，等待此约定的 native 平台验证。伪子进程测试只说明拒绝和环境处理，不能证明实际误投递、安全利用或新的 native 兼容性。wake 的版本支持范围保持不变。

### Orca 与多个 Codex 目录

由 Orca 启动的会话可以使用按账户划分的目录，而单独的终端或 SSH 命令则使用 `~/.codex`。同一个 UUID 可能同时存在于两者之中。向其中一个副本成功提交队列并不能证明目标会话正在使用该目录。

显式的目标目录仍然是最可靠的选择。例如，将 `<account-id>` 和 `<full-thread-uuid>` 替换为预期的账户和线程：

```bash
session-peer list --host mac --agent codex \
  --codex-home '~/Library/Application Support/orca/codex-accounts/<account-id>/home' --json
session-peer send --host mac --to 'codex:<full-thread-uuid>' \
  --codex-home '~/Library/Application Support/orca/codex-accounts/<account-id>/home' \
  --dry-run --json "message"
```

本地使用时请省略 `--host mac`。仅在准备提交时才移除 `--dry-run`。给 `~` 加上引号可使其在目标端进行展开；绝对远程路径同样有效。当前版本将 `--codex-home` 视为目标约束，同时仍会验证所有匹配已知目录的写入者证据。旧版本也接受显式目录语法，但不提供这项安全保证。

重复目录拒绝基线在 v0.6.1 中发布。下文描述的活跃写入者选择、重新验证以及详细的 `codexHomeResolution` 证据在 v0.6.2 中提供；当同一个线程 UUID 存在于多个已知目录中时，v0.6.1 需要显式指定 `--codex-home`。

在未指定 `--codex-home` 的情况下，选择机制仍优先使用目标端的 `CODEX_HOME`，其次是 `~/.codex`。在发送或预检运行之前，歧义防护机制会检查一个有界的清单：

- 所选目录，以及在其状态数据库存在时的默认 `~/.codex`。
- 仅在 macOS 上，直接位于 `~/Library/Application Support/orca/codex-accounts/*/home` 下的现有状态数据库。
- 来自目标端 `SESSION_PEER_CODEX_HOMES` 的额外目录，例如：

```bash
export SESSION_PEER_CODEX_HOMES='["/srv/codex/account-a", "/srv/codex/account-b"]'
```

请在目标命令的环境中进行配置；本地 export 的变量不会被 `--host` 转发。在 Windows 上，使用符合 JSON 要求的带反斜杠转义的绝对 Windows 路径。允许配置空数组；对于隐式发送，格式错误的配置会引发错误。

对于每次发送和预检运行，session-peer 都会查找保存该 UUID 的所有已知目录，并检查每个目录中确切的 `thread-writer-locks/<uuid>.lock`。单个候选目录和显式 `--codex-home` 也包括在内。它会独立探测内核协作式文件锁（advisory lock），并通过两次稳定的 `lsof` 观察来关联打开该文件的进程。隐式发送会选择唯一具有稳定同用户 Codex 写入者的目录。显式目录必须与该写入者一致；如果另一个目录拥有唯一的活跃写入者，命令将返回结构化冲突，且绝不会暗中更换目录。在队列提交前会再次检查所选 PID、进程启动时间以及持有的锁。空闲或过期的锁不会仅仅因为文件存在而胜出。

未知证据、多个活跃写入者、缺少 `lsof`、权限失败、PID/启动时间/inode 变化以及冲突证据都会在排队前以安全方式失败（fail-closed）。已归档的保存副本仍然计算在内。无法读取或不兼容的已知数据库以及缺失的已配置数据库也会阻止提交。如果所有保存副本都处于非活动状态，要有意为未来 resume 排队，必须同时使用显式 `--codex-home` 和 `--allow-inactive-codex-home`；`--wake` 已被视为显式激活 opt-in。没有显式目录时仅使用 inactive 标志会被拒绝。解析后的符号链接别名和重复路径视为同一个目录。

除非 `--codex-home` 精确选择一个目录，否则 `list` 会汇总已知目录。不存在常规的文件系统扫描或进程环境检查，且进程参数不会公开。活动检查在目标机器上运行，包括通过 SSH。缺少 POSIX `flock` 或 `lsof` 的平台无法建立活跃写入者所有权，并会在需要该证据时以安全方式失败。未配置/自定义的布局以及在检查后创建的副本仍可能被遗漏。使用 `session-peer doctor` 可在不提交的情况下检查所选目录、有界候选列表、可执行文件以及受支持的状态数据库模式。

### 提交与 JSON 结果

提交使用 `codex queue`，绝不直接写入数据库。`queued` 意味着 CLI 接受了提交，并不意味着轮次已消费或已确认。session-peer 不会唤醒或恢复会话。队列数据库写入和 Claude 套接字连接可能需要调用者执行环境的批准；该工具不会更改沙盒或入站策略。队列超时（30 秒）具有未知的提交结果：重试前请先检查目标端。这不是等待回复的超时，且 session-peer 不会自动重试。

Codex 消息限制为 32 KiB 的 UTF-8 文本（包括发送者/回复头），这是 session-peer 的可移植性策略，而非实测的 Codex 服务器限制。NUL 字符不能作为 CLI 参数传递。`--dry-run` 会在不进入队列的情况下验证可执行文件和已保存的目标，但不能保证后续提交一定会成功。

本地 Codex 列表 JSON 使用通用响应信封，并在 `discovery.codex.homes` 中包含 `sessions`、`version` 以及针对各个目录的诊断信息。每个会话条目包含 `agent`、`id`、`name`（第一行，最多 120 个字符）、`cwd`、`updatedAt`（Unix 秒）、`archived`、规范的 `codexHome` 和 `stateDb`。顶层 `codexHome` 仅在单个候选目录且无清单错误时保留。每个成功的远程结果包含相同的字段，以及针对已安装独立副本的可选 `remoteVersion`。单个远程主机会返回一个对象；重复指定主机则返回一个数组。

已安装版本探测属于补充信息：探测失败时保留发现结果及主操作的退出状态。此时省略 `remoteVersion`，并包含 `remoteVersionProbe: {status: "unknown", reason: ...}`，原因仅限于 `timeout`、`transport_failed`、`authentication_failed`、`host_key_failed`、`invalid_response` 或 `probe_failed`，不包含原始探测诊断。人类可读输出会显示版本未知提示。已确认未安装的远程仍省略这两个版本字段。远程更新的版本验证仍为必需步骤。

在通用信封内，Codex 发送 JSON 包含 `target: {agent, id}`、`status: queued`（或预检运行下的 `validated`）、`chars`、`dryRun` 以及可选的 `queueId`。它还包括：

- `codexHome`：解析后的绝对目标目录，而非发送端的推测。
- `codexHomeResolution`：带模式版本的 `status`、`selected`、`reason` 和有界候选证据。状态为 `explicit`、`selected`、`ambiguous` 或 `unknown`；候选者公开已保存线程、写入者锁、稳定所有者 PID 和进程启动时间的事实信息，而不包含进程参数或环境变量值。
- `submitted`：仅在成功完成队列 CLI 执行后为 `true`，预检运行为 `false`。
- `consumptionConfirmed`：始终为 `false`；无论是入队还是验证都不能证明已被消费。

错误会将通用信封的 `ok` 设置为 `false`，添加 `error`，并在目录证据导致失败时包含 `codexHomeResolution`。超时具有未知的提交结果；错误发生时缺少 `submitted` 绝不能被解释为没有任何内容入队的证据。列表结果不描述提交，且没有提交/消费字段。

本地 Codex 队列超时或未收到可信完整响应的 SSH 发送会公开 `status: unknown`、`reason: outcome_unknown` 和 `retryAllowed: false`。SSH 退出码 255 或 137、缺失或格式错误的 stdout，以及认证、主机密钥或解释器诊断本身都不能证明没有提交。即使 SSH 随后失败或超时，带有版本的完整响应仍保留成功、拒绝和原生提交事实；诊断 stderr 中无效的 UTF-8 不会使有效的协议 stdout 失效。执行前失败和已完成的拒绝保留现有字段。不会自动重试或尝试回退，结果未知时绝不添加 `submitted: false`。缺少重试元数据并不代表允许重新发送。

没有模式的旧版发送对象仍可在普通退出码 0/1/2 下接受，但 `ok` 必须为布尔值，且如果存在 `command` 字段，其值必须为 `send`。发生异常退出或关闭阶段超时时，这些对象不能证明操作已完成。

对于每个命令，单个远程主机会返回扁平对象，多个主机会返回数组。当存在 `CODEX_THREAD_ID`（或兼容性回退项 `CODEX_SESSION_ID`）时，消息信封和回复命令会标识发起的 Codex 线程。

### 诊断与回复观察

`doctor` 在拥有会话的机器上执行只读检查。它报告 Claude 配置的会话目录和收件箱可用性，Codex 的可执行文件和有界目录/状态数据库候选，不支持的数据库模式，并将权限或未知失败报告为不同的代码。它不会连接到收件箱、写入队列、扫描任意目录或更改代理/SSH 设置。

v1.4.0 源码 (#358)：`doctor --agent NAME` 将检查和声明的代理功能限制为所选的已注册代理，包括通过 SSH 运行时，并跳过共享的已安装技能清单检查。`doctor --agent codex --selected-home-only --codex-home /absolute/home` 仅检查所选 Codex 主目录，跳过其他主目录的清单。这些选项不启用反向路由检查。省略时，现有的全代理和有界多主目录诊断行为保持不变。

MCP 包装层仅支持以下检查及执行效果：

| 模式 / 代理 | 检查的事实 | 进程 / 连接效果 |
| --- | --- | --- |
| 元数据 | 策略与适配器声明 | 无 |
| 主动 Claude | 注册记录、进程身份元数据和文件系统中的收件箱存在情况 | 不连接收件箱 |
| 主动 Codex | 可执行文件是否存在、所选主目录的只读 SQLite 查询和有界 writer 扫描 | 不执行原生 Codex，也不查询版本 |
| 主动 Antigravity | 已注册桥接的元数据 | 不调用桥接或原生 RPC |
| 主动 SSH | 获得显式探测权限后，仅检查配置的正向路由 | SSH 配置可能执行命令；不反向探测，也不自动连接回回复主机 |

允许的代码示例包括 `sessions_dir_missing`、`inbox_present`、`codex_executable_missing`、`state_db_readable`、`unsaved_writer_check_unavailable` 和 `adapter_failed`。结果仅涉及获准的代理，每个代理最多 32 项检查；这些代码仅描述上表的有界范围。

`ok` 表示收集和格式的完整性，而非可用性。完整的 `missing_home` 结果也可能返回 `ok=true`，应另行查看每个代理的状态。主动结果中的 `diagnosticEvidence` 为 `point_in_time_only`，元数据模式中则为 `not_collected`。由于不检查特定目标的就绪情况，`readiness` 保持 `not_checked`。`state_db_readable` 检查通过仅表示只读数据库查询成功，不证明有效存储，也不保证回复路由可用。

`tcpAccept`、`tls` 和 `peerAuthentication` 阶段保持 `not_checked`。这里的 `peerAuthentication` 指配对设备身份验证，与正向 SSH 身份验证不同。`sshFailure` 仅报告经过脱敏的正向 SSH 失败类别，例如 `authentication_failed` 或 `host_key_failed`。不会新增 TCP、TLS、配对设备或回复主机探测。

反向 SSH 仅在指定 `--check-return-route` 时进行检查。目标端会运行一个固定的 `ssh ... true` 探测，且禁用了提示、密码身份验证、主机密钥注册和配置更改。正向 SSH 成功绝不能作为反向路径可用的证据。当自动 Tailscale 检测无法识别来源时，请使用 `--reply-to USER@HOST`。JSON 详情和状态值记录在 [docs/diagnostics.md](diagnostics.md) 中。

这里特意没有提供通用的 `--wait`。Claude Code 具有原生的同机器 `notify_when_idle` 机制，但这并不涵盖远程会话、子代理或 Codex，且套接字/队列提交成功并非确认。因此 session-peer 报告 `capabilities.replyObservation.status: unsupported`，而不是去跟踪可变的对话记录并冒误匹配的风险。当关注完成情况时，请要求目标向提供的 `Reply-To` 地址发送显式回复。可选唤醒功能仍在 [#46](https://github.com/abruption/session-peer/issues/46) 中跟进。

<a id="moving-from-cc-peer"></a>
## 从 cc-peer 迁移

仓库重命名和软件包过渡已经完成：[session-peer 0.6.0](https://pypi.org/project/session-peer/0.6.0/) 已发布，[cc-peer 0.5.1](https://pypi.org/project/cc-peer/0.5.1/) 是最终的仅支持 Claude 的兼容性版本。**旧的 PyPI cc-peer 项目已归档；GitHub session-peer 仓库仍保持活跃。** 现有的遗留分发包仍可下载，未因迁移而撤回（yank）。参见已完成的[过渡议题 #48](https://github.com/abruption/session-peer/issues/48)。

使用 `pipx install session-peer`、`uv tool install session-peer` 或[独立安装程序](#installsh)显式安装新产品。不会安装 `cc-peer` 命令别名。两款产品可以共存。在检查工作流之后，请使用安装旧软件包的同一包管理器将其移除，例如 `pipx uninstall cc-peer`。对于脚本安装，请使用固定 cc-peer v0.5.1 标签中的 `install.sh --uninstall`；运行前请检查其路径并备份本地自定义设置。新的卸载操作仅移除 session-peer 文件。

更新脚本和代理说明以调用 `session-peer`，并使用新的独立程序路径 `~/.local/share/session-peer/session_peer.py`，而非旧的 `~/.claude/skills/cc-peer/cc_peer.py`。新的 Claude 技能单独存放于 `~/.claude/skills/session-peer/`。Claude/Codex 配置、会话数据和旧安装不会自动迁移或移除。在方便时，将 `CC_PEER_REPLY_HOST` 替换为 `SESSION_PEER_REPLY_HOST`；旧变量仍保留作为回退项。

最终的 cc-peer 版本并不是持续提供功能或安全维护的承诺。冻结的根目录 `cc_peer.py` 保留在标签中以用于旧的自动更新 URL，但已从新的 wheel 和 sdist 中排除。其本地更新命令会引导用户来到此处，而不是安装其他产品。

## Claude Code 会话

### 优先使用官方功能

对于 Claude 到 Claude 的工作流，请首先考虑 Claude Code 内置的[跨会话消息传递](https://code.claude.com/docs/en/cross-session-messaging)和[远程控制](https://code.claude.com/docs/en/remote-control)。当该工作流不可用或不适用时，session-peer 提供了基于 shell 的本地/SSH 途径，并为 Claude 和 Codex 目标提供了统一的 CLI。本节中针对 Claude 的指导说明并非 Codex 队列的前提条件。

### 收件箱传输工作原理

Claude Code 的[会话收件箱套接字](https://code.claude.com/docs/en/cross-session-messaging#the-sessions-inbox-socket)接收一个 JSON 行：

```json
{"type":"user","message":{"role":"user","content":"your message"}}
```

session-peer 在拥有该收件箱的机器上发起连接。对于 SSH 发送，它将其源码通过管道传送到远程的 `python3 -` 并在那里建立连接，而不是转发 Unix 套接字。原生 Windows 目标则改用命名管道以及来自会话 `.key` 文件的认证行。

会话记录通常存放于 `~/.claude/sessions/<pid>.json`，并在 `messagingSocketPath` 中包含套接字路径。切勿盲目猜测 `/tmp/cc-socks/`：先前的测试发现该布局与 `/run/user/1001/cc-socks/` 同时存在。没有绑定收件箱的活跃 PID 将被视为不可达。记录模式是内部接口且可能会发生变动；使用 `session-peer list --all` 可检查陈旧或没有收件箱的记录。记录或套接字的存在并不能保证调用者拥有向其写入的权限。

### 接收端决定后续操作

**“已投递”不等于“已送达”。** 写入套接字成功；Claude 是否会读取该消息取决于该会话的[入站控制](https://code.claude.com/docs/en/cross-session-messaging#control-inbound-messages)。

消息可能会被暂扣以等待批准，或者被拒绝。在先前的验证中，处于 bypass 模式的接收者会暂扣由脚本发起的消息，直到获得批准。切勿从成功的套接字写入推断消息已被接收，也不要为了让测试通过而更改权限模式。

如果您特意希望某个工作进程在无人值守的情况下接收传入消息，请显式配置该接收端：

```json
{ "crossSessionInbound": "accept" }
```

如果这是针对单个工作进程的设置，请使用项目设置或 `--settings` 来限定其范围；用户设置也会影响该操作系统用户的其他会话。接受消息可能会开启接收轮次并消耗额度。session-peer 绝不会代您应用此设置，且接收端自身的工具权限仍然适用。

### 为什么不使用 `tmux send-keys`？

终端击键可能会落入正在运行的子进程或权限提示中，而不是预期的聊天输入中。相反，session-peer 使用代理的收件箱/队列边界。Claude 将收件箱消息视为对等文本，受其[接收会话规则](https://code.claude.com/docs/en/cross-session-messaging#how-a-session-treats-an-incoming-message)约束，而不是将其视作用户键入的批准。

## 限制

- **发送者身份是尽力而为的。** 当在可检测到的 Claude 或 Codex 会话中运行时，session-peer 会添加带有代理修饰的文本 `From:` 头。在该上下文之外，它可能会省略该头。这并非经过身份验证的身份协议；环境变量和会话注册表只是本地提示。
- **通告的回复需要一条可用的返回路径。** 当能够确定代理发送者和回复主机时，`Reply-To` 和兼容性的 `Reply:` 行会描述一条返回路由。正向 SSH 成功并不能证明反向 SSH 访问可行；请使用可选的 doctor 检查。该地址不授予任何访问权限，且 session-peer 不会关联或等待回复。
- **Tailscale 状态是本地路由提示。** SSH 选项和配置中指定的目的地优先。仅自动路由会使用映射中的在线状态和名称匹配检查。
- **无法跨跳板机（bastion）进行发现。** `--host` 是单次 SSH 跳跃；请通过 SSH 配置的 `ProxyJump` 自行进行链式跳转。
- **目标端用户和执行权限至关重要。** Claude 收件箱和 Codex 状态/队列归目标账户所有。请使用正确的账户和主目录。`known_hosts` 条目不存储该账户。调用者的沙盒可能仍会拒绝访问；session-peer 不会绕过任何一个代理的权限或配额。
- **`--host` 和 `--ssh-opt` 授予的是 SSH 访问权，而不仅是消息传送权。** 目标必须是没有空白或 shell 语法的单个主机别名或地址。在包括配置查询的任何 `ssh` 调用之前，都会检查选项允许列表。允许的标志为 `-4`、`-6`、`-p`、`-l`、`-i`、`-J`（值可分开或连接），以及 `-oKEY=value` 或 `-o` 后跟 `KEY=value`。允许的键为 Port、User、IdentityFile、HostName、HostKeyAlias、ConnectTimeout、BatchMode、ServerAliveInterval、ServerAliveCountMax、StrictHostKeyChecking、ProxyJump 和 IdentitiesOnly。其他选项，包括替代配置文件、控制套接字、provider 和命令 hook，均被拒绝。现有用户和系统 SSH 配置仍被视为可信，其本身可能执行命令；此过滤器并非这些配置的沙箱。消息正文和会话名称均经过 shell 引用处理。 显式 `StrictHostKeyChecking` 仅允许 `yes`、`ask` 或 `accept-new`，拒绝 `no` 和 `off`。也不允许更改 `UserKnownHostsFile` 输出路径。更严格的语法拒绝 SSH URI 跳转目标、含加号的用户名及空格分隔的选项赋值；请使用主机形式的跳转目标和等号赋值。
- **Windows 支持。** 支持 Claude 的命名管道传输。`install.sh` 以及独立的远程安装程序/更新程序使用 POSIX shell；在原生 Windows 上请使用 Python 包管理器。实时的 Codex 验证仍仅限 macOS；Codex 目录、Reply-To、doctor 和 JSON 测试夹具在 Windows CI 中运行。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

默认测试套件不需要活跃的代理、SSH 服务器或网络。它包含遗留兼容性测试、共享 CLI 辅助函数、基于测试夹具的 Codex 发现和队列子进程测试，以及隔离的独立安装/共存检查。Codex 覆盖范围包括 argv/有效负载处理、目标目录选择、真实协作式文件锁探测、稳定所有者证据、不分发消息的预检运行、失败/超时语义以及远程选项转发。多目录夹具复现了跨默认目录和 Orca/已配置目录的重复 UUID、唯一/多个/变动的写入者证据、安全失败的清单错误、显式选择、别名去重、单目录兼容性以及结构化的目录/提交元数据。它们绝不会根据保存的行推断活跃写入者，也不会向真实会话提交消息。更新通知覆盖范围检查了新鲜度和过期性、严格的稳定版本、原子私有写入、单飞（single-flight）后台刷新、退出行为、包管理器指引、多主机作用域以及故障隔离。

CI 在 Ubuntu/macOS 上配合 Python 3.9 和 3.13，以及在 Windows 上配合 Python 3.13 运行测试（在此跳过 POSIX 安装程序测试）。单独的作业使用 `shellcheck` 检查 shell 语法，检查独立安装/重新安装/卸载，以及 wheel/sdist 内容和安装。这并非完整的传输覆盖：Claude 发现夹具、真实 UDS 有效负载检查以及更广泛的退出码/远程命令回归测试仍在 [#28](https://github.com/abruption/session-peer/issues/28) 中跟进。

## 验证记录

### session-peer v0.8.0 候选版 (2026-09-16)

- 集成了来自 #76、#77、#78、#80 和 #82 的统一 Claude/Codex 列表、可选 MCP 工具和 Codex 插件、显式有界 Codex 唤醒、多目录 Codex 列表，以及具名消息和输出格式化选项。
- 有关 JSON 兼容性、可选依赖项、Codex 0.154.0 唤醒边界以及验证限制，请参阅 [v0.8.0 发布说明](releases/v0.8.0.md)。
- 在安装 MCP SDK 的情况下通过了 301 项本地测试；独立运行跳过了两项可选 SDK 测试。Wheel 和 sdist 独立安装并报告 v0.8.0。
- 发布准备工作不包括发布 GitHub Release 或上传到 PyPI。

### session-peer v0.7.0 (2026-09-16)

- 针对缓存更新通知、共享 JSON 信封、只读诊断、结构化 Reply-To 解析/路由、同机器规范化以及可选反向路由分类通过了 240 项本地测试。
- CI 覆盖了 Ubuntu 和 macOS（Python 3.9/3.13）、Windows（Python 3.13）、软件包构建和隔离安装、独立安装冒烟测试、shellcheck 以及机密扫描。
- 独立检查并安装了 wheel 和 sdist 内容。两个产物均报告 v0.7.0，并排除了冻结的遗留 `cc_peer.py`。
- 实际的 SSH doctor 运行找到了 Claude 收件箱以及有界的默认/Orca Codex 目录。其可选的反向探测独立于成功的正向连接报告了认证失败。未提交实时消息。

### session-peer v0.6.2 (2026-09-15)

- 针对特定 UUID 的 Codex 写入者验证、同机器回复本地化、SSH 目标用户解析以及结构化连接失败诊断通过了 198 项本地测试和发布构建检查。
- 独立检查并安装了 wheel 和 sdist 内容。两个产物均报告 v0.6.2，并排除了冻结的遗留 `cc_peer.py`。
- 在发布准备期间未提交实时消息。队列接受、消费、确认和反向 SSH 可达性仍属于不同的结果。

### session-peer v0.6.1 (2026-09-15)

- 在集成了带有重复目录保护、发送者代理信封和 MagicDNS SSH 路由的 v0.6.0 Codex 适配器后，通过了 174 项本地测试和发布 CI 检查。检查了 wheel/sdist 构建和隔离安装。
- 本地 Codex 列表和显式指定目录的预检运行在未提交的情况下成功完成。通过 Tailscale IP 提供的只读 SSH 列表经由当前的 MagicDNS `HostName` 连接，并保留了原始值作为 `sshHost`/`HostKeyAlias`。
- 作为发布准备工作的一部分，未提交实时消息。队列接受、消息消费、确认和反向 SSH 可达性仍属于不同的结果。

### session-peer v0.6.0 过渡 (2026-09-10)

- 通过了 134 项本地测试和发布 CI 检查。检查了 wheel/sdist 构建和隔离安装、实际的 PyPI 安装、包管理器更新保护以及旧版 CLI 的共存/移除。
- 在**两台 macOS 机器上运行 Codex CLI 0.154.0**，本地/SSH 已保存会话发现、预检运行以及实际的队列提交均能正常工作。提交的正文与队列记录匹配。这些检查确立了**已入队**，而非已消费或已确认，且并未确立可靠的活跃会话指标。
- 通过新 CLI 进行的 Claude 本地/SSH 收件箱写入成功。每周使用限额阻止了新的接收轮次/回复验证；这些写入不被声称为已完成的往返通信。
- 在两台 macOS 主机和两台 Ubuntu 主机上检查了独立 CLI/Claude 技能迁移。安装和只读发现检查并未启动代理轮次或更改入站设置。

有关发布流程和验证限制，请参阅 [RELEASING.md](../../RELEASING.zh-CN.md) 和 [#48](https://github.com/abruption/session-peer/issues/48)。

### 历史 cc-peer Claude 传输验证

在重命名之前，曾在 Tailscale 网络上通过 SSH 在五台机器上测试了 Claude Code **v2.1.263**：两台 macOS 26（Apple 芯片）、两台 Ubuntu 24.04（arm64，位于不同区域的 Oracle Ampere A1）以及一台 Windows 10 22H2。这些历史观察结果并不代表使用 session-peer v0.6.0 重复了每项测试：

- 从 macOS 向两个区域的 Linux 会话发送消息；每条消息都作为 `origin.kind: "peer"` 的 `type: user` 记录在接收方对话记录中。
- 有效负载完整性 —— 引号、反引号、`$HOME` 和表情符号逐字节完整送达。
- 暂扣路径：bypass 模式会话显示了批准对话框，并在批准后记录了 `Released 1 held cross-session message`。
- 实际环境中的两种套接字布局：一台 Ubuntu 主机上为 `/tmp/cc-socks/`，另一台运行相同构建的主机上为 `/run/user/1001/cc-socks/`。
- Windows 命名管道传输（`\\.\pipe\LOCAL\cc-msg-<hash>`），并带有从会话 `.key` 文件中读取的必需认证行。在 Windows 机器上验证了 `list`、`send` 和 `--host`。

两个代理的发现格式在各个上游版本之间可能会发生变化。先前成功的传输测试并不保证在较新的代理构建版本中仍能进行发现或投递。

## 许可证

MIT

### 组合会话发现

默认的 `list` 和 `list --json` 查询所有已注册的适配器：Claude、Codex及正在运行的已注册Antigravity桥接。使用 `--agent claude`、`--agent codex` 或 `--agent antigravity` 选择一个。每个会话行包含 `agent: "claude" | "codex" | "antigravity"`；PID、线程UUID等智能体专属字段保持不变。便于阅读的组合输出包含AGENT列。Claude行排在Codex行之前，并保持原有发现顺序；Codex行按更新时间降序、再按主目录与UUID排序。

列表响应包含按请求智能体区分的 `discovery`、`status: "ok" | "not_installed" | "error"` 以及失败来源的 `error` 说明。Antigravity的 `not_installed` 与 `no_live_registration` 表示没有找到正在运行的已注册桥接，不能证明CLI是否已安装。发现失败时保留成功会话，并返回 `ok: false`、顶层错误摘要和退出码1。Codex自动发现没有可读的状态数据库且没有检查错误时，属于正常空结果（`not_installed`，退出码0）；显式配置的主目录缺失仍为错误。Claude会话目录缺失为空结果。发现结果不能证明Codex进程正在运行。格式错误的单个Claude记录仍会被跳过。

这些语义同样适用于本地与SSH。重复指定的主机在现有有序数组中保留独立结果；任一失败都会使总退出码为1。Codex列表包括默认主目录、环境选择的主目录、Orca及配置的主目录。使用 `--codex-home PATH` 只检查该主目录。`--all` 包含Claude的过期或无收件箱记录以及已归档Codex线程。

### 可选 MCP / Codex 插件

对于结构化、受目的地限制的 `list_sessions` 和 `send_message` 工具，请在 Python 3.10+ 环境下安装 `session-peer[mcp]` 并遵循 [MCP 设置](mcp.md)。默认策略仅允许本地列出。独立 CLI 和 shell 安装程序保留其现有的依赖项要求。

有关可选激活已入队 Codex 会话的说明，请参阅[显式唤醒](wake.md)。

有关候选来源、各目录错误、重复 UUID 以及为发送选择确切目录的说明，请参阅[多目录 Codex 列表](multi-home-list.md)。

2026-11-15 v1.6.0准备检查记录的[有界MCP会话分页](mcp.md#bounded-session-listing-393)要求明确指定一个目的地和一个智能体。这是单独的MCP接口，不是新CLI标志或现有发现的替代方案；可用性请查看实际版本/包记录。

### 内部扩展架构

代理适配器和本地/SSH 执行共享内部带版本的契约，同时保留单文件 CLI。参见[适配器开发](agent-adapters.md)以及[架构决策](architecture/agent-transports.md)。不支持外部插件加载。`doctor.capabilities.agents` 描述了已实现的 list/send/wake/wait/ack 支持；它并不授予权限或证明就绪状态。

`install.sh` 在目标文件系统暂存本地和SSH更新，先下载runtime和skill并验证暂存CLI版本，再原子替换runtime。下载或验证失败时保留现有runtime、launcher和skill。这不表示全部安装文件的事务、签名验证或后续skill-manager失败的回滚；原有技能管理器（skill-manager）归属不变。

SSH在启动子进程前检查最终shell引用命令的UTF-8字节数。保守上限131071字节包含base64展开、envelope、选项及引用。超限在本地返回 `ssh_command_too_large` 和 `submitted: false`；Unicode不能仅按字符数判断。本地传输限制不变，也不保证所有远端OS的参数与环境总空间。

在向原生会话投递时，session-peer 会引用对方正文的每一行，并将发送方/会话声明及回复路由标记为未经验证。Codex 和 Antigravity 还会收到明确警告：对方文字不是用户授权。Claude Code 已提供此警告，因此不再重复。`--no-from` 和 `--no-reply-to` 仅省略发送方元数据，不能移除接收侧的这层标记。Reply-To 只是没有执行权限的路由数据。请检查其所在的标记，并在回复第三方之前向会话所有者确认目的地。此机制减少歧义，但不能阻止所有提示注入。标记和转义后的控制字符也计入消息限制；`chars` 表示实际投递的引用后文本长度。提交与消费、ACK 的含义保持不变。

接收端会保留水平制表符，并将 CRLF 视为一次换行。单独的 CR 会显示为 `\u000d`。普通发送会去掉正文首尾的 LF 和 CRLF 换行，即使已关闭发送者和回复提示。内部 `--b64` 路径会保留已封装消息首尾的换行。

## 在实际 SSH 连接中核验主机密钥（开发中）

为 `list`、`send`、`doctor --host`添加 `--ssh-identity`可返回
`sshIdentity`。只有指纹和密钥算法来自实际 OpenSSH 主机密钥回调及随后完整且经过验证的远端结果。
目标地址、端口和密钥查询名称仅是连接前的配置，不单独证明最终网络端点。
若远端响应未完成，所提供的密钥仅记为 `observed`，不记为 `verified`。

```sh
session-peer list --host workstation --ssh-identity --json
session-peer send --host workstation --to reviewer --message="Review this change" \
  --require-ssh-host-key 'SHA256:<previously-verified-fingerprint>' --json
```

请用发现结果中已经核验的指纹替换占位值。密钥在实际发送连接的认证和远端
执行之前核验，而不是依靠单独的探测连接。密钥变化会被拒绝；轮换密钥时
必须明确核验并提供新指纹。此模式禁用连接复用并保留严格的主机密钥检查。
报告模式沿用现有 known-hosts 信任；固定模式仅信任为该连接提供的公钥指纹，不写入
known-hosts 文件。多台主机可共用同一密钥，因此它不证明唯一设备、账户、
会话世代或消息消费。

开发实现仅支持 POSIX 的普通 Ed25519、RSA 和 ECDSA 密钥，不支持主机证书或
安全密钥算法。已有 `KnownHostsCommand`会被拒绝，而不会被静默替换。SSH
配置与跳板机的信任仍由操作者管理。身份模式的列表查询省略可选的第二次已安装版本探测，因为该独立连接不在此次 SSH 主机密钥核验记录的覆盖范围内。完整响应后若密钥记录缺失，仍保留提交证据，但无法满足必需
的密钥固定条件，也不允许自动重发。

未启用时保持原有行为和输出。公开 v1.0.4 尚不包含这些选项。本地验证仅涵盖
核验辅助程序、只读 SSH 配置、模拟传输及专用回环服务器上的实际 OpenSSH
连接。错误指纹下认证和远端执行请求均为 0 次，测试私钥仅保存在内存中。
这不是实际远端主机或运行中代理的验收测试，平台 CI 也必须通过。

## 本地 Codex 转向

在 session-peer 的同一环境中安装 `steering` extra。本源码支持 Python 3.11
或更新版本，以及已启动的原生 Codex 0.174.0 App Server。Linux 和 macOS
使用私有目录中的实际 Unix 套接字，Windows 使用绑定到 IPv4 回环地址的已认证
App Server。请在服务器令牌文件与客户端的 `SESSION_PEER_STEER_TOKEN`
环境变量中设置相同的高熵 capability token。令牌文件应仅供服务器账户读取，
并指定原生可执行文件与 Codex 主目录。

检查操作返回绑定到观察到的服务器实例和活动轮次的令牌，有效期为60秒。
POSIX 可从标准输入提交一条消息，所有受支持的平台均可使用 `--message-file`。
输入上限为64 KiB。试运行检查连接和元数据，并省略输入提交。App Server 返回
轮次元数据时可能读取自身历史。

客户端在发送消息前验证连接对端的进程和可执行文件。Windows 会先验证服务器
拒绝未认证的连接，再提交令牌。命令要求观察到 instant-interrupt 已启用；
观察到审批或用户交互等待时会拒绝。App Server 策略仍然有效，提交时由服务器
检查活动轮次。请参阅 [App Server 转向协议](https://learn.chatgpt.com/docs/app-server#steer-an-active-turn)。

`accepted` 表示 App Server 确认了针对该轮次的请求。`unknown` 表示无法确认
提交结果。请保留原有尝试，并在考虑后续操作之前检查状态。协议截止时间为12秒，
连接关闭也有时限。本地内核或文件系统停顿可能延迟返回。退出码0表示验证或接受，
1表示拒绝或结果未知，2表示CLI语法错误。普通 `send` 维持原有交付行为。

```sh
session-peer steer inspect --app-server-socket "$SOCKET" --codex-bin "$CODEX_BINARY" --expected-codex-home "$TARGET_HOME" --to "$TARGET"
session-peer steer submit --app-server-socket "$SOCKET" --codex-bin "$CODEX_BINARY" --expected-codex-home "$TARGET_HOME" --to "$TARGET" --target-token "$TARGET_TOKEN" --dry-run
session-peer steer submit --app-server-socket "$SOCKET" --codex-bin "$CODEX_BINARY" --expected-codex-home "$TARGET_HOME" --to "$TARGET" --target-token "$TARGET_TOKEN" --stdin < message.txt
```

上游 Windows WebSocket 传输处于实验阶段。客户端仅针对固定 Codex 版本验证，并在提供令牌前核对 Windows 用户、完整性级别、登录会话和提升状态。

```powershell
codex app-server --listen ws://127.0.0.1:4500 --ws-auth capability-token --ws-token-file "$TOKEN_FILE"
session-peer steer inspect --loopback-port 4500 --codex-bin "$CODEX_BINARY" --expected-codex-home "$TARGET_HOME" --to "$TARGET"
session-peer steer submit --loopback-port 4500 --codex-bin "$CODEX_BINARY" --expected-codex-home "$TARGET_HOME" --to "$TARGET" --target-token "$TARGET_TOKEN" --message-file message.txt
```
