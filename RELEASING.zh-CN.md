# 发布session-peer

## v1.8.1 准备

[候选说明](docs/zh-CN/releases/v1.8.1.md)涵盖安全维护变更。在准备签名发布文件前确认候选源码树、受保护 main 的检查和本地 macOS 验证记录。

## v1.8.0 准备

[候选说明](docs/zh-CN/releases/v1.8.0.md)涵盖已配对接收端查询、消息和交接修复以及 CI 维护。在构建签名资产前确认受保护 main 的确切提交以及本地 macOS 验证结果。

## v1.7.3 准备

[候选版本说明](docs/zh-CN/releases/v1.7.3.md)记录了 Control 可靠性和依赖更新、Python WebSocket 依赖的最低版本，以及 Control 的参考运行时。准备 PR 合并后，从通过验证的发布提交构建签名产物。

## v1.7.2 准备

[候选版本说明](docs/zh-CN/releases/v1.7.2.md)记录了 MCP 输出和查询上限、Claude 技能诊断，以及 Control 设备列表恢复。准备 PR 合并后，从通过验证的发布提交构建签名产物。

## v1.7.1 准备

[候选版本说明](docs/zh-CN/releases/v1.7.1.md)记录了 Control 依赖更新和 Node 26 支持。准备 PR 合并后，从通过验证的 `main` 提交准备签名后的发布产物。

## v1.7.0 准备

[候选版本说明](docs/zh-CN/releases/v1.7.0.md)记录了可选启用的本地 Codex steering 和 PR 工作流修复。准备 PR 合并后，从通过验证的 `main` 提交准备发布产物。

## v1.6.3 准备

[候选版本说明](docs/zh-CN/releases/v1.6.3.md)记录了 Windows Claude 回复修复、Control 依赖更新，以及托管 Relay 停运后的文档更新。准备 PR 合并后，从经过验证的 main 提交准备发布制品。

## v1.6.2 准备

2026-11-19. v1.6.2源码候选包含 #407 的 Vite 8.3.8 修复（GHSA-p4f5-76q4-ffq7），以及内置 SQLite 3.51.3 WAL 重置修复的 better-sqlite3 12.8.0。Control 使用经过验证的源码和锁定文件构建。请单独验证 Python wheel 和 sdist。

## 发布记录 — v1.6.1（2026-11-17核实）

