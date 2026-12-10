# 선택형 Codex MCP 연동

공개된 런타임 v1.6.0은 GitHub와 PyPI에서 제공되며 [공개 기록](releases/v1.6.0.md#v160-publication-record)에 소스·정확한 업로드 시각·해시·검증을 남겼습니다. 제한된 세션 페이지와 Claude 부분 오류 보고를 포함한 MCP 도구 일곱 개가 들어 있습니다. [2026-11-15 준비 점검](releases/v1.6.0.md)은 날짜가 있는 과거 기록이며 공개만으로 기존 MCP 환경이 업그레이드되거나 재시작되지는 않습니다.

공개 런타임 v1.5.0은 GitHub와 PyPI에서 제공되며, [공개 기록](releases/v1.5.0.md#v150-publication-record)에 정확한 소스·시각·해시를 남겼습니다. SDK 1/2 호환성은 이 공개 패키지에 포함됩니다. [v1.4.0 릴리스 노트](releases/v1.4.0.md)와 아래 날짜별 SDK 준비 점검은 과거 이력이며 현재 미공개 상태를 뜻하지 않습니다.

Python 3.10 이상에서 설치하십시오: `pipx install 'session-peer[mcp]'`(또는 격리된 venv에 extra 설치). 의존성이 없는 Python 3.9 CLI 및 `install.sh`는 계속 지원됩니다. 셸 설치기는 MCP 의존성을 설치하지 않습니다. Python 3.9에서 MCP 엔트리 포인트는 Python 3.10+이 필요하다고 보고합니다.

<a id="sdk1-sdk2-published-v150"></a>

공개된 v1.5.0 extra는 `mcp>=1.30,<3,!=2.0.*,!=2.1.*,!=2.2.*`를 사용해 안정판 SDK 1.x의 1.30 이상 또는 SDK 2.x의 2.3 이상을 받습니다. 강제로 설치했더라도 서버 시작 시 사전 공개판·개발판 SDK를 거부하며 SDK 2.3+의 구독은 비활성 상태입니다. 기존 환경은 원래 패키지 관리자·인터프리터·extra 선택을 유지해 명시적으로 업그레이드해야 하며 선언 수정·공개·재시작은 SDK 업그레이드가 아닙니다. 정책·호스트 승인, 도구 6개, 내부 결과 스키마 및 불확실한 결과·자동 재시도 금지 원칙은 그대로입니다. 다음 v1.4.2 SDK 1 하한 문단은 해당 버전에 한정된 과거 맥락입니다.

공개된 v1.4.2의 선택형 extra는 MCP SDK `mcp>=1.30,<2`를 요구합니다. 업스트림 1.x 보안 수정이 포함된 버전으로 의존성 하한을 올리는 것으로, stdio만 사용하는 이 서버에서 악용 가능한 결함이 확인됐다는 뜻은 아닙니다. 이번 변경으로 HTTP 전송, OAuth 서버 경로, MCP 클라이언트 경로가 활성화되지는 않습니다. 기존 환경에는 명시적인 패키지 업그레이드가 필요하며, 선언 변경만으로 설치된 SDK가 업데이트되지는 않습니다.

`session-peer-mcp --config /absolute/path/policy.json`으로 시작합니다. 정책이 없으면 서버는 실행 환경의 Codex 홈을 사용하여 로컬 목록 조회만 허용합니다. 제공된 정책은 기본값을 대체합니다. 예시:

```json
{
  "schemaVersion": 1,
  "destinations": {
    "local": {
      "agents": ["claude", "codex"],
      "capabilities": ["list"],
      "codexHome": "/Users/me/.codex"
    },
    "worker": {
      "host": "ubuntu@worker.example.ts.net",
      "agents": ["claude", "codex"],
      "capabilities": ["list", "send"],
      "codexHome": "/home/ubuntu/.codex"
    }
  }
}
```

실제 사용자 이름과 SSH 목적지, 구성된 키 및 known_hosts를 사용하십시오. 이 파일에는 비밀번호를 넣지 마십시오. 모든 Codex 목적지는 해당 목적지의 절대 경로 홈을 고정해야 합니다. 추가 홈에 대해서는 별도의 목적지 ID를 추가하십시오. 신뢰할 수 없는 프로세스에 의한 수정으로부터 정책을 보호하십시오. SSH 구성은 운영자가 제어합니다.

`codex mcp add session-peer -- /absolute/path/session-peer-mcp --config /absolute/path/policy.json`을 사용하여 등록하거나, 저장소의 `plugins/session-peer` 번들을 사용하십시오: `codex plugin marketplace add /absolute/path/to/session-peer` 실행 후 `codex plugin add session-peer@session-peer`. 플러그인은 PATH에서 `session-peer-mcp`를 실행하고 환경에 설정된 경우 `SESSION_PEER_MCP_CONFIG`를 읽습니다. 먼저 Python extra를 설치하십시오. Python 패키지를 설치해도 기존 Codex 설정은 수정되지 않습니다.

<a id="sdk2-compatibility-candidate"></a>
<a id="unreleased-source-candidate-sdk-12-compatibility-389"></a>
<a id="미공개-소스-후보-sdk-12-호환성-389"></a>

## v1.5.0 준비 점검 (2026-11-09): SDK 1/2 호환성 (#389 / #390)

2026-11-09 준비 점검 시 미공개 v1.5.0 후보 extra는 `mcp>=1.30,<3,!=2.0.*,!=2.1.*,!=2.2.*`를 사용했습니다. 안정판 SDK 1.x의 1.30 이상을 유지하고 안정판 SDK 2.x의 2.3 이상을 추가했습니다. 후보는 서버 시작 시 안정판 SDK만 허용하며, pip의 `--pre`로 설치했더라도 사전 공개판·개발판 SDK를 거부하도록 구현됐습니다. 이는 의존성 해결기의 선택에만 맡기는 것이 아닌 런타임 검사입니다. SDK 2.0–2.2는 서버가 `subscriptions/listen`을 항상 노출하고 공개 API로 끌 수 없어 제외했습니다. SDK 2.3+에서는 `MCPServer(subscriptions=False)`로 서버를 생성해 구독을 비활성화했습니다.

버전별 업스트림 소스: [SDK 2.0.0 서버](https://github.com/modelcontextprotocol/python-sdk/blob/v2.0.0/src/mcp/server/mcpserver/server.py), [SDK 2.2.0 서버](https://github.com/modelcontextprotocol/python-sdk/blob/v2.2.0/src/mcp/server/mcpserver/server.py), [SDK 2.3.0 서버](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/server.py). [SDK 2.3.0 배포 메타데이터](https://pypi.org/pypi/mcp/2.3.0/json)도 Python 3.10+을 요구하며, 기존 선택형 MCP 하한과 같습니다.

공개 도구 이름 6개, 프로젝트 결과 데이터 스키마 버전 1, 정책 버전 1/2, 목적지 권한, 별도의 호스트 승인, 결과·프로세스 제한, 불확실한 결과 처리와 자동 재시도 금지 원칙은 그대로입니다. 구독·listen·상태 조회·대기 인터페이스를 추가하지 않습니다. SDK 2의 Python 속성은 snake_case이지만 전송 형식에는 camelCase 별칭을 사용하며, 모델 JSON 직렬화에는 `by_alias=True`를 사용합니다. 프로젝트 결과 JSON은 바뀌지 않지만, 협상된 프로토콜 버전 사이에서 SDK가 생성하는 봉투와 기능 필드까지 바이트 단위로 같다고 주장하지는 않습니다.

결과의 64 KiB 제한은 상한이며, 이보다 작은 모든 데이터를 받아들인다고 보장하지는 않습니다. SDK 2는 기존 프로토콜 연결에서도 최신 프로토콜의 서버 식별 메타데이터를 포함해 크기를 계산하므로, 한도에 가까운 결과는 SDK 1에서 허용하더라도 보수적으로 거부할 수 있습니다.

2026-11-09 준비 점검 당시 공개 패키지용 설치·업그레이드 명령은 배포된 SDK 1 경로를 선택했으며, 이 소스 후보를 제공하거나 SDK 2 지원을 공개하지 않았습니다. 검토한 소스를 채택하는 일과 운영자의 패키지 관리자·인터프리터·extra 선택을 유지하는 일은 별개이며, 선언 수정이나 서버 재시작만으로 설치된 SDK가 갱신되지는 않습니다. 외부 의존성이 없는 Python 3.9+ 기본 CLI와 선택형 MCP의 Python 3.10+ 하한은 그대로였습니다. 후보는 별도로 공개된 스킬 v0.5.1, 최소 0.9.1/문서 전체 사용 흐름의 기준 1.4.0, 수신측 codexBin 하한 1.0.1을 유지했습니다.

<a id="미출시-v140-후보-목적지-조회-356"></a>
<a id="unreleased-v140-candidate-destination-discovery-356"></a>

## v1.4.0 소스: 목적지 조회 (#356)

`list_destinations()`는 인자를 받지 않으며 운영자 정책의 메타데이터만 반환합니다. `schemaVersion`은 1이고 각 항목은 `destination`, `transport`, `agents`, `capabilities`를 포함합니다. 자식 프로세스를 시작하거나 네트워크 요청을 보내지 않습니다. SSH 호스트 값과 Codex 홈 경로는 생략됩니다. 목적지 이름은 신뢰할 수 없는 데이터입니다. 구성된 권한은 정책상 권한을 나타내며 네이티브 에이전트와의 호환성을 나타내지는 않습니다.

응답은 한계를 명시합니다: `callerIdentity="unavailable"`, `readiness="not_checked"`, `submission="not_attempted"`, `consumption="not_checked"`, `ack="not_checked"`. 이 도구는 목적지가 64개를 넘거나 ID에 출력할 수 없는 문자가 있거나 UTF-8 기준 128바이트를 넘으면 조회를 거부합니다. 텍스트와 구조화된 내용을 합친 MCP 도구 결과는 64 KiB 이내이며, 바깥 JSON-RPC 봉투는 이 한도에 포함되지 않습니다. 이는 조회 도구의 제한으로, 정책 읽기와 기존 도구의 동작은 바뀌지 않습니다. 출력 가능한 문자 판정에는 실행 중인 Python의 유니코드 데이터베이스를 사용합니다. 기본 로컬 목록 조회 전용 정책은 그대로 유지됩니다.

<a id="미출시-v140-후보-전송-사전-검증-357"></a>
<a id="unreleased-v140-candidate-send-preflight-357"></a>

## v1.4.0 소스: 전송 사전 검증 (#357)

`preflight_send(destination, target, message, wake=false, wake_timeout=30, preset=null, preset_revision=null)`는 기존 CLI dry-run 검사로 일반 메시지를 검증합니다. 운영자 정책은 `schemaVersion` 2를 사용하고 해당 목적지와 에이전트에 `preflight`를 명시적으로 허용해야 합니다. 버전 1의 기존 권한 집합에는 새 권한이 추가되지 않으며, 기본값은 로컬 목록 조회 전용으로 유지됩니다. 사전 검증에는 `send`가 필요하지 않으며 전송 권한을 부여하지 않습니다. wake 적격성을 검사하려면 별도로 `wake`가 필요하지만, 모델을 활성화하거나 wake 예산을 예약하지는 않습니다.

버전이 지정된 설명은 SSH 어댑터가 결과를 가공하기 전의 네이티브 응답에서 허용된 사실만 추출하고, 정해진 거부·불확실 사유와 운영자 조치를 제공합니다. 메시지 내용, 원시 오류, 자격 증명, 호스트·홈 경로와 네이티브 기록은 제외됩니다. 결과가 불확실하거나 예상치 못한 제출 증거가 있으면 `retryAllowed=false`로 검증에 실패합니다. 자동으로 재전송하지 마십시오. 사전 검증은 메시지를 제출하거나 handoff 권한을 만들지 않습니다. 기기 및 handoff 모드는 지원하지 않습니다.

기존 dry-run 검사는 로컬·버전 확인 프로세스와 SSH 연결을 시작할 수 있으며, SSH 설정 자체도 명령을 실행할 수 있습니다. 따라서 이 도구는 `readOnlyHint=false`와 `openWorldHint=true`를 사용합니다. 호스트 승인은 정책 권한과 별개입니다. 통과는 검사 시점의 결과이며, 경로 예약, 유효 저장소의 증명, 승인, 이후 전송의 보장, 소비 또는 ACK를 뜻하지 않습니다.

<a id="미출시-v140-후보-제한된-진단-358"></a>
<a id="unreleased-v140-candidate-bounded-diagnostics-358"></a>

## v1.4.0 소스: 제한된 진단 (#358)

`diagnose_destination(destination="local", agent=null, active_probe=false)`는 `schemaVersion` 2 정책의 명시적인 `diagnostics` 권한이 필요합니다. 기본 모드는 정책 메타데이터와 선언된 에이전트 기능만 반환하며, CLI나 검색 프로세스를 시작하거나 네트워크를 요청하지 않습니다. 목적지 ID에는 목적지 조회와 같은 출력 가능 문자 및 UTF-8 128바이트 제한이 적용됩니다. 버전 1과 기본 정책은 진단 권한을 부여하지 않습니다. 기본 모드의 `declaredCapabilities`는 어댑터 선언에서 가져온 불리언 값이며, 실제 전달이나 준비 상태를 입증하지 않습니다.

`active_probe=true`를 지정하면 `diagnostics_probe`도 필요합니다. 메타데이터 모드는 모든 플랫폼에서 지원합니다. 능동 모드는 현재 macOS와 Linux만 지원하며, Windows에서는 CLI 프로세스나 네트워크 요청 없이 고정 사유 `diagnostics_platform_unsupported`를 반환합니다. 검사는 설정된 목적지, 고정된 Codex 홈과 허용된 에이전트만 사용합니다. 에이전트별 doctor 호출은 최대 세 에이전트를 검사하며, 20초의 실행 예산을 공유한 뒤 프로세스를 정리합니다. 이는 엄격한 실제 경과 시간 제한이나 원격 프로세스 정리의 보장이 아닙니다. 자식 프로세스의 stdout과 stderr는 각각 64 KiB로 제한됩니다. Codex 검사는 선택한 홈만 확인합니다. 역방향 경로 검사, 메시지 제출, 네이티브 모델 활성화 또는 자동 재시도는 수행하지 않습니다. 능동 검사는 CLI 프로세스와 SSH 연결을 시작할 수 있으며 운영자의 SSH 설정이 명령을 실행할 수도 있습니다. 호스트 승인은 정책 권한과 별개입니다. 선택적 능동 검사가 운영자 SSH 설정을 실행할 수 있으므로 통합 도구는 `readOnlyHint=false`와 `idempotentHint=false`를 사용합니다.

응답은 허용 목록의 상태와 진단 코드만 노출하고 원시 오류, 호스트 이름, 홈 경로, 인증정보, 세션 내용과 알 수 없는 응답 필드를 제외합니다. 메타데이터 모드는 준비 상태를 검증하지 않으며, 능동 결과도 검사 시점의 상태일 뿐 소비나 ACK의 증거 또는 전송 권한이 아닙니다. 텍스트와 구조화된 도구 결과를 합친 크기는 64 KiB로 제한됩니다.

상태·검사 필드가 없거나 잘못되었거나, 일부 검사가 누락되거나 검사 목록이 잘린 경우에는 정상으로 표시하지 않고 알 수 없음·불완전(`diagnostic_incomplete`)으로 보고합니다. 전송 단계 `tcpAccept`, `tls`, `peerAuthentication`은 모두 `not_checked`로 남으며 진단에서 별도로 검증하지 않습니다.

MCP 래퍼가 지원하는 검사와 실행 효과는 다음으로 제한됩니다.

| 모드 / 에이전트 | 확인하는 사실 | 프로세스 / 연결 효과 |
| --- | --- | --- |
| 메타데이터 | 정책과 어댑터 선언 | 없음 |
| 능동 Claude | 등록 기록, 프로세스 식별 메타데이터와 파일시스템의 수신함 존재 여부 | 수신함에 연결하지 않음 |
| 능동 Codex | 실행 파일 존재 여부, 선택한 홈의 읽기 전용 SQLite 조회와 제한된 writer 검색 | 네이티브 Codex 실행이나 버전 조회 없음 |
| 능동 Antigravity | 등록된 브리지 메타데이터 | 브리지 또는 네이티브 RPC 없음 |
| 능동 SSH | 명시적인 검사 권한을 받은 뒤 설정된 정방향 경로만 확인 | SSH 설정이 명령을 실행할 수 있음. 역방향 검사나 회신 호스트로의 자동 연결 없음 |

허용된 코드의 예로는 `sessions_dir_missing`, `inbox_present`, `codex_executable_missing`, `state_db_readable`, `unsaved_writer_check_unavailable`, `adapter_failed`가 있습니다. 결과는 허용된 에이전트와 에이전트별 최대 32개 검사로 제한되며, 이 코드는 위의 제한된 범위만 설명합니다.

`ok`는 가용성이 아니라 수집과 형식의 완전성을 나타냅니다. 완전한 `missing_home` 결과도 `ok=true`일 수 있으므로 에이전트별 상태를 따로 확인하십시오. `diagnosticEvidence`는 능동 결과에서 `point_in_time_only`, 메타데이터 모드에서 `not_collected`입니다. 특정 대상의 준비 상태를 검사하지 않으므로 `readiness`는 `not_checked`로 유지됩니다. `state_db_readable` 검사의 통과는 읽기 전용 DB 조회가 성공했다는 뜻일 뿐, 유효 저장소의 증명이나 회신 경로의 보장이 아닙니다.

`tcpAccept`, `tls`, `peerAuthentication` 단계는 `not_checked`로 유지됩니다. 여기서 `peerAuthentication`은 페어링된 기기의 인증을 뜻하며 정방향 SSH 인증과 별개입니다. `sshFailure`는 `authentication_failed` 또는 `host_key_failed`처럼 정제된 정방향 SSH 실패 범주만 보고합니다. TCP, TLS, 페어링된 기기 또는 회신 호스트 검사는 추가하지 않습니다.

<a id="미출시-v140-후보-mcp-프리셋-359"></a>
<a id="unreleased-v140-candidate-mcp-presets-359"></a>

## v1.4.0 소스: MCP 프리셋 (#359)

입력 시그니처: `list_sessions(destination="local", agent=null, include_inactive=false, preset=null, preset_revision=null)`; `send_message(destination, target, message, dry_run=false, wake=false, wake_timeout=30, preset=null, preset_revision=null)`; `preflight_send(destination, target, message, wake=false, wake_timeout=30, preset=null, preset_revision=null)`.

`list_presets(destination)`는 승인된 경로 메타데이터만 읽습니다. `schemaVersion` 2 정책은 `presets`를 명시적으로 허용하고, 목적지별 `presets` 목록에 `[a-z][a-z0-9_-]{0,63}` 형식의 승인된 이름을 1개 이상 128개 이하로 지정해야 합니다. 버전 1은 새 기능과 필드를 거부합니다. 저장소를 읽기 전에 권한을 확인합니다. 결과는 목적지와 일치하는 승인된 `name`, `agent`, `transport`, `revision` 값과 기존 `dp1:` 토큰만 노출하며 실제 호스트, 홈 및 저장소 경로는 생략합니다. 저장된 경로 조회는 세션을 검색하거나 대상을 고르거나 SSH·네이티브·버전 확인 검사를 실행하거나 데이터를 새로 고치지 않습니다. 버전이 지정된 텍스트와 구조화된 도구 결과를 합친 크기는 64 KiB로 제한됩니다.

`list_sessions`, `preflight_send`, `send_message`는 선택적 `preset`, `preset_revision` 입력을 받습니다. 선택하려면 기존 작업 권한과 `presets`가 모두 필요하며, 저장된 경로나 리비전이 권한을 부여하지는 않습니다. 전송에는 명시적인 대상이 필요하며 실제 전송에는 현재 리비전이 필요합니다. 프리셋은 wake 및 Reply-To URI 대상과 함께 사용할 수 없습니다. macOS/Linux의 기존 Claude Code·Codex 로컬 또는 SSH 경로만 지원하며, Windows, 기기, 주소록, handoff 및 프리셋 관리 지원은 추가하지 않습니다.

어댑터는 기존 `XDG_CONFIG_HOME` 선택과 보안 읽기 함수를 사용하여 운영자의 실행 환경 저장소에서 검증된 스냅샷을 한 번 읽습니다. 64 KiB·128개 항목 제한과 소유자, ACL, 심볼릭 링크 및 마운트 검사를 유지하며, 없거나 안전하지 않은 저장소를 초기화·복구·대체하지 않습니다. 모델은 저장소 경로를 지정할 수 없습니다. 선택한 경로는 목적지의 호스트, 허용된 에이전트 및 고정된 Codex 홈과 정확히 일치해야 합니다. DNS상 같은 호스트라는 이유로 허용하거나 대체 경로로 전환하지 않습니다. 승인된 경로를 하나의 실행 계획으로 확장하며 CLI `--preset`과 명시적 경로 플래그를 함께 사용하지 않습니다. 호출 전에 정책을 다시 확인합니다.

리비전은 이름과 경로의 정확한 값을 나타내며, 같은 값을 복원하면 같은 토큰을 다시 사용할 수 있습니다. 리비전은 조회 시 확인되며 대상 세대, 호출자 신원, 저장소 증명 또는 ACK가 아닙니다. 이후의 변경은 이미 확장된 호출을 소급하여 취소하지 않습니다. 프리셋을 선택하지 않으면 기존 도구 응답은 그대로 유지됩니다.

새 64 KiB 도구 결과 제한은 `list_presets` 메타데이터 조회에만 적용됩니다. 프리셋은 기존 작업의 경로 선택자일 뿐이며, 동일한 작업 권한과 정책 경로의 정확한 일치를 요구합니다. 성공한 `list_sessions`와 `send_message` 응답은 프리셋 메타데이터, 새 명령 이름 또는 추가 데이터 투영 없이 기존 CLI 스키마와 네이티브 페이로드를 그대로 유지합니다. 기존 네이티브 증거와 전송 제한을 보존하며 실제 전송에 합계 64 KiB 제한을 새로 적용하지 않습니다. 리비전은 `list_presets`로 별도 확인하십시오. 프리셋을 선택한 `preflight_send`에는 안전한 프리셋 메타데이터 `name`, `agent`, `transport`, `revision`만 추가될 수 있습니다.

승인된 항목 하나라도 없거나 경로가 정책과 일치하지 않으면 메타데이터 조회 전체를 원자적으로 거부합니다. 고정된 선택 거부 코드의 예는 `preset_platform_unsupported`, `preset_route_unsupported`, `preset_revision_mismatch`, `preset_storage_unavailable`이며, 관리 작업이나 파일 시스템 복구는 시도하지 않습니다. 메타데이터 조회 오류는 호출 전에 발생합니다. 호출 후의 입출력 오류나 실제 전송 응답의 디코딩 실패는 이미 제출된 뒤에도 발생할 수 있으므로 `outcome_unknown`과 `retryAllowed=false`를 보고하고 자동으로 재시도하지 마십시오. 확인된 네이티브 대기열 등록·제출 증거는 유지합니다.

<a id="bounded-session-listing-393"></a>

## v1.6.0: 크기를 제한한 세션 페이지 조회 (#393)

`list_sessions_page(destination, agent, include_inactive=false, limit=50, cursor=null)`는 공개된 v1.6.0에 포함됩니다. 날짜가 있는 2026-11-15 준비 점검은 이전 소스 후보 상태를 기록합니다. 이 도구는 공개된 v1.5.0에는 포함되지 않았습니다. macOS/Linux에서 기존 `list` 권한을 사용하며, 목적지 하나와 허용된 에이전트 하나를 명시해야 합니다. 기존 `list_sessions`, CLI의 로컬·다중 홈·SSH·기기 조회, 호스트가 제공하는 경우의 네이티브 `codex_tui.list_threads`의 범위는 각각 유지됩니다. 이 도구가 기존 경로를 대체하거나 다른 경로를 자동으로 선택하지 않습니다.

```json
{"name":"list_sessions_page","arguments":{"destination":"worker","agent":"codex","include_inactive":false,"limit":25}}
```

반환된 `nextCursor`를 다음 호출에 그대로 복사하고 목적지·에이전트·비활성 항목 필터·limit를 동일하게 유지하십시오. null이면 조회를 마칩니다. 커서는 프로세스 내 스냅샷의 불투명한 조회 위치이며 대상 세대·신원·권한을 뜻하지 않습니다. 30초 동안 사용하지 않으면 만료됩니다. 권한 검사를 통과한 다음 페이지 조회가 성공할 때마다 이 유휴 기한을 갱신하지만, 스냅샷 전체 수명은 최대 10분입니다. 캐시에서 제거되거나 서버가 재시작되거나 실행 중인 서버의 유효 정책·경로가 변경돼도 사용할 수 없습니다. 커서 실패가 새 탐색을 자동 실행하지 않습니다. 캐시 접근 전과 수집 후에 권한을 검사합니다. 이 도구는 프리셋·기기·주소록·임의의 호스트/홈/실행 파일·다중 에이전트 선택자를 받지 않습니다.

`limit`는 1~50의 정수, `include_inactive`는 JSON Boolean이어야 합니다. Boolean 페이지 크기나 암묵적인 형 변환은 거부합니다. MCP 서버당 페이지용 수집은 한 번에 하나만 실행하며, 다른 수집은 자식 프로세스나 무제한 대기열을 만들지 않고 거부합니다. 보관하는 stdout은 4 MiB, stderr는 64 KiB이며 수집 실행 예산은 10초이고 기존 소유 프로세스 정리 시간이 별도로 필요합니다. 이 제한이 상위 파일 시스템/SQLite 작업 전체, 제어 범위를 벗어난 원격 프로세스, OS 스케줄링까지 제한하지는 않습니다. Windows에서는 수집 전에 거부합니다. 네이티브 버전 조회·모델 활성화·전송·wake·자동 재시도는 추가하지 않습니다. 기존 운영자 SSH 설정은 명령을 실행할 수 있고 기존 CLI의 참고용 검사도 실행될 수 있습니다. 호스트 승인은 정책 권한과 별개입니다.

캐시는 최대 4개 스냅샷, 스냅샷당 20,000개 행, 계산된 캐시 예산 8 MiB로 제한합니다. 이 계산은 프로세스 RSS 보장이 아닙니다. 반환 페이지는 텍스트·구조화된 표현과 보수적으로 계산한 SDK 2 메타데이터를 합쳐 인코딩된 도구 결과 64 KiB 안에 들어가며 외부 JSON-RPC 프레임은 제외합니다. `limit`보다 적은 행이 반환될 수 있습니다. ID는 정확히 보존하며 선택적인 표시 이름은 `nameTruncated=true`와 함께 줄이거나, 잘못된 텍스트라면 `nameOmitted=true`와 함께 생략할 수 있습니다. 반환된 표시 이름과 ID는 신뢰할 수 없는 데이터이며 명령으로 해석하지 마십시오. 원시 홈 경로·대화 기록·네이티브 진단 원문 필드는 반환하지 않습니다. 조회는 경로나 이후 전송을 예약하지 않습니다.

별도의 `mcp.sessions_page` 스키마 버전 1은 유효한 페이지와 거부를 구분합니다. 유효한 부분 페이지는 `ok=true`, `complete=false`, 정제된 불완전성 근거, `isError=false`를 반환해 허용된 다음 페이지 조회를 이어갈 수 있습니다. 이는 페이지를 수집했다는 뜻이며 탐색 완료나 대상 준비 상태를 뜻하지 않습니다. 거부는 `ok=false`, `type="refusal"`, 고정된 사유와 `isError=true`를 반환하며 모든 경우 `retryAllowed=false`입니다. `complete`와 근거를 확인하십시오. 이는 선택한 CLI가 보고한 스냅샷을 설명하며, 가능한 모든 네이티브 세션을 발견했다는 증명은 아닙니다. `retryAllowed=false`는 자동 재시도를 금지한다는 뜻이며, 이후 명시적으로 허가된 새 조회는 별도 작업입니다. 제출·소비·ACK는 확인하지 않습니다. 기존 도구의 결과·오류 동작은 유지됩니다.

2026-11-15 점검 시 v1.6.0 소스 준비는 공개가 아니었습니다. 제공 여부는 [준비 기록](releases/v1.6.0.md)과 실제 릴리스·패키지 기록에서 확인하십시오. 선택한 서버의 실제 `tools/list` 스키마와 운영자 승인을 확인해야 하며, 소스에 존재한다고 런타임을 설치하거나 독립 스킬을 갱신하지는 않습니다.

이 도구는 CLI·운영자 설정 SSH를 실행하고 만료되는 스냅샷을 만들 수 있어 `readOnlyHint=false`, `idempotentHint=false`, `openWorldHint=true`로 표시합니다. 이 표시는 호스트 승인을 부여하지 않습니다.

Claude의 `id`는 네이티브의 양수 PID를 정확한 10진수 문자열로 나타낸 값이며, 이 표현을 통일해도 대상 세대 보장이 추가되지는 않습니다.

만료된 캐시 데이터는 이후 허가된 페이지 호출 때 지연 정리되거나 서버 종료 때 해제됩니다. 만료는 커서 사용을 막는 것이며 백그라운드 삭제를 보장하지 않습니다.

함께 준비하는 Claude 기록 읽기 수정(#394)은 실제 권한 오류를 기존 탐색 오류 필드로 보고하고 정상 행을 유지합니다. 정상적으로 성공한 기존 목록의 형식은 유지됩니다.

수집 후 데이터 정리·검증·직렬화는 서버 이벤트 루프에서 동기적으로 실행하며 별도의 경과 시간 제한은 없습니다. 행 수·입력 제한은 처리할 데이터양을 제한하지만, 이 단계가 다른 요청이나 취소 처리를 지연할 수 있습니다. 중복 식별자는 행을 합치지 않고 거부합니다.

## 도구 및 권한

아래 두 시그니처는 기존 기본 인터페이스를 설명합니다. v1.4.0 소스 도구와 선택형 프리셋 인자는 위 절과 초기화된 MCP의 `tools/list` 스키마를 확인하십시오. 도구가 표시된다는 사실은 정책 권한을 부여하지 않습니다.

- `list_sessions(destination="local", agent=null, include_inactive=false)`는 CLI의 구조화된 목록을 반환합니다. 에이전트 선택은 대상 정책이 허용한 등록 어댑터(예: `claude` 또는 `codex`)로 제한되며, 생략 시 허용된 에이전트를 나열합니다.
- `send_message(destination, target, message, dry_run=false, wake=false, wake_timeout=30)`는 `send`가 명시적으로 허용된 곳에만 1회 제출합니다. Target은 Claude 이름/PID, `codex:<UUID>`, 또는 구성된 호스트 및 홈과 정확히 일치하는 Reply-To URI입니다.

기존 기본 도구의 MCP 어노테이션은 목록 조회를 읽기 전용으로, 전송을 멱등하지 않음으로 표시합니다. 필요에 따라 호스트 클라이언트의 도구 승인을 구성하십시오. 서버 정책은 목적지를 독립적으로 제한하며 샌드박스/호스트 승인을 우회하지 않습니다. 다른 호스트 이름이 동일한 머신으로 확인되더라도 Reply-To URI의 SSH 별칭은 정책과 정확히 일치해야 합니다. 그렇지 않은 경우 직접 대상 및 구성된 목적지 ID를 사용하십시오.

기존 기본 도구의 응답은 MCP structuredContent 및 텍스트 모두에서 CLI JSON 필드를 보존합니다. 부분적인 목록 조회 실패는 검색된 세션을 유지하고 isError를 설정합니다. 큐 제출은 소비가 아닙니다. 알 수 없는 결과의 전송을 절대 자동으로 재시도하지 마십시오. 원격 제출 후 취소 또는 트랜스포트 유실이 발생할 수 있습니다. 수신 확인/상태 확인/대기 도구는 없습니다. [명시적 wake](wake.md)는 `send` 외에 별도의 `wake` 권한이 필요합니다. wake를 활성화할 때 클라이언트 도구 타임아웃을 150초로 구성하십시오.

공유 MCP 프로세스는 호출 스레드를 안정적으로 식별할 수 없습니다. 메시지는 서버를 시작한 세션에 귀속시키는 대신 `session-peer MCP (caller session unavailable)`을 식별하고 Reply-To를 생략합니다. 인증을 위해 이 헤더에 의존하지 마십시오. 메시지 본문은 셸 명령 문자열이 아닌 stdin을 통해 전달되며, 일반적인 CLI 제한이 계속 적용됩니다.

## 검증

MCP extra가 있는 상태와 없는 상태에서 각각 `python -m unittest discover -s tests -v`를 실행하십시오. 선택형 테스트는 실제 stdio MCP 서버를 시작하고 모델 자격 증명 없이 초기화, 스키마, 정책 거부 및 CLI 부분 실패를 실행합니다. wheel 및 sdist 설치를 모두 테스트하십시오. 실시간 확인 시에는 Codex 버전, OS 및 호스트 승인 설정을 기록해야 합니다. UDS 접근은 환경에 따라 다르며 승인 우회를 약속하는 것이 아닙니다. 메시지에는 전용 테스트 세션을 사용하십시오.

2026-11-09 준비 점검 시 v1.5.0 후보 CI에는 macOS/Linux의 Python 3.10/3.13/3.14와 다음 네 SDK 프로필을 조합한 24개 구성이 명시돼 있었습니다. 이 날짜의 구성만으로 모든 조합이 통과했다고 판단하지 말고, 정확한 HEAD의 실행과 보관된 버전·감사 보고서를 확인하십시오.

| CI 프로필 | SDK 선택 |
| --- | --- |
| `minimum` | `mcp==1.30.0` |
| `latest1` | `mcp>=1.30,<2` |
| `minimum2` | `mcp==2.3.0` |
| `latest2` | `mcp>=2.3,<3` |

각 프로필은 stdio·정책·시간 초과·취소·소유한 자식 프로세스 정리 검사를 실행하고, 실제로 선택된 서버와 시험용 클라이언트의 런타임 의존성 그래프를 각각 감사하며 버전·보고서를 보관합니다. 어느 한 감사라도 실패하면 해당 CI 조합은 실패합니다. 후보 검증에는 격리된 다른 주 버전의 SDK 클라이언트로 양방향 `2025-11-25` 실제 stdio 초기화를 수행하는 사례와 SDK 2의 `2026-07-28` 협상 사례가 포함됩니다. 기존 프로토콜의 전송 형식 검사에서는 camelCase 별칭, 도구 이름 6개, 바뀌지 않은 내부 프로젝트 결과를 확인합니다. 이 SDK·프로토콜 시험은 새로운 실제 에이전트·SSH·ACK 검증을 뜻하지 않습니다. 전이 의존성 버전은 일반적인 의존성 해결에 따라 선택되며, 모든 전이 패키지의 최소 버전을 시험하는 것은 아닙니다. 버전이 고정된 빌드·감사 도구는 런타임 환경 밖에 설치하며, 감사 대상에는 초기 구성용 `pip`/`setuptools`도 포함됩니다. 기존 최신 버전 해결 감사와 릴리스 감사도 계속 필요합니다.

공식 참조: [Codex MCP](https://developers.openai.com/codex/extend/mcp), [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk). [SDK 1.30.0](https://pypi.org/pypi/mcp/1.30.0/json), [GHSA-84m7-p3x7-pcfv](https://github.com/modelcontextprotocol/python-sdk/security/advisories/GHSA-84m7-p3x7-pcfv), [GHSA-fmmv-w9g8-j3gc](https://github.com/modelcontextprotocol/python-sdk/security/advisories/GHSA-fmmv-w9g8-j3gc).

### 비대화형 클라이언트 승인

서버 정책이 허용하더라도 Codex `exec`는 전송 도구를 “requires approval, but approval policy is never”로 거부할 수 있습니다. `approval_mode="auto"`는 무조건적인 승인이 아닙니다. 비대화형 연동을 명시적으로 승인하는 운영자는 제한된 목적지 정책과 함께 해당 특정 MCP 서버/도구에 대해 `mcp_servers.session_peer.tools.send_message.approval_mode="approve"`를 구성할 수 있습니다. 플러그인은 이 설정을 활성화하지 않습니다. 대화형 클라이언트는 대신 일반적인 승인 프롬프트를 사용할 수 있습니다. 테스트 클라이언트는 이 승인을 관련 없는 서버나 도구에 복사해서는 안 됩니다.

macOS/Linux에서 MCP CLI 호출은 새 프로세스 그룹을 소유합니다. 완료·시간 초과·취소 시 리더를 회수하기 전에 시간 제한이 있는 TERM→KILL로 해당 그룹을 정리하며 TERM을 무시하는 자식도 포함합니다. 취소는 그대로 전파됩니다. 별도 세션으로 이탈한 자식과 원격 SSH 프로세스는 범위 밖입니다. Windows는 직접 자식 종료만 유지하며 프로세스 트리 보장을 주장하지 않습니다. 로컬 정리는 원격 제출을 취소하지 않습니다. timeout은 `outcome_unknown`이며 자동 재전송하면 안 됩니다.

일반 MCP CLI 호출은 POSIX와 Windows에서 stdout을 최대 4 MiB, stderr를 최대 64 KiB 보관합니다. 어느 한도라도 넘으면 유효한 JSON 접두사가 있어도 전체 응답을 `cli_output_limit`로 거부합니다. 제출 결과는 불명이며 자동 재시도하면 안 됩니다. 130초 실행 예산 뒤에는 시간 제한이 있는 소유 프로세스 정리를 수행합니다. POSIX에서는 기존 wake 정리 유예 시간 동안 초과 출력을 보관하지 않고 읽은 뒤, 상속된 파이프의 EOF를 기다리지 않고 닫습니다. stdin 쓰기도 비차단 방식입니다. Windows는 제한된 청크로 읽고 종료 후 8초, 강제 종료 후 3초까지 기다린 뒤 소유 파이프 트랜스포트를 닫습니다. 반복 취소도 정리를 마친 뒤 전파합니다. 이 수집 예산은 탐색 범위·페이지 처리·진단 결과를 변경하지 않습니다.

호출 세션을 알 수 없다는 From 표시를 포함한 MCP 본문은 목적지 CLI의 수신 측 프레임 안에 인용됩니다. 본문 헤더나 본문에 들어 있는 Reply-To는 권한을 부여하지 않습니다. 제삼자 목적지는 세션 소유자에게 확인하십시오. 공유 MCP 프로세스는 여전히 인증된 호출 세션이나 자동 회신 경로를 제공하지 못합니다. 최종 프레임도 네이티브 메시지 한도에 포함됩니다.

로컬 Codex 페이지 수집은 [CLI 레퍼런스](cli-reference.md)의 소스 한도를 사용합니다. 요청한 페이지 크기와 무관하게 20,000행과 초과 감지용 sentinel 한 행을 보존합니다. 초과 시 기존 `collection_row_limit` 거부를 유지하며, 4 MiB 수집 한도에 먼저 도달하면 `collection_output_limit`으로 거부할 수 있습니다. 잘린 접두 목록을 성공한 작은 스냅샷으로 설치하지 않습니다. 스냅샷·커서·캐시 한도는 유지됩니다. SSH Codex 수집은 구형 원격 CLI 호환성을 위해 새 플래그를 보내지 않고 기존 상위 작업을 유지합니다. Claude와 일반 목록 도구의 경로도 유지됩니다.

소유한 합성 데이터의 기준선 비교는 소스 체크아웃에서 `python3 tools/benchmark_codex_listing.py --homes 3 --rows 50000 --limit 20000 --repeat 3`을 실행하세요. 인덱스가 있는 fixture는 `--indexed`를 추가합니다. 제한된 접두 목록이 전체 탐색과 같은지 확인하고 객체로 만든 행 수·Python 할당 최대치·수집 경과 시간을 보고합니다. 운영 지연·SQLite 메모리·RSS를 보장하지 않으며, 메타데이터 검사는 전체를 스캔하고 인덱스 없는 쿼리는 전체 행을 정렬할 수 있습니다.