[GitHub v1.6.1](https://github.com/abruption/session-peer/releases/tag/v1.6.1)于`2026-11-17T03:19:08Z`作为稳定版/Latest发布且为不可变状态。源码为`23ec62bf0f25cbf1cdbf6ea04710d0854ad34e80`，轻量标签直接指向此提交。PyPI未撤回wheel的上传时间为`2026-11-17T03:21:20.924302Z`，sdist为`2026-11-17T03:21:22.395012Z`，实际下载匹配锁定资产。准确哈希及单独的GitHub安装程序资产见[发布记录](docs/zh-CN/releases/v1.6.1.md#v161-publication-record)；此资产不是第三个PyPI文件。

[main CI](https://github.com/abruption/session-peer/actions/runs/44007602649)的49项、[CodeQL](https://github.com/abruption/session-peer/actions/runs/44007603025)的3项、[准备](https://github.com/abruption/session-peer/actions/runs/44008951082)的5项及[发布](https://github.com/abruption/session-peer/actions/runs/44009347500)的6项作业全部成功。已验证7项资产的哈希、来源记录及认证的证明，并在发布后分别于独立新环境中安装wheel/sdist。已确认必需的人工PyPI批准，本任务没有自动批准或绕过保护。API不提供准确批准时间，观察到待批准状态的准确UTC时间未单独记录。逐字节保留以下全部记录。发布不表示修复既有安装、全局/服务/Control/技能部署，或新增原生/SSH/ACK验证。

## v1.6.1准备

于2026-11-17基于已发布v1.6.0准备。在此检查点v1.6.1仍是未发布源码候选版。集成基准为`0154c33f14dc5b9a64c4a3937c2eb50901ed28a4`，是版本准备前源码，并非最终发布提交。[准备记录](docs/zh-CN/releases/v1.6.1.md)涵盖#401内嵌安装验证器启动隔离及#403 Ubuntu/Python 3.9 runner固定。其他Python/SDK下限、运行时契约以及独立技能v0.5.1/最低0.9.1/完整1.4.0保持不变。不修复既有安装或旧不可变资产、不证明实际利用，也不新增原生/SSH/ACK验证。#367不在范围内。

所有者已授权准备、正常审查/合并、创建标签及发布。仍须完成独立审查、准确准备head及最终受保护main检查、可复现资产、当前审计和新环境wheel/sdist安装检查。验证包括`SHA256SUMS`与`release-provenance.json`的全部7项固定资产、准确标签/源码及已认证attestation；即使省略私有登录/binding复查，必需的人工PyPI环境批准仍须保留。不得绕过保护或在验证前宣布可用。全局安装、receiver、MCP服务器重启、Node Control及技能推广仍相互独立。

逐字节保留以下全部记录。实际GitHub/PyPI发布证据须另行添加；不得为修改文字而重建或替换旧标签/资产。

## 发布记录 — v1.6.0（2026-11-15核实）

[GitHub v1.6.0](https://github.com/abruption/session-peer/releases/tag/v1.6.0)于`2026-11-15T05:34:06Z`作为稳定版/Latest发布且为不可变状态。轻量标签直接指向源码`8a45803748baf371dd31bb33db5db68373cd45f5`，不是附注标签。PyPI未撤回wheel的上传时间为`2026-11-15T05:36:12.216330Z`，sdist为`2026-11-15T05:36:13.738944Z`。实际下载匹配锁定资产，准确哈希及标签说明见[发布记录](docs/zh-CN/releases/v1.6.0.md#v160-publication-record)。

[main CI](https://github.com/abruption/session-peer/actions/runs/43680720785) 49项、[CodeQL](https://github.com/abruption/session-peer/actions/runs/43680720818) 3项、[准备](https://github.com/abruption/session-peer/actions/runs/43681446312) 5项及[发布](https://github.com/abruption/session-peer/actions/runs/43681634997) 6项作业全部通过。7个资产哈希、来源记录及认证证明已验证，wheel/sdist发布后验证分别使用独立全新安装环境。已确认`pypi`环境所需的人工批准（`abruption`），但API不提供准确批准时间。没有管理员绕过或保护修改。下方准备记录全部原样保留。发布不证明全局/机群/服务/Control/技能推出或更广泛原生/平台/ACK支持。

## v1.6.0准备

于2026-11-15以已发布v1.5.0为基准准备。在此检查时点，v1.6.0是未发布源码候选，不是发布公告。集成基准为`0c5bd4243d76ac951dd70bca2b56c8a103fa4231`，位于版本准备之前，不是最终发布提交。[准备说明](docs/zh-CN/releases/v1.6.0.md)涵盖#393/#396的有界MCP分页和#394/#395的Claude权限错误报告。MCP工具有7个，现有策略/宿主批准、原生提交/消费/ACK区分及Python/SDK下限不变。#367及依赖/研究工作均排除。

计划的`SKILL.md`资产仍是独立发布v0.5.1，最低0.9.1/文档所述完整覆盖1.4.0及接收端`codexBin`下限1.0.1，保留准确源码/哈希且不进入wheel/sdist。不包含Control、服务、机群或技能部署。

仅请求发布PR准备。必须进行独立审查、准确准备HEAD及最终受保护main检查、可复现构建、最新审计及全新安装。创建标签/草稿、触发工作流、发布和运维均是日后另行授权的门槛；发布须验证包括`SHA256SUMS`及`release-provenance.json`的7个冻结资产、认证的证明及必需的PyPI环境人工批准。下方所有有日期的记录按字节保留，实际发布证据另行添加，不替换旧不可变资产。

## 发布记录 — v1.5.0（2026-11-09核实）

[GitHub v1.5.0](https://github.com/abruption/session-peer/releases/tag/v1.5.0)从源码`9a0b23ff5e1f83e1cee4dc22bec7e3c0ca8063bb`于`2026-11-09T11:53:51Z`作为稳定版／Latest发布，且为不可变状态。PyPI的wheel上传时间为`2026-11-09T11:56:07.458092Z`，sdist为`2026-11-09T11:56:09.127893Z`；两者均未撤回，且与锁定资产哈希一致。[发布记录](docs/zh-CN/releases/v1.5.0.md#v150-publication-record)保留准确哈希、标签对象与证据链接。

该源码的[main CI](https://github.com/abruption/session-peer/actions/runs/42609705390)、[准备](https://github.com/abruption/session-peer/actions/runs/42612126606)及[发布](https://github.com/abruption/session-peer/actions/runs/42612614015)均成功，包含认证资产与独立软件包安装验证。已观察到`abruption`完成必需的`pypi`人工批准，审查响应不提供准确批准时间。完整保留下方准备节作为注明日期的历史。未替换标签或资产，也不表示服务／全机群／Control／技能应用或新的原生／SSH／ACK验证。

## v1.5.0 准备

2026-11-09基于已发布v1.4.2进行准备检查时，该源码候选版本尚未发布；此记录并非发布公告。集成源码基准为`a622dc0d9f04a252af65147eb36188998bf0c8b4`，是版本准备之前的值，并非最终发布提交。[候选说明](docs/zh-CN/releases/v1.5.0.md)涵盖#390 SDK 1/2兼容性、依赖维护#386/#383/#385/#382、#379仅用于测试的Paramiko 5.1.0及断言更新，以及#381 Control依赖与检查。6个工具及结果／策略／权限／ACK边界、Python下限不变，不宣称完成新的真实OAuth、生产数据库、原生／SSH／Windows验证。#387/#388和研究Draft属于独立范围。

预期的`SKILL.md`资产保持技能v0.5.1／最低0.9.1／文档所述全部使用流程的覆盖基准1.4.0、接收端`codexBin`下限1.0.1，以及原有确切源码和哈希，仍不包含在wheel/sdist中。Control为非公开版本0.1.0，不包含在Python软件包中；服务部署和独立技能安装相互区分。

所有者仅要求准备PR。不执行合并、创建标签或草稿、触发工作流、发布、全局安装及运维部署。须通过当前HEAD审查／检查及最终受保护main的CI。此后经单独批准的发布须验证全部7个固定资产（含`SHA256SUMS`及`release-provenance.json`）、认证证明、确切标签／源码、最新审计、全新环境wheel/sdist独立安装，以及PyPI环境必需的人工批准。这些是尚待完成的条件，并非本次准备的完成结果。保留历史SDK 1安全／CI记录和不可变资产，另行记录真实发布依据，不替换既有资产。

## 发布记录 — v1.4.2（2026-11-05核实）

[GitHub v1.4.2](https://github.com/abruption/session-peer/releases/tag/v1.4.2)从`27b088735f065b6785dc6f3892cf132926657bdf`于`2026-11-05T09:45:30Z`作为稳定版／Latest发布，且为不可变状态。PyPI的wheel上传时间为`2026-11-05T09:47:52.170326Z`，sdist为`2026-11-05T09:47:54.295391Z`；两个文件均未撤回，并与锁定资产的哈希一致。[发布记录](docs/zh-CN/releases/v1.4.2.md#v142-publication-record)包含准确的文件名、哈希及验证边界。

该源码的[准备工作流](https://github.com/abruption/session-peer/actions/runs/42004210137)与[发布工作流](https://github.com/abruption/session-peer/actions/runs/42005013865)均成功，包含资产与provenance认证、最新依赖审计和wheel/sdist独立安装检查。审查历史显示`abruption`完成必需的`pypi`人工批准，但响应不提供准确批准时间。保留下方注明日期的准备记录和不可变资产。发布不表示全机群部署、服务重启、独立技能更新或新的原生／SSH／ACK／平台验证。

## v1.4.2准备

于2026-11-05基于已发布的v1.4.1（[GitHub](https://github.com/abruption/session-peer/releases/tag/v1.4.1)、[PyPI](https://pypi.org/project/session-peer/1.4.1/)）准备。在该日期的检查时点，v1.4.2仍是未发布的维护候选版本。整合维护基准为版本准备之前的`c265861d5251f8bab65229521444168e23bc13a9`，并非最终发布提交。[维护说明](docs/zh-CN/releases/v1.4.2.md)涵盖PR #372 / #370的测试／CI时间限制，以及PR #374 / #373的多语言运维术语和文档检查。运行时行为仅改变版本值；不宣称确定原始CI停滞原因或修复运行时缺陷。#316监控、#367汇总发现及Long-term工作仍独立处理。

预期的`SKILL.md`支持资产仍为技能v0.5.1，最低0.9.1／文档所述全部使用流程的覆盖基准(full)1.4.0，接收端`codexBin`下限1.0.1，不包含在wheel/sdist中；确切源码与哈希详见维护说明。本补丁不会发布新技能、更新独立管理的安装、重启接收器或部署Node Control。

所有者要求的是准备，并非合并、创建标签或草稿、触发工作流、发布或运维变更。须通过当前HEAD审查与检查，以及最终受保护main的CI。此后经单独批准的发布，必须对照确切标签／源码验证全部7个固定资产（含`SHA256SUMS`和`release-provenance.json`）和已认证的证明，执行最新依赖审计及全新环境的wheel/sdist安装检查，并保留PyPI环境必需的人工批准。这些是尚待完成的条件，此处不宣称已完成；省略私有登录／绑定复查也不免除人工批准或仓库保护。保留旧标签、资产及注明日期的记录，另行记录实际发布证据。不包含新的原生／SSH／ACK或平台验证。

## v1.4.1准备

于2026-11-03基于已发布的v1.4.0准备。在该日期的检查时点，v1.4.1仍是未发布的维护候选版本。整合维护基准为版本准备之前的`192b77ec4a168859c26fe886ff42901f24060608`，并非最终发布提交。[维护说明](docs/zh-CN/releases/v1.4.1.md)涵盖PR #366 / #369的独立发布技能v0.5.1兼容副本及发布指南。不宣称修复运行时缺陷或#370测试问题；#367和Long-term工作仍独立处理。

预期的`SKILL.md`支持资产为技能v0.5.1，源码`95cf5e1dd92654775b2f0ea86c1cb4b6107f49c3`，UTF-8大小31688字节，SHA-256`922512869577cc3d8b9d305641479e2dd659f0e669298584ca06f1ca15de1d31`，最低0.9.1／完整文档基准1.4.0，接收端`codexBin`下限1.0.1，且不包含在wheel/sdist中。技能发布API返回`immutable=false`；固定确切源码／哈希并不等于GitHub强制保障不可变性。不可变运行时v1.4.0的技能资产仍为v0.4.1。

所有者已批准正常合并、打标签和发布，但未批准绕过保护。仍须通过当前HEAD审查与检查、最终受保护main的CI，验证全部7个固定资产、`SHA256SUMS`、`release-provenance.json`和已认证的证明，执行依赖审计、全新环境wheel/sdist安装检查，并保留PyPI环境必需的人工批准。此处不宣称这些条件已完成；省略私有登录／绑定复查也不免除人工批准。保留旧标签、资产和历史，另行记录实际发布。不包含新的native/SSH/ACK／平台验证、全局安装或运维部署。

## v1.4.0发布记录（2026-11-03确认）

运行时v1.4.0已从`476c67e636ef02cb93797dd2f42252dfe577625f`于`2026-11-02T04:36:59Z`在GitHub发布；PyPI的wheel和sdist上传时间分别为`2026-11-02T04:38:34.686393Z`和`2026-11-02T04:38:36.363777Z`。[发布记录](docs/zh-CN/releases/v1.4.0.md#v140-publication-record)列出确切哈希及准备、发布成功的依据。运行时的不可变技能资产仍为v0.4.1；后续将仓库快照同步到独立发布的技能v0.5.1，不会替换该资产或更新已安装的技能。以下按日期记录的准备章节保留为历史。发布本身不证明生产部署或新的原生、ACK验收已完成。

## v1.4.0准备

于2026-11-02基于已发布的v1.3.3准备。在这个注明日期的检查点，v1.4.0尚未发布，仅为候选版本。集成源码基准为版本准备前的`f290973962c63548f24153eeee12a8e3666fd043`，并非最终发布提交。[发布说明](docs/zh-CN/releases/v1.4.0.md)涵盖#356–#359 / #361–#364的有限范围MCP发现、传递预检与诊断，以及获准路由预设。集成基准的[CI](https://github.com/abruption/session-peer/actions/runs/41381070618)共37个任务通过，同一基准的[CodeQL](https://github.com/abruption/session-peer/actions/runs/41381070309)也通过。二者都不能替代最终准备提交或受保护main的检查。

现有兼容快照与将来的`SKILL.md`支持资产继续采用已发布技能v0.4.1，源码为`263b0c333d539dc4e885b16ae3369a26f33097d8`，UTF-8共27126字节，SHA-256为`fdf5697c04f4a37194986622afb3a7966bb02631c128cf18a323e3fbe5ae90ed`，最低0.9.1/full 1.3.2及接收端`codexBin`下限1.0.1，位于wheel/sdist之外。技能0.5.0/最低0.9.1/full 1.4.0提案需要运行时实际发布及另行批准，然后通过准确标签、源码和哈希的快照PR。未来技能标签尚不存在不妨碍运行时准备；不得将修改后的字节重新标作0.4.1，也不在此更新已安装技能。

本准备不授权合并、创建标签或草稿、触发工作流、发布或运营操作。须审查准确的当前提交，并要求当前提交检查与最终受保护main CI通过。另行授权的发布须将包含`SHA256SUMS`和`release-provenance.json`的7个固定资产与准确标签、源码及经过认证的attestation核对，执行审计和全新安装检查，即使省略私有登录或绑定复查，也必须保留PyPI环境必需的人工批准。完整保留v1.3.3记录与下方历史操作流程，冻结不预告发布的日期说明，另行加入实际发布依据后再进行[发布后文档检查](#post-publication-documentation-check)。不声称新增实际Native/SSH、Windows 3.14或free-threaded验收、ACK或去重或handoff保证、所属app-server支持或支持级别提升；未知角色与结果的限制、入队不代表ACK及禁止自动重试的原则保持不变。Python发布、全局MCP环境、服务、Node Control及独立技能均需要另行运营授权。

## v1.3.3准备

于2026-10-30以已发布的v1.3.2为基准准备。在当时的准备检查点，v1.3.3尚未发布，仅作为候选版本。集成源码基准为版本准备前的`ec2f7fc808f1e22519348091d51c28a2fd522caf`，并非最终发布提交。[维护说明](docs/zh-CN/releases/v1.3.3.md)涵盖#349/#352的PR说明与仅警告的引用检查、#350/#353的常规CPython 3.14测试夹具及软件包CI、#351/#354的发布后文档整理，以及已发布Python技能v0.4.1的兼容副本。将来的`SKILL.md`支持资产采用`abruption/session-peer-skill`仓库`v0.4.1`标签对应的提交`263b0c333d539dc4e885b16ae3369a26f33097d8`、SHA-256 `fdf5697c04f4a37194986622afb3a7966bb02631c128cf18a323e3fbe5ae90ed`、下限0.9.1/full 1.3.2及接收端`codexBin`下限1.0.1。该副本位于wheel/sdist之外，独立于运行时1.3.3。

上述集成源码基准的[CI](https://github.com/abruption/session-peer/actions/runs/40982760413)和[CodeQL](https://github.com/abruption/session-peer/actions/runs/40982759604)均成功。这些结果不能替代准备提交或最终受保护main源码的检查。 首先在[初始CI](https://github.com/abruption/session-peer/actions/runs/40880779432)中通过新增的10个3.14单元后，才加入分类器，随后[更新后的完整CI](https://github.com/abruption/session-peer/actions/runs/40882642483)也成功。 核心POSIX单元覆盖3.9/3.13/3.14，Windows仍为3.13。

准备不授权合并、创建标签或发布。必须通过正常审查、当前提交检查及最终受保护main的CI。另行授权的发布须验证包含`SHA256SUMS`与`release-provenance.json`的7个固定资产、准确标签和源码、经过认证的attestation、依赖审计及全新环境安装，并保留PyPI环境必需的人工批准。省略私有PyPI登录或连接复查不代表免除该批准。不得提前宣称发布，也不得重用旧标签或资产。保留下方v1.3.2记录，取得实际GitHub和PyPI依据后才进行[发布后文档检查](#post-publication-documentation-check)。本准备不包含新的原生、Windows 3.14或free-threaded验收，不增加运行时认证、协议、ACK行为，也不部署服务、全局安装或发布独立技能。

## 发布记录 — v1.3.2（2026-10-29核验）

2026-10-29的只读复核确认，[GitHub v1.3.2版本](https://github.com/abruption/session-peer/releases/tag/v1.3.2)已从源码`f5e7c49554ff02771990a151e00b52f2abf3df0a`于2026-10-28T01:52:40Z正式发布且不可变。单独核验的[PyPI版本记录](https://pypi.org/pypi/session-peer/1.3.2/json)显示，wheel和sdist分别于2026-10-28T01:55:11.612762Z和2026-10-28T01:55:13.659910Z上传，均未被撤回。准确的文件哈希和依据见[维护版本发布记录](docs/zh-CN/releases/v1.3.2.md#v132-publication-record)。

下方准备章节保留的是历史时点记录，并非当前发布状态，也不是要求重用旧标签。Python发布、Node Control部署、接收端环境更新与重启、独立管理的技能更新是不同的工作。

<a id="post-publication-documentation-check"></a>

## 后续版本发布后的文档检查

1. 确认准确的GitHub标签与提交、版本状态及发布时间；单独核验PyPI文件列表、撤回状态和哈希，并与已锁定且通过签名验证的候选文件对照。仅凭GitHub发布不能证明PyPI已提供软件包。
2. 另行添加带日期的发布记录，包含源码提交、UTC时间、依据链接和制品哈希。保留准备时点记录，不将其改写为已完成验收。
3. 更新四种语言README和对应版本现行指南中的安装与状态说明。优先通过版本发布页与PyPI链接说明可用状态，避免固定指向某个最新版本；保留历史版本引用。
4. 运行文档、多语言、链接、锚点、生成器及发布一致性检查，并采用正常的文档PR流程。不要提前宣称已发布，不要为修正文案重建或替换已发布的标签与资产，也不要暗示自动部署服务或技能。

## v1.3.2 准备

PR #345的门禁修复源码基准为`a68c6cf16c234cd3fe72926e519e4178c093081a`。已合并PR #347后的集成准备基准为版本准备提交前的`ef7748a78e6b466f67074708f5c14decf37f31d7`；最终发布证据会另行标明发布提交。

于2026-10-28基于已发布的v1.3.1准备。[维护说明](docs/zh-CN/releases/v1.3.2.md)涵盖#341/#342的Direct启动、accept、TLS诊断，旧版Python实验探测脚本修复及macOS防火墙说明。Direct功能源码基准为`dac1c30b1553136b9379be0c6d94eef34ccbad51`，并非最终集成发布提交。原运行时在所有者允许Python.app的防火墙提示后恢复配对；Direct诊断变更不会自动授予该权限，也不改变Direct传输、认证或重试行为。须完成当前准备审查、受保护main的CI、审计、可复现产物及全新安装验证。等待准备及附件上传成功，将7个不可变资产、SHA256SUMS、release-provenance.json及经过认证的attestation与准确标签和源码核对后再发布；必需的人工PyPI环境审批保持不变。发布不包括服务部署或独立管理技能的更新。保留下方历史流程，不复用其标签。应用可选接收端诊断需更新接收端自身的软件包和环境，并明确重启进程；仅更新独立脚本session_peer.py不足以应用变更。

PR #345的#343 Better Auth/core 1.7.7安全更新和#344受保护读取区间SIGINT测试同步已作为分别审查过的提交合并；PR #347的MCP下限及CI配置也已合并。审查的PR #347提交通过全部32项检查，其中包括8个MCP单元；自动Codex代码及安全审查也分别完成且无发现。合并发布准备PR前仍须确认当前main检查成功，本地或PR验证不能替代这些检查。Node Control不包含在Python wheel/sdist中，需另行批准服务部署。请审查上游OAuth验证前缀变更，并协调共享验证存储的服务器升级；正在进行的OAuth登录可能需要重新开始。此次准备不执行运行环境部署、会话吊销或数据迁移。夹具修复不改变产品信号行为，通过重跑也不能证明历史CI失败原因。

#346/#347的MCP变更要求`mcp>=1.30,<2`，验证精确SDK下限`1.30.0`及最新兼容`1.x`配置。核心Python 3.9及MCP Python 3.10+标记保持不变。POSIX CI定义Mac/Linux × Python 3.10/3.13 × SDK配置共8个单元；间接依赖仍按通常规则解析，不全部固定至最低版本。验证范围为已安装SDK的实际`stdio`契约，不是HTTP/OAuth可利用性。本地Mac的4种配置各通过28项MCP测试，审计报告0个漏洞，文档检查通过69项；最终CI仍需单独确认。

## v1.3.1 准备

于2026-10-27基于已发布的v1.3.0准备。[维护说明](docs/zh-CN/releases/v1.3.1.md)涵盖Node Control的Zod修复(#338/#339)、已发布的兼容技能v0.4.0(#334/#335)及下载量徽章(#336/#337)。应先合并依赖修复，再合并此准备变更。须通过当前审查与受保护main的CI，随后验证不可变产物并取得PyPI环境所要求的人工批准。发布Python软件包不会更新正在运行的Control服务或独立管理的技能。请勿复用下方历史发布流程中的旧标签。

## v1.3.0 准备

于2026-10-23以已发布的1.2.1为基准准备。[发布说明](docs/zh-CN/releases/v1.3.0.md)介绍六个已合并功能PR及剩余限制。集成源码基准为版本准备提交之前的 `a0e7af032fd372334782cc3ac3d97b21c71dd797`。该基准的CI与CodeQL已通过；仍需最终准备审核、受保护main准确提交的CI、依赖审计、生成的独立文件、软件包及安装检查。技能与插件版本保持独立。

所有者已授权版本准备、打标签和发布，但未免除仓库保护或必需的人工PyPI环境审批。构建前冻结不预先宣告发布的说明。触发preparation workflow后，等待attach-draft成功，将包括SHA256SUMS和release-provenance.json在内的七个不可变产物及经过认证的attestation与准确标签和提交核对。另行记录实际发布证据。本地构建是预演证据；软件包发布不包括服务部署或已安装设备更新。以下章节保留历史流程，不是重用旧标签的指示。

1.1.0已发布。GitHub于2026-10-09 06:46:41 UTC发布了提交8ca77cf31254c8287a2593fe484bb30a7dba2727的v1.1.0；PyPI分别于08:04:35和08:04:37 UTC发布wheel与sdist。请参阅[GitHub版本](https://github.com/abruption/session-peer/releases/tag/v1.1.0)和[PyPI版本记录](https://pypi.org/pypi/session-peer/1.1.0/json)。发布不表示已部署到生产环境，也不表示实验性handoff的所有验收条件已完成。

以下从源码/配置门禁到发布验证/恢复的部分保留2026-10-09发布流程的历史记录，并非重新执行的请求。不要重新创建、移动或重用v1.1.0，也不要再次执行其发布示例。后续版本需采用新审核的版本、最新证据和明确授权，重新检查各项门禁。准备、不可变GitHub发布、必需的人工PyPI环境审核与生产环境部署相互独立。受保护的main要求PR经过审核并与main保持最新，同时通过汇总发布门禁；门禁涵盖Python平台测试矩阵、文档、shell、包/单文件/MCP/Relay/Control、集成测试以及Python/Node依赖审计。

## 已发布v1.1.2 — 历史准备记录

GitHub于2026-10-13 06:39:11 UTC发布了提交f3993bf8988dd301b7e14402e63e8ac04e5e2300的v1.1.2。此前的未发布候选描述属于历史记录。不得重新创建、移动或重用v1.1.2；下方v1.1.0命令也仅为历史示例。

```bash
# Historical v1.1.2 example: do not rerun or reuse this version.
git fetch origin main --tags
release_tag=v1.1.2
release_commit=$(git rev-parse origin/main)
git tag "$release_tag" "$release_commit"
git push origin "$release_tag"
gh release create "$release_tag" --repo abruption/session-peer \
  --target "$release_commit" --title "session-peer $release_tag" \
  --notes-file "docs/releases/$release_tag.md" --draft --latest
gh workflow run prepare-release.yml --repo abruption/session-peer \
  --ref main -f tag="$release_tag"
```

提交执行请求后先停止：`gh workflow run`会在准备完成前返回。确认对应准确发布提交的v1.1.2运行，并使用`gh run watch <prepare-run-id> --repo abruption/session-peer --exit-status`等待完成。在包括`attach-draft`的运行成功前，不要执行下方发布命令。保持发布为草稿，检查附件恰好为7个，并对照标签和提交验证SHA256SUMS、release-provenance.json及其经过认证的证明。运行失败、资产缺失或证据未验证时，应停止且不发布。只有完成这项独立验证后，才能执行下方命令。

```bash
# Historical v1.1.2 example: do not rerun or reuse this version.
gh release edit v1.1.2 --repo abruption/session-peer \
  --draft=false --prerelease=false --latest
```

## v1.2.1准备 — 无发布权限

于2026-10-19基于已发布的1.2.0准备。[候选说明](docs/zh-CN/releases/v1.2.1.md)记录PR #319/#317（macOS Orca Claude有界搜索）、#320/#318（有界技能frontmatter）、#303/#302（正本兼容技能0.3.3）。集成源码基准`32e76d2c85d945d66466f630d9729ec0be5288d8`不是最终准备或发布提交。插件与技能版本独立于Python 1.2.1，不包括全局安装或生产部署。 准备PR #321也包含#322针对已处理信号的暂存路径所有权交接修复。受控本地复现与原因未证实的原CI失败分开记录；不保证SIGKILL、主机失联或任意清理中断，unknown也不授予自动重试权限。

范围内3项PR已全部合并；接着完成最终提交验证、独立审核、软件包安装检查及最新依赖审计。另行批准并合并准备PR后，须通过准确受保护main的CI。2026-10-19的标签/PyPI未使用检查仅是当时观察，不是版本预留。不声称验证了当前私有Trusted Publisher绑定，仍须人工pypi环境批准。#316及剩余native/handoff验收条件独立，不因本准备关闭。

本节不提供可执行命令，也不授权合并、创建标签/草稿、派发工作流、发布或部署。另行批准后须复核所有门禁，派发后等待attach-draft成功，再核对7项不可变资产、SHA256SUMS、release-provenance.json及认证证明与准确标签/提交一致。本地准备构建不是发布资产，不得提前宣布发布或为更新元数据而替换不可变资产。

## v1.2.0 — 发布记录与历史准备

GitHub于2026-10-16 12:39:13 UTC从`4fc526f36afc65bb6ec460439eb0986c09ecc8ee`发布稳定、不可变的v1.2.0。PyPI wheel于12:41:38.903354 UTC、sdist于12:41:40.537212 UTC上传。2026-10-19只读复核确认了[GitHub版本](https://github.com/abruption/session-peer/releases/tag/v1.2.0)和[PyPI记录](https://pypi.org/pypi/session-peer/1.2.0/json)。下方尚未发布、PR #315仍开放等措辞保留的是2026-10-15/16准备时快照，不代表当前状态或执行指令。不得重用v1.2.0或修改其不可变资产。

于2026-10-15基于已发布的1.1.2准备。里程碑目标为2026-10-18，并非发布承诺。PR #305、#311、#310、#308、#313、#314已按此顺序合并，准确合并提交记录于[候选说明](docs/zh-CN/releases/v1.2.0.md)。本次仅版本和文档的准备包含main中这些变更。议题#180、#181、#268、#304、#306、#307仍保持开放。

于2026-10-16更新，集成源代码基准为`21a0be0c0c5bcb8bca214d90a873b7479d7ba97a`。PR #315仍保持开放，等待最终提交的本地验证、CI和审核。此基准不是最终发布准备或发布提交，v1.2.0仍未发布。

#311的macOS发现策略仍仅检查元数据：独立list不执行Codex或查询版本，而是保守检查普通及强制偏好设置，因此也可能拒绝native加载器会忽略普通值的新环境。send/dry-run使用有界native版本证据，仅准确审核的0.162.1选择仅强制值检查；旧版、无法确认或未审核版本也检查普通值。物理child cwd和消费端路径别名检查只能减少已知配置歧义，不能消除启动存储或原子身份的不确定性。

send/dry-run版本查询的超时为3秒，另允许最多2秒的清理时间；仅检查元数据的list不执行此查询。

原因不明的Relay exit139与单独的本地transport创建及关闭诊断仍在#316监测。重跑成功不能证明原因、关联或已修复。不得绕过测试、审计或保护规则。

合并PR #315或发布前须审核最终提交，检查独立CLI再生成及文档哈希，并重跑完整测试、软件包安装和最新依赖审计。经另行批准合并准备PR后，必须通过准确main提交的CI。重新检查v1.2.0/PyPI 1.2.0未使用及不可变发布/标签规则。所有者已省略当前私有Trusted Publisher绑定复核，不将其记录为已验证。合并PR #315、创建标签和草稿、派发工作流、发布仍需明确授权；必需的人工pypi环境审核不可省略。获批准备并派发后，必须等待attach-draft成功，核对包括SHA256SUMS和release-provenance.json在内的全部7项资产及其证明与准确提交一致。本准备不提供可执行的发布命令。生产部署是独立步骤。

发布准备PR必须在范围内全部6项PR合并后最后合并。更新准备PR以反映已合并main，并审核最终提交；历史批准不授权v1.2.0。准备分支CI和本地集成产物仅为演练证据，不是可发布的版本资产。最终发布构建前，须将四种语言README的状态提示固定为发布前后均准确的表述。受保护最终main的CI成功后，通过获批的准备工作流从该准确main提交重新构建并验证资产，发布前审核包括SHA256SUMS和release-provenance.json在内的全部7项不可变资产及其证明。发布时应依据实际发布证据添加独立文档记录；不得为了修改已固定的元数据而重新构建或替换不可变资产，也不得提前宣称已发布。


## 历史证据与当前边界

在5台主机上进行的v1.0.0 RC4 rc4-rerun-02测试持续了14,436.65秒。记录状态为complete，公开健康检查为241/241，探测为147/147，提交为21/21，Relay重启后的恢复时间为3.182秒。独立确认的ACK为20/21。在Windows原生Claude的T120测试中，TUI已关闭，因此无法确认原始ACK；之后另一次单独测试收到了准确的ACK。所有者在#164中接受了这一例外。请保留20/21这一结果；这段历史记录不能证明v1.0.4或v1.1.0已通过验证。#161仍未解决，外部停滞的根本原因也尚未确认。

2026-10-09的历史记录：已发布Python/PyPI版本为1.1.0，标签与GitHub版本为v1.1.0。插件版本独立管理。核心CLI需要Python 3.9+，MCP需要3.10+，Relay接收端/服务器需要Unix或WSL及Python 3.11+。由服务管理器启动的接收端需要在服务PATH中找到Codex，或使用由运维人员管理的codexBin绑定。软件包发布不能证明托管服务的修复已部署、已安装到所有设备、生产服务已重启、线上OAuth运行正常或代理已发送ACK。未知结果不能作为自动重发的依据。

## 源码与配置门禁

1. 对照已发布1.0.4与四语言说明审核v1.1.0候选。PR #261与功能PR #283–#290已通过正常保护流程合并至集成基准 `3b328799b73b69e3640534ce229ec5ba565ca894`。必须检查准备PR的准确提交与最终集成main，保留两种parser保护与固定契约字节，并复查#180/#181/#268未支持条件和独立技能PR #30。保留已公开v1.0.3安全历史和技能0.3.2/最低0.9.1/完整1.0.1。检查软件包/生成版本、四语言README的公开版/候选区分与归档。冻结cc_peer.py并排除发布；同样排除凭据、密钥、DB、重放状态、浏览器配置、本地证据与聊天。
2. 运行完整的本地测试和PR发布门禁。合并后，必须确认合并后的公开main在准确提交上通过CI。私有安全公告修复分支上的检查不能替代公开发布门禁。验证在干净环境中安装wheel/sdist、在隔离环境中导入已安装的软件包、CLI版本准确、在已初始化主目录中执行JSON list、extras以及pip check。显式选择的Codex主目录没有状态DB时，必须因state_db_missing而安全失败（fail closed）；这不表示所有空的发现结果。执行此门禁期间不要提交真实消息。
3. 确认PyPI上尚无1.1.0文件。2026-10-07的准备检查中，历史1.0.4版本JSON返回了HTTP 404。检查GitHub Immutable Releases和v*标签规则：允许创建标签；禁止更新或删除标签，且不设置绕过权限。所有者于2026-10-03启用了该规则（规则编号24408525），2026-10-05的检查确认严格的main发布门禁。2026-10-07的GitHub API检查再次确认Immutable Releases已启用、规则24408525有效、适用于refs/tags/v*，并且禁止更新/删除且没有绕过权限。历史版本v1.0.2并非不可变，也没有发布资产，因此不是经过验证的单文件发布版本。发布前请重新检查当前设置。
4. 确认Trusted Publisher将session-peer映射到abruption/session-peer、publish.yml和pypi。2026-10-05通过已登录的PyPI浏览器确认过该映射；这属于历史证据，并非新的PyPI浏览器复核。2026-10-07的GitHub API检查再次确认必须由审核者`abruption`审核、允许自审 (`prevent_self_review: false`)，并允许`v*`标签。2026-10-05检查时，管理员绕过权限已启用 (`can_admins_bypass: true`)；不要将这项历史观察当作对当前绕过策略的确认。所有者此前的[2026-09-29映射检查](https://github.com/abruption/session-peer/issues/235#issuecomment-5882178667)同样属于历史证据。请重新检查设置并按正常流程进行人工审核，不得擅自绕过。

## 准备不可变草稿

准备PR合并后，记录准确的main提交，并在该提交上创建轻量标签。不要移动已有标签。由仓库所有者在受保护main的这一准确提交上执行准备；如果main在调度与验证之间出现新提交，流程将fail closed（安全侧停止）。

```bash
# Historical v1.1.0 example: do not rerun or reuse this version.
git fetch origin main --tags
release_tag=v1.1.0
release_commit=$(git rev-parse origin/main)
git tag "$release_tag" "$release_commit"
git push origin "$release_tag"
gh release create "$release_tag" --repo abruption/session-peer \
  --target "$release_commit" --title "session-peer $release_tag" \
  --notes-file "docs/releases/$release_tag.md" --draft --latest
gh workflow run prepare-release.yml --repo abruption/session-peer \
  --ref main -f tag="$release_tag"
```

prepare-release.yml会验证源码/ref/版本/提交祖先关系，执行两次可复现构建、归档检查、隔离环境安装测试和依赖审计。它会向空草稿附加并证明恰好七个资产：wheel、sdist、session_peer.py、install.sh、SKILL.md、SHA256SUMS和release-provenance.json。manifest涵盖五个发布载荷（payload）；签名来源证明还涵盖manifest和证据。不会覆盖已有资产。发布前请检查成功的准备工作流、准确提交、七个文件、哈希和证明。将文件附加到草稿不等于发布。

## 发布锁定的GitHub版本

只有获得所有者对该版本的明确授权后才能发布。若已有明确指令要求完成此次发布，该指令已满足流程审批要求，不要仅因本手册再次要求确认。但这不能替代必需的人工pypi环境审核。发布会锁定标签和资产，并启动publish.yml。

```bash
# Historical v1.1.0 example: do not rerun or reuse this version.
gh release edit v1.1.0 --repo abruption/session-peer \
  --draft=false --prerelease=false --latest
```

publish.yml要求仓库所有者，验证准确标签/源码/main祖先关系，下载已锁定不可变资产并验证认证来源证明与manifest。不会重新构建或增加资产。PyPI任务前必须再次通过安装检查与当前依赖审计。准备时审计成功不是当前审计证据。

## 对待处理的PyPI部署进行人工审核

1. #235: 上传前确认准确的Actions运行正在等待pypi审核。记录运行URL/ID、尝试次数、标签、提交、SHA256SUMS、release-provenance.json和实际观察到审批等待的时刻。工作流或资产的时间戳本身不能代表等待开始。源码测试和仓库设置也不能证明暂停，因此每次发布都应记录直接观察的证据。
2. 必需的人工审核者检查候选证据以及当前Trusted Publisher/环境设置。在**Review deployments**中选择**pypi**，仅在获得授权时才明确选择**Approve and deploy**。GitHub发布授权不能替代此项审核。部署进入待处理状态后，应请求必需的人工审核，并保持环境门禁。
3. 如需拒绝上传，请选择**pypi**，说明原因并选择**Reject**。如果没有出现预期的暂停或控制选项，请在上传前停止并取消运行。保留被拒绝或取消的运行记录并查明原因；不得为规避拒绝而移动标签或重用版本。
4. 记录审核者、决定、评论、时间和结果，并保留上传与验证证据。拒绝不表示发布成功，也不表示已成功验证审批门禁按预期暂停。管理员绕过属于例外，必须另行获得所有者的明确授权，并记录原因、操作者、时间、运行、标签和提交。

## 验证发布或恢复

确认publish.yml及PyPI验证在准确的标签/提交上成功。下载PyPI上的两个文件，比较文件清单及哈希与锁定候选/来源证明，并分别在干净环境中安装。再次检查隔离环境中的版本、已初始化主目录上的JSON list、extras和pip check。确认该版本已设为稳定版/Latest，且常规更新会选择v1.1.0。关闭里程碑前记录证据；将#161保留为监控事项。

GitHub发布和PyPI发布是两个彼此独立且不可逆的步骤。GitHub发布后若审计失败，可能留下一个已锁定但没有PyPI文件的版本；请保留两次运行记录和准确的资产。不得绕过审计、修改资产后重新上传、跳过已存在的文件或重用版本。若1.1.0只上传了部分文件或文件不匹配，应停止发布升级。诊断第一个失败的门禁，并通过经过审核的变更和新版本（通常为1.1.1）进行前向修复（fix forward）。撤回（yank）也不能让版本重新用于发布。

## 已验证单文件安装

较新且已登录的GitHub CLI必须支持gh attestation verify，以及签名工作流、源码ref/digest、OIDC issuer和GitHub托管runner策略。测试基线为2.102.0；尚未确定最早支持全部标志的版本。拥有仓库/证明的读取权限即可，无需发布权限。[GitHub CLI验证源码](https://github.com/cli/cli/blob/v2.102.0/pkg/cmd/attestation/verify/verify.go)列出了策略标志。本地fixture验证策略、顺序和错误处理，不代表真实签名已通过验证。

安装器默认使用已验证的Latest不可变资产。--local-source表示明确选择信任相邻源码；--main选择未经验证的开发源码。缺少证明或遇到旧的未签名发布时，安装器会fail closed（安全侧停止）；无法完成验证时请使用pipx/uv/pip。执行前请验证install.sh：

```bash
set -eu
repo=abruption/session-peer
tag=$(gh api "repos/$repo/releases/latest" --jq \
  'if .immutable == true and .draft == false and .prerelease == false then .tag_name else error("no immutable stable release") end')
commit=$(gh api "repos/$repo/git/ref/tags/$tag" --jq '.object | select(.type == "commit") | .sha')
case "$commit" in ????????* ) ;; * ) echo "expected a lightweight release tag" >&2; exit 1 ;; esac
staging=$(mktemp -d)
trap 'rm -f "$staging/install.sh"; rmdir "$staging"' EXIT
curl --fail --location --proto '=https' --proto-redir '=https' \
  --max-filesize 262144 --max-time 30 \
  "https://github.com/$repo/releases/download/$tag/install.sh" -o "$staging/install.sh"
gh attestation verify "$staging/install.sh" --repo "$repo" \
  --signer-workflow "$repo/.github/workflows/prepare-release.yml" \
  --source-ref refs/heads/main --source-digest "$commit" \
  --cert-oidc-issuer https://token.actions.githubusercontent.com \
  --deny-self-hosted-runners --format json
sh "$staging/install.sh"
```

下载上限为单文件8 MiB、辅助文件256 KiB、元数据1 MiB。替换文件前会验证认证过的manifest/来源证明、准确的标签/版本，以及暂存文件的--version。发送端在SSH部署前完成下载与验证；目标需要SSH访问权限、Python和POSIX shell，但不需要互联网连接或预装session-peer CLI。之后发送消息还需要目标智能体的原生收件箱或队列；安装运行时文件不会创建接收会话。验证失败时不会改动已有文件。SSH选项允许列表、既有配对绑定检查及Control登录会话迁移请参阅发布说明。
