# 페어링된 기기 및 비공개 릴레이 (v1.0)

Abruption의 호스팅 Relay(`relay.abruption.dev`)는 2026-11-27에 종료했습니다. 접속 세션 발급과 연결 요청은 `410 Gone`을 반환합니다. 사설 TCP로 도달할 수 있으면 Direct를 사용하세요. 직접 운영하는 Relay도 사용할 수 있습니다. [종료 공지](https://github.com/abruption/session-peer/issues/413)

## 연결 설정 안내(명시적 선택)

`session-peer setup`은 설치를 변경하지 않고 로컬·SSH와 Relay 사용 방식을 안내합니다.
로컬·SSH는 표준 라이브러리 CLI만, Relay는 Unix Python 3.11 이상과 선택적 `[relay]`
의존성이 필요합니다. Node.js는 필요하지 않습니다. 의존성이 없으면 원래 관리자
명령이나 독립 CLI와 분리된 환경을 안내하며 설치 실행·관리자 전환은 하지 않습니다.
스킬·플러그인 설치는 런타임·호스팅 서비스 설치가 아니고 공개 가용성도 보장하지 않습니다.

```bash
session-peer setup
session-peer setup --mode local
session-peer setup --mode ssh --host worker
session-peer setup --mode relay --interactive --role receiver
session-peer setup --mode relay --interactive --role client --no-browser
```

양측에서 Relay 안내를 실행하면 초기화, 브라우저·코드 승인 로그인, 이름 등록,
정책·초대 파일 생성, 페어링을 각각 승인받습니다. 클라이언트 초기화 결과의 기기
식별자를 명시적으로 신뢰하고 현재 대상·실행 파일·홈 경로를 선택해 정책을 검토합니다.
기본 권한은 그 기기·대상 하나에 대한 `list`이며 `send`는 별도 선택입니다. 비공개
초대 파일은 10분 안에 안전하게 전달합니다. 등록은 페어링이 아니고 페어링은 에이전트
승인도 아닙니다. 시험 메시지는 보내지 않습니다.

화면 없는 환경에서는 `--action init|login|enroll|policy|invite|pair|ready`와 `--apply`로
각 작업을 승인하며 대상·기기·경로·라우트 옵션은 `--help`에 있습니다. `plan`, `targets`,
`--apply` 없는 정책 미리보기는 Store·키·DB·설정 기록을 초기화하거나 상태를 변경하지
않습니다. DB 조회는 디스크에 반영된 진단용 상태일 뿐 현재 권한의 증거가 아닙니다.
수신기 잠금·알려진 서비스 파일을 표시하지만 모든 서비스 발견을 보장하지 않으며
기존 서비스를 변경하지 않습니다. 정책은 비공개 새 0600 파일 생성 또는 동일 파일
재사용만 허용하고 다른 정책을 덮어쓰거나 권한을 넓히지 않습니다. 적용 전 대상을
다시 확인하되 이후 네이티브 세션이 같은 실체라는 보장은 아닙니다.
기존 신원·DB가 불완전하거나 활성 회전 키가 없으면 초기화를 승인해도 수동 복구가
필요하며 설정 도구가 재생성하지 않습니다.

비공개 `setup.json`에는 요청 전에 최초 등록 UUID·이름·서버·키 식별자와 전체 등록 요청을 저장합니다.
중단·응답 유실 후에는 같은 상태·이름으로 `enroll`을 명시적으로 재개합니다. 기존 API가
같은 작업을 확인하며 새 변경으로 바꾸지 않습니다. 의도·신원·페이로드(인증서 PEM 서식 포함)가 달라지면 네트워크 요청 전에 거부합니다.
로그인 만료 시 `login`을 다시 하되 UUID는 유지합니다. 초대 생성 결과가 불분명하면
운영자 확인을 기다립니다. 안내된 수신기 명령과 `--action receiver --apply`는 전경에서
Ctrl-C 또는 `--seconds`까지 실행합니다. 자동 시작·서비스·프로필을 설치하지 않으며
기존 launchd·systemd 관리는 별도입니다. `--action cancel --apply`, EOF, Ctrl-C는 설정
대기만 중단하고 완료된 등록·원 메시지를 취소하지 않습니다. 디렉터리 0700·파일 0600을
유지하고 기록·토큰·초대 비밀값을 공유하지 마십시오. 클라이언트 상태 확인은 인증된
probe·목록 메타데이터만 사용하며 소비·ACK·실행 승인·가용성의 증거가 아닙니다.
불확실한 메시지를 재전송하지 않으며 수동 명령도 그대로 사용할 수 있습니다.

이 선택형 Unix/Python 3.11+ 트랜스포트는 운영자가 정의한 Claude, Codex 또는 등록된 Antigravity 엔드포인트로 요청을 전달합니다. 일반적인 로컬/SSH 명령은 의존성 없는 상태로 유지됩니다. 이는 명시적인 CLI 워크플로이며, 모바일 애플리케이션, NAT 통과, WireGuard 터널 또는 자동 공용 서비스는 설치되지 않습니다.

수신자는 기기 인증 전 직접 연결을 최대 16개, Relay에 attach된 연결을 최대 2개 허용하며, 인증된 연결 8개와 별도로 관리합니다. TLS는 네트워크 및 스케줄링 지연을 포함해 2초 안에 완료해야 합니다. TLS 이후 클라이언트 인증서가 없는 초기 페어링 연결에는 단일 페어링 요청과 응답을 완료할 추가 2초가 주어지며, 인증된 요청의 제한 시간은 45초로 유지됩니다. 이 짧은 제한 시간은 정상적인 느린 연결도 거부할 수 있습니다. 유휴 또는 느린 TLS 직접 소켓 8개가 있어도 페어링된 직접 연결과 Relay 요청을 받을 여유가 남습니다. 그러나 직접 연결의 인증 전 슬롯 16개가 모두 차면 페어링된 직접 연결도 거부될 수 있고, 예약된 Relay 슬롯 2개도 포화될 수 있으므로 임의의 홍수 공격에서 가용성을 보장하지 않습니다. 초과 소켓과 수신자 종료가 시작된 뒤의 소켓에는 처리 태스크를 만들지 않습니다. 집계 입장 카운터는 신원 없이 거부 및 정리 실패를 보존하며, 명시적으로 켠 `receiver_admission` 이벤트는 고정 카운터와 허용 목록의 사유를 분당 최대 한 번 보고합니다. 애플리케이션 자동 재시도는 활성화되지 않습니다.

<a id="일회용-페어링-링크v13-후보"></a>

## 일회용 페어링 링크(v1.3.0)

아래 링크 방식은 v1.3.0부터 사용할 수 있습니다. 양쪽 기기가 새 `pairing-offer-v1` 프로토콜을 지원해야 합니다. 기존 비공개 초대장 파일 방식도 유지합니다. 기존 Unix Python 3.11+와 relay 추가 의존성을 사용하며 Windows 지원, 중계 서비스, 웹 페이지, 공개 수신 포트나 호스팅 서비스를 새로 제공하지 않습니다.

먼저 각 기기를 초기화하고 신뢰할 수 있는 경로로 공개 신원을 확인합니다. `device rotation-status`는 고정 기기 식별자와 현재 키 지문을 함께 표시합니다. 키 교체 후에는 두 값이 다를 수 있습니다. 수신 대상 정책은 별도로 검토해야 합니다. 페어링은 모든 세션의 접근 권한을 주거나 네이티브 CLI의 승인 절차를 바꾸거나 에이전트 실행을 승인하지 않습니다.

수신 기기에서 자신의 신원과 연결할 클라이언트의 현재 키를 명시적으로 확인한 뒤 제어 터미널에 링크를 표시합니다.

```sh
session-peer device offer --state /private/device-state \
  --peer-key CLIENT-CURRENT-64-HEX-KEY --direct PRIVATE-IP:3770 --show-link
```

긴 `session-peer://pair/v1#...` 링크를 비공개로 전달합니다. 클라이언트에서는 입력 내용이 표시되지 않는 터미널 안내에 붙여 넣습니다. 링크를 `--link` 뒤나 다른 명령 인자에 넣지 마십시오.

```sh
session-peer device pair --state /private/client-state --link --route direct
session-peer device offer-status --state /private/device-state --offer-id OFFER-UUID
session-peer device offer-cancel --state /private/device-state --offer-id OFFER-UUID
```

클라이언트는 자신의 현재 키가 초대에 지정된 키인지 확인하고, 상대 신원이나 연결 경로를 표시하기 전에 별도로 확인한 수신 기기의 현재 키 지문을 요구합니다. 입력이 일치한 뒤에만 양쪽 신원과 경로를 보여 주고 최종 확인을 받습니다. 신뢰하지 않은 화면 값을 그대로 복사하도록 유도하지 않지만, 사용자가 실제로 어디서 입력값을 얻었는지 증명하지는 못합니다. 링크에 적힌 신원만으로 상대를 신뢰하지 않습니다. 신뢰 등록과 네트워크 접속은 확인 뒤에 이루어지며, 수신 기기도 초대 생성 시 확인받은 클라이언트 신원을 DB 트랜잭션 안에서 다시 검사합니다. 제어 터미널을 사용할 수 없으면 입력을 노출하거나 자동 승인하는 대신 거부합니다. 설정 안내의 링크·비공개 파일 선택도 같은 확인 절차를 사용합니다. 자동화에는 기존 파일 명령을 계속 사용할 수 있습니다.

클라이언트의 고정 식별자와 키 세대는 정확히 일치하는 기존 활성 키 등록에서 가져옵니다. 처음 보는 키라면 키 지문과 세대 0을 사용합니다. 이미 보류·이전·철회 상태인 키를 새 키로 취급하지 않습니다. 필요한 기존 등록이 없는 교체된 수신·클라이언트 키는 이 방식에서 거부합니다. 지문을 입력하는 것만으로 다른 고정 식별자의 권한을 만들 수 없습니다. 필요한 경우 기존의 신뢰할 수 있는 파일·복구 절차를 사용하고 개인 키나 기기 상태를 복사하지 마십시오.

### 만료·취소와 중단 후 확인

페어링 제안(offer)에는 256비트 비밀값이 있으며 수신 기기의 시스템 시계 기준 10분 후 만료됩니다. 지정한 현재 키 하나에만 연결됩니다. 상태는 open, reserved, consumed, cancelled, expired입니다. 예약, 인증된 초대별 확정, 취소와 만료는 수신 기기 DB에서 직렬 처리합니다. 다른 초대가 보류 등록을 가로채거나 이미 페어링된 기기를 보류 상태로 되돌릴 수 없습니다. 취소는 해당 초대가 만든 보류 신뢰만 제거하며 기존 키 등록이나 완료된 페어링은 철회하지 않습니다. 완료 후에는 해당 기기에서 기존의 명시적 `device revoke --peer RECEIVER-OR-CLIENT-PRINCIPAL` 명령으로 신뢰를 철회합니다.

중단된 확정 결과는 제안 ID, 보호된 링크 내용 해시, 수신 기기 식별자·키와 현재 클라이언트 키가 모두 일치하는 저장 기록이 있어야 다시 확인할 수 있습니다. 일치하는 기록 없이 입력한 만료 링크는 네트워크 접속 전에 거부합니다. 만료 후에는 인증된 확정 요청으로 이미 완료된 결과만 확인할 수 있으며, 준비를 다시 하거나 제안을 연장하거나 철회를 취소하지 않습니다. 수신 기기가 결과를 정리한 뒤에는 상대를 페어링된 상태로 알고 있더라도 해당 제안의 완료를 정확히 확인할 수 없습니다. 이번 구현은 과거 결과 재구성이나 기간이 지난 복구 명령을 제공하지 않습니다. 양쪽 상태를 보존하고 운영자와 명시적인 복구 계획을 세우십시오. 무작정 키를 철회하면 복구가 더 어려워질 수 있습니다. 네이티브 메시지를 보내거나 자동 재전송하지 않습니다.

생성은 분당 5개, 활성 제안은 8개로 제한합니다. 준비 요청은 전체 분당 32회, 제안별 분당 8회로 제한하고 실패한 추측도 제한 횟수에 포함합니다. 전체 제한은 기존 비공개 파일 페어링에도 적용합니다. 한도에 도달하면 거부된 시도 때문에 기록이나 제한 기간을 더 늘리지 않습니다. 알 수 없는 ID마다 새 상태를 만들지 않습니다. 종료 결과는 7일 보관하며 전체 제안은 1,024개로 제한합니다. 정리할 때 제안 메타데이터와 초대장 행을 함께 제거합니다. 인증 전 부하를 포함해 제한 때문에 정상 페어링도 일시적으로 거부될 수 있습니다. 이미 페어링된 네이티브 요청에는 이 준비 제한을 적용하지 않습니다. 이는 자원 제한이지 신원·전달 증거가 아니며 수신 기기의 시계가 신뢰할 수 있다는 전제입니다. 신뢰 상태 변경 직전에 만료를 검사하되 영구 저장 완료는 그 뒤일 수 있습니다. 클라이언트 시계 오차로 더 일찍 거부될 수도 있습니다.

클라이언트의 정확한 작업 기록도 1,024개로 제한하며 조용히 축출하지 않습니다. 한도에 도달해도 기존의 일치하는 기록은 계속 확인할 수 있습니다. 초기 구현은 클라이언트 기록의 자동 정리나 명시적 정리 명령을 제공하지 않습니다. 수신 결과와 달리 7일 후에도 남으므로 언젠가 새로운 링크를 통한 페어링이 거부될 수 있습니다. 새 기록은 `pairing_intent_capacity`로 거부하여 결과 확인의 근거를 보존합니다. 업그레이드 전 파일 방식의 보류 등록은 유효한 초대 하나, 인증서, 활성 키와 만료 시각으로 소유 관계를 증명할 수 있을 때만 이어받습니다. 모호하거나 증명할 수 없는 유효한 보류 상태는 보존한 채 거부하고 운영자가 확인하도록 하며 다른 초대에 조용히 넘기지 않습니다. 확실히 만료된 보류 신뢰는 트랜잭션 안에서 정리할 수 있으나 키 등록은 유지하고 페어링·철회 상태의 기기는 제거하지 않습니다. 다른 유효한 파일 초대로 보류 예약을 넘겨받을 수 없어 초대를 바꾸려면 만료까지 기다려야 할 수 있습니다. 거부를 우회하려고 기기 DB를 지우거나 원래 메시지를 재전송하지 마십시오.

설정 안내가 신원 확인 뒤 중단되면 비공개 설정 기록에 DB 생성 전부터 공개 제안 ID가 남습니다. 생성되지 않았음이 확정된 거부는 다시 시도할 수 있습니다. 결과가 불확실하면 아래의 명시적 설정 상태 조회·취소를 사용합니다. ID 옵션을 생략하면 저장된 ID를 사용합니다. 기록이 없다는 것은 미생성의 증거가 아닙니다. 결과가 정리됐을 수도 있으므로 알 수 없음으로 표시합니다. 상태 조회 후에도 로컬 대기 상태를 유지하며, 이력을 찾을 수 없는 저장 ID를 명시적으로 취소하면 로컬 대기만 끝내며 원격 권한이나 페어링 신뢰를 철회하는 동작은 수행하지 않습니다. 반환한 ID는 새로 명시적으로 확인한 생성 작업이 교체하기 전까지 현재 기록에 남으며 영구 감사 기록은 아닙니다. 확인된 활성 제안은 명시적으로 취소할 때까지 보류하고 보관된 종료 결과는 해당 작업을 정리합니다. 다른 ID로 해제하지 않습니다. 수동 표시 중 잡힌 오류도 상태 조회·취소에 쓸 공개 ID를 반환하지만 프로세스 장애에도 남는 것은 설정 안내의 기록뿐입니다. 새 제안을 자동 생성하거나 비밀값을 다시 표시하지 않습니다.

복원·격리 상태는 만료 정리, 결과 삭제나 횟수 기록 전에 복구 차단을 적용합니다. 그 상태의 제안 조회는 과거 진단 자료이며 현재 권한이 아니므로 설정 작업을 해제하는 근거로 쓰지 않습니다. 차단 중에는 페어링 변경과 취소를 거부합니다. 복구는 별도의 명시적 절차입니다.

```sh
session-peer setup --mode relay --state /private/device-state --action offer-status --offer-id OFFER-UUID --apply
session-peer setup --mode relay --state /private/device-state --action offer-cancel --offer-id OFFER-UUID --apply
```

### 위협 모델과 비밀값 취급

별도 연결 중개 서버나 짧은 숫자 코드는 사용하지 않습니다. 크기가 제한된 전용 URI에는 기존 초대장과 지정한 공개 키가 들어갑니다. 브라우저에서 열거나 가져오지 않으며 OS URL 처리기도 설치하지 않습니다. 링크는 자격 정보입니다. URI의 `#` 뒤에 담겨 있어도 터미널 녹화, 클립보드·브라우저 기록에 남을 수 있습니다. 주소 표시줄, 로그, 분석 도구, 신뢰할 수 없는 참여자가 있는 대화나 이슈에 붙여 넣지 마십시오. 일반 JSON, 진단과 설정 기록에는 링크나 원시 비밀값을 넣지 않습니다. 비공개 작업 기록에는 보호된 해시와 공개 신원 정보만 남길 수 있습니다.

기존의 인증서 고정 방식 종단 간 TLS와 클라이언트 개인 키 소유 증명은 그대로 필요합니다. 침해된 중간 서버는 연결 메타데이터를 관찰하거나 지연·재생·서비스 거부를 할 수 있지만 기기 개인 키나 에이전트 메시지 평문을 받지 않습니다. 수신 인증서를 바꾸면 별도 지문 확인에서 거부됩니다. 정상 링크가 유출되어도 다른 클라이언트 키를 승인하지 못합니다. 지정한 공개 인증서를 아는 공격자는 예약을 시도해 서비스를 방해할 수 있지만 키 소유 증명이나 원래 대상 접근 권한을 얻지는 못합니다. 기기·개인 키 또는 신원 확인 경로의 침해는 이 보호 범위 밖입니다. 호스팅 가용성, 소비·ACK 또는 정확히 한 번 처리에 대한 새 보장은 하지 않습니다.

## 연결 실패 진단과 안전한 연결 재시도

`no_authenticated_route`는 `retryAllowed:false`, `consumptionConfirmed:false`를 유지합니다. `routeFailures`는 경로별 마지막 `stage`, 허용 목록의 `reason`, `attempts`를 표시합니다. 제한된 `attemptHistory`는 각 시도의 단계·사유·`elapsedMs`를 보존하며 HTTP 거부에는 `httpStatus`, WebSocket 종료에는 `closeCode`와 `closeSource`(수신 또는 송신)가 포함될 수 있습니다. 제어, 입장, 업그레이드, attach, 피어 TLS 및 probe 실패를 구분하되 URL·자격증명·원문 예외·메시지 본문은 기록하지 않습니다. 두 번째 연결이 성공하면 `setupDegraded:true`, `setupAttempts:2`, `setupFailureHistory`가 표시되며 깨끗한 안정성 통과로 계산하지 않습니다.

**WebSocket 업그레이드 전 제어·입장 시간 초과**에만 0.5초 후 한 번 더 Relay에 연결합니다. attach, 피어 TLS 및 probe 시간 초과는 재시도하지 않습니다. WebSocket 업그레이드 시간 초과도 101 응답이 유실되었더라도 오리진에서 이미 수신자를 페어링했을 수 있어 재시도하지 않습니다. 새 입장 티켓과 채널을 사용하며 사용된 티켓이나 에이전트 메시지를 재전송하지 않습니다. HTTP 거부, 인증/인증서 오류, 알 수 없는 실패도 재시도하지 않습니다. 직접 연결이 선택되면 Relay 시도는 취소될 수 있습니다. 제출 후 응답 손실은 여전히 `unknown`이며 재전송이나 경로 전환을 하지 않습니다. 이 제한된 완화 조치가 공개 경로 장애 해결을 입증하지는 않습니다. 수락 조건을 완료 처리하기 전에 배포 후 실제 ACK와 장시간 검증을 다시 통과해야 합니다.

수신자는 정제된 `relay_connection_failed` 경고를 stderr에 분당 최대 한 번 출력합니다. 정상 유휴 만료로 보이는 종료는 실패 경고와 분리합니다. `device serve --diagnostic-events`와 `relay serve --diagnostic-events`를 명시적으로 사용하면 방·attach·종료 단계, 소요 시간, 허용 목록의 사유·종료 코드만 stderr에 기록합니다. 기본값은 꺼짐이며 기기 신원, 방 이름, URL, 헤더, 자격증명, 본문은 기록하지 않습니다. Relay 지표에는 방 열림·페어링, 각 레그의 attach 전송 및 만료 카운터가 추가됩니다. attach 전송은 클라이언트 수신의 증명이 아닙니다. 수신자 관점의 `idle_expiry_like`는 서버 원인의 확증이 아닙니다.

Relay 지표는 수신자 선착·클라이언트 선착 방을 구분합니다. `receiverWsAgeMs`는 수신자 대기 시간이지 연결 생존의 증거가 아닙니다. 정체된 레그로 추정하기 전에 방 페어링과 수신자의 `attach_received`·피어 TLS 이벤트 시각을 대조해야 합니다.

`stream_close.closeCode`는 원격에서 수신한 종료 코드입니다. `1006`은 종료 프레임을 받지 못했다는 뜻이며 레그 정체 가능성을 시사합니다. `peer_closed`는 상대 레그가 끝나 Relay가 이 레그를 닫은 경우, `remote_going_away`는 Relay의 닫기 요청 없이 원격 엔드포인트가 1001을 보낸 경우입니다. `receiverRoleBusy`·`clientRoleBusy`는 같은 방에서 거절된 중복 레그 수이며, 수신자 값이 늘면 수신자가 재연결하는 동안 Relay가 이전 레그를 아직 붙잡고 있을 수 있습니다.

명시적으로 켠 Relay·수신자 수명주기 이벤트에는 `eventTimeUtcMs`(UTC Unix 밀리초)가 포함됩니다. 클라이언트는 Relay 연결 시도마다 임의 UUIDv4 `attemptId`를 새로 만들고 성공 결과 또는 시도별 실패 메타데이터에 기록합니다. 새 Relay는 이 ID를 페어링된 방 이벤트에 기록하고 새 수신자에게 attach 알림으로 전달합니다. 수신자의 `attach_received`·peer-TLS 이벤트에도 같은 ID가 남습니다. 이 ID는 신원·방 이름·요청 ID·메시지 내용에서 파생되지 않으며 인가나 재전송 안전성을 바꾸지 않습니다. 실패를 귀속하려면 정확한 `attemptId`가 Relay 방 하나와 수신자 레그 하나에만 대응하는지 확인하고 시계 오차를 고려해 UTC 시각을 대조하십시오. 이벤트가 없거나 중복되거나 구버전 레그라면 시각·집계값만으로 추정하지 말고 `unattributed`로 기록하십시오.

공개 경로 정체가 재발하면 명시적으로 켠 Relay의 `stream_close` 이벤트에서 각 레그의 `ingressFrames`/`ingressBytes`, `egressCompletedFrames`/`egressCompletedBytes` 및 첫·마지막 UTC 프레임 시각을 비교할 수 있습니다. 이는 암호화된 WebSocket 프레임 수이지 메시지 수가 아닙니다. 송신 완료는 Relay의 소켓 send가 반환됐다는 뜻일 뿐 Cloudflare·수신자·TLS·애플리케이션이 바이트를 소비했다는 증거가 아닙니다. 같은 방·`attemptId` 아래 두 역할을 비교한 뒤 수신자 이벤트와 대조하십시오. 이벤트가 없거나 매칭이 모호하면 `unattributed`로 유지합니다. 카운터만으로 Cloudflare·OCI·중간 홉의 귀책을 정할 수 없습니다. 메타데이터 시각과 프레임 크기만으로도 활동이 드러날 수 있으므로 opt-in 로그를 비공개·한정 보존하십시오.

1초 이상 열려 있던 대기 방이 Relay에 의해 정상 종료되면 수신자는 백오프를 늘리지 않고 0.5초 뒤 다시 연결합니다. 그 밖의 실패와 1초 안에 닫힌 방은 계속 최대 5초까지 지수 백오프합니다. Relay 레그는 양쪽 모두 10초 WebSocket ping 간격·제한을 사용하므로 정체된 레그를 약 40초가 아닌 약 20초 안에 감지합니다. 이는 재연결 공백을 줄일 뿐 정체된 네트워크 경로를 고치지는 않습니다.

### macOS Direct 리스너 확인(#341)

이 절은 v1.3.2에 공개된 Direct 리스너 진단을 설명합니다. `device serve` 시작 시의 `ready:true`는 로컬 리스너 구성만 확인합니다. 이번 변경은 `directReadyConfirmed:false`를 추가하며, 이전 수신기는 이 필드를 생략할 수 있습니다. TCP 연결, 시작 준비 상태, 피어 TLS 성공은 각각 별도의 관측입니다. TLS 핸드셰이크는 아직 인증되지 않은 페어링 초기 연결일 수 있으므로, 그 자체로 페어링·네이티브 대상 접근·ACK를 증명하지 않습니다. 기존 페어링 설정의 준비 확인은 인증된 probe/list 요청을 사용합니다.

`--diagnostic-events`를 사용하면 이번 변경은 `direct_transport` 수명주기 기록을 출력합니다. `phase`는 TCP 콜백 진입 시 `accepted`, 핸드셰이크 성공·실패 시 `peer_tls`입니다. 상한이 있는 수신기별 누적 카운터는 `accepted`, `tlsCompleted`, `tlsFailed`입니다. 단조 시계를 기준으로 단계마다 60초에 최대 한 번, 분당 최대 두 번 기록하며, TLS 성공과 실패는 같은 단계의 제한을 공유합니다. 정상 종료 시에는 0회도 포함한 `summary` 스냅샷의 기록을 한 번 더 시도하며, 종료를 반복해도 다시 출력하지 않습니다. 이는 종료 시점의 스냅샷이며 주기적인 상태 알림이나 손실 없는 이벤트 이력은 아닙니다. 연결 수락 거부, 미완료·취소된 핸드셰이크, 카운터 상한 때문에 수치가 서로 일치하지 않을 수 있습니다. 최선 노력 방식의 Direct 기록에는 엔드포인트 주소·피어 ID·메시지 데이터·예외 원문을 포함하지 않습니다. 기록이 없다는 사실만으로 연결이 수락되지 않았다고 단정할 수 없습니다.

방화벽 알림을 허용하기 전인 2026-10-27의 격리된 페어링 시험에서는 Homebrew Python 3.14.9 수신기를 사용할 때 양방향 모두 클라이언트가 TLS 단계까지 진행했지만 `peer_tls/timeout`을 반환했으며, 명시적으로 시험한 `0.0.0.0`도 해결책이 되지 않았습니다. 한 Mac의 python.org Python 3.13.7 수신기는 다른 Mac과 실제 페어링·인증된 probe를 완료했습니다. 반대 방향은 별도로 선택한 단기 private TCP 중계기로 loopback TLS 수신기에 연결했을 때만 성공했습니다. 이 중계기는 TLS 종단 처리를 수행하지 않고 TLS 바이트를 해석하지 않은 채 전달했습니다. 각각 다른 시험 구성이며 일반적인 지원 보장이나 macOS·Tailscale·Python의 원인 확정이 아닙니다. 관측 범위는 [#341](https://github.com/abruption/session-peer/issues/341)을 참고하십시오.

사용자가 `Python.app`의 들어오는 연결을 허용한 뒤, 두 Mac 모두 이전에 실패했던 공개 v1.3.1의 Homebrew Python 3.14.9 런타임·tailnet 바인딩 주소·기기별 동일 포트에서 Direct 페어링과 인증된 probe를 완료했습니다. 새 시험 신원을 사용했으며 중계기·대체 인터프리터·네이티브 호출은 사용하지 않았습니다. 이 전후 비교는 이번 사례의 원인이 macOS 애플리케이션 방화벽의 승인 대기 상태였음을 뒷받침합니다. 진단 PR이 네트워크 경로를 고친 결과는 아닙니다.

[Apple의 방화벽 안내](https://support.apple.com/en-euro/guide/mac-help/mh34041/27/mac/27)는 알림에 응답하기 전까지 들어오는 연결 시도가 거부된다고 설명합니다. 의도한 수신기를 실행하다 이 창이 나타나면 소유자가 실제 Python 애플리케이션을 확인하고 허용 여부를 명시적으로 결정해야 합니다. 방화벽, 선택한 private 바인딩, 인증서를 고정한 TLS와 수신 정책은 유지하십시오. 이 권한은 네이티브 에이전트 접근을 허가하지 않습니다.

실제 실행 중인 Python 이미지·배포판, macOS 버전, Tailscale 버전·배포 형태, 바인딩 주소, 자기 연결인지 원격 연결인지 기록하십시오. 방화벽 허용 표시만으로 전체 연결의 준비를 보장하지 않습니다. 리스너를 자동으로 `0.0.0.0`으로 넓히거나 방화벽·접근 정책·런타임을 바꾸지 말고, 중계 구성이 지원된다고 추정하지 마십시오. 불확실한 페어링 후에는 `pending` 상태와 `retryAllowed:false`를 유지하십시오. 별도 시험 환경의 결과는 해당 상태를 재시도하거나 지울 권한이 아닙니다.

기록 수에는 상한이 있지만, 기존의 동기식 stderr 로거는 출력 대상이 막혔을 때 강제 시간 제한을 두지 않습니다.

## 설치

양쪽 기기 모두 격리된 환경에서 PyPI의 session-peer v0.9.0 이상을 설치합니다:

```sh
python3 -m venv ~/.local/share/session-peer-relay/venv
~/.local/share/session-peer-relay/venv/bin/pip install 'session-peer[relay]'
```

릴레이 extra는 v0.9.0부터 PyPI에서 제공됩니다. 패키지 발행은 호스팅 Relay의 가용성을 보장하지 않습니다. 아래에 표시된 설치된 `session-peer` 실행 파일을 사용하십시오. 관리 명령(`device`/`relay`)은 JSON을 출력합니다. 패키지 버전이 서로 다른 Python 환경을 혼용하지 마십시오.

## 신원, 정책 및 페어링

각 엔드포인트에서:

```sh
session-peer device init --state /private/device-state
```

반환된 `device`는 해당 기기의 공개 인증서 지문입니다. 각 기기는 자체 개인 키를 유지합니다. 해당 키를 릴레이나 다른 엔드포인트로 절대 복사하지 마십시오. 새로운 비공개 상태 디렉터리(0700)를 사용하십시오. 사용자 데이터를 조용히 chmod하는 대신 기존의 안전하지 않은 파일/디렉터리를 거부합니다. 이 데이터베이스는 session-peer 자체의 기기 저널이며, Codex 대화 DB나 온톨로지 볼트 DB가 아닙니다.

수신 머신에서 0600 정책 파일을 생성합니다. 클라이언트 지문, 에이전트 대상 및 홈을 독립적으로 조회한 값으로 바꿉니다. 예를 들어:

```json
{
  "targets": {
    "review": {
      "agent": "codex",
      "target": "codex:FULL-THREAD-UUID",
      "codexHome": "/home/alice/.codex",
      "codexBin": "/home/alice/.local/bin/codex"
    }
  },
  "peers": {
    "CLIENT-64-HEX-FINGERPRINT": {
      "capabilities": ["list", "send"],
      "targets": ["review"]
    }
  }
}
```

Claude 바인딩은 `agent: claude`와 홈 없는 정확한 세션 이름/PID를 사용합니다. Antigravity 바인딩은 `agent: antigravity`, `target: antigravity:UUID` 및 `antigravityHome`을 사용합니다. 먼저 [해당 브리지 절차](antigravity.md)를 사용하여 TUI를 등록하십시오. 수신자는 이러한 에이전트 세션을 소유한 계정으로 실행됩니다. 단지 다른 사용자의 세션에 접근하기 위해 수신자를 루트로 실행하지 마십시오.

페어링은 기기 키 소유를 증명합니다. **이는 네이티브 에이전트 접근 권한을 부여하지 않습니다**: 수신 정책이 지문, 작업 및 대상 별칭을 별도로 허용해야 합니다. 피어는 실행 파일, 홈, wake 플래그, SSH 목적지 또는 임의의 네이티브 명령 인자를 제공할 수 없습니다. 정책 변경은 수신자를 재시작한 후에 적용됩니다. 제한: 구성된 대상 8개 및 정책 기기 128개.

launchd나 systemd로 시작한 수신자는 로그인 셸이 아닌 서비스 관리자의 최소 `PATH`를 물려받습니다. macOS/Linux Codex 대상은 대상 TUI가 쓰는 `codex` 디렉터리를 수신기 서비스의 `PATH`에 넣거나(예: launchd `EnvironmentVariables.PATH`, systemd `Environment=PATH=...`), 운영자 소유 바인딩의 `codexBin`을 `/opt/homebrew/bin/codex`처럼 `codex`로 끝나는 절대 경로로 지정할 수 있습니다. 수신자는 기동 시 실행 가능한 일반 파일을 검증하고 심볼릭 링크를 실제 대상으로 해석합니다. Unix Codex에는 `codexPython`을 사용하지 않습니다. 기존의 활성 writer 및 홈 검사는 그대로 적용됩니다. 실제 전송 전에 같은 수신기 환경에서 `send --dry-run`으로 확인하십시오. 실행 파일이 없으면 제출 전에 `codex_executable_not_found`로 거부합니다. 결과가 unknown인 전송은 자동 재시도하지 마십시오.

## 네이티브 Windows Codex용 WSL 수신자

같은 Windows 워크스테이션에서 Codex 세션과 CLI가 네이티브로 실행될 때 수신자는 WSL2에서 실행합니다. 페어링된 피어가 아니라 운영자 정책이 마운트된 상태 홈과 실행 파일을 모두 고정합니다:

```json
{
  "targets": {
    "windows-review": {
      "agent": "codex",
      "target": "codex:FULL-THREAD-UUID",
      "codexHome": "/mnt/c/Users/alice/.codex",
      "codexBin": "/mnt/c/Users/alice/AppData/Local/Programs/OpenAI/Codex/bin/codex.exe",
      "codexPython": "/mnt/c/Python313/python.exe"
    }
  },
  "peers": {
    "CLIENT-64-HEX-FINGERPRINT": {
      "capabilities": ["list", "send"],
      "targets": ["windows-review"]
    }
  }
}
```

`codexHome`은 로컬 Windows 드라이브에 마운트된 절대 WSL 경로입니다. `codexBin`과 필수 항목 `codexPython`은 각각 `codex.exe`, `python.exe`라는 이름의 절대 경로이며 운영자가 관리하는 실행 가능한 일반 파일이어야 합니다(심볼릭 링크 금지). 인터프리터에는 Microsoft Store 실행 별칭이 아닌 설치된 네이티브 Windows Python 3.9+를 지정합니다.

고정 인자의 `/usr/bin/wslpath`로 경로를 변환하고 자체 standalone 코드를 네이티브 Python으로 스트리밍합니다. 셸 명령은 만들지 않습니다. Windows SQLite/WAL과 writer 잠금은 네이티브 Python이 확인하며 유일한 소유자·동일 사용자 SID·프로세스 생성 시각·Codex 실행 파일 신원을 검증합니다. Linux SQLite로 Windows DB를 열거나 writer 검사를 우회하지 않습니다. 비활성·모호·검사 불가능한 writer는 거부합니다. 기존 WSL 정책에도 `codexPython`을 추가해야 하며 누락·잘못된 인터프리터는 `native_windows_python_required` 또는 `invalid_codex_python`으로 거부합니다.

Linux/macOS 대상은 `codexPython`을 생략하고 위와 같이 `codexBin`을 선택적으로 설정할 수 있습니다. Windows 클라이언트는 일반 로컬 CLI를 계속 사용합니다. 성공한 제출도 `consumptionConfirmed: false`이며 소비는 별도의 실제 응답으로 확인해야 합니다. 정책이나 수신자를 갱신해도 기존 unknown 전송을 자동 재시도하지 마십시오.

네이티브 로컬 CLI 지원이 모든 Windows SSH 셸 지원을 뜻하지는 않습니다. 소스 스트리밍 SSH에는 동작하는 python3와 POSIX 호환 원격 셸이 필요하며 Windows Store 실행 별칭만으로는 부족합니다. 네이티브 CLI를 로컬에서 사용하거나 Python이 설치된 WSL SSH 엔드포인트를 사용하십시오.

직접 수신자를 시작합니다(기본값은 루프백이며, 다른 머신을 위해 연결 가능한 사설 인터페이스를 선택하십시오):

```sh
session-peer device serve --state /private/device-state \
  --policy /private/receiver-policy.json --bind PRIVATE-IP --port 3770 --seconds 3600
session-peer device invite --state /private/device-state \
  --direct PRIVATE-IP:3770 --out /private/invitation.json
```

신뢰할 수 있는 채널을 통해 초대장을 클라이언트의 비공개 파일로 전송한 후, 10분 이내에 실행합니다:

```sh
session-peer device pair --state /private/client-state \
  --invite /private/invitation.json --route direct
```

초대장에는 일회용 시크릿과 고정된 수신자 인증서가 있습니다. 보류 중인 페어링은 동일한 기기 키를 증명하여 유실된 커밋 응답을 조정할 수 있습니다. 인증서 대체는 실패합니다. 페어링 후에는 초대장 파일을 삭제하십시오. 시크릿이 포함되어 있습니다. IPv6 직접 주소는 `[address]:port` 형식을 사용합니다. 직접 접근에는 TCP 연결 가능성이 필요합니다. 자동 라우터, 방화벽, VPN 또는 NAT 구성은 제공되지 않습니다.

## 비공개 릴레이 프로비저닝

신뢰할 수 있는 관리 머신에서:

```sh
session-peer relay provision --out /private/new-room --room personal
```

이렇게 하면 `accounts.json`(입장 해시), `receiver.token`, `client.token`이 생성됩니다. 각 토큰은 0600 파일로 보관하십시오. 릴레이 서버에는 해시만 설치됩니다. 수신자/클라이언트 입장 토큰은 비공개 기기 신원 키와 별도로 배포하십시오. 토큰은 릴레이 입장을 제어하며, 내부의 고정된 TLS가 페어링 및 네이티브 접근을 독립적으로 제어합니다. 릴레이는 엔드포인트 개인 키를 절대 가져가지 않습니다.

```sh
session-peer relay serve --accounts /private/accounts.json \
  --bind 127.0.0.1 --port 3769 --seconds 3600
```

영구적인 Linux 호스팅의 경우, wheel을 `/opt/session-peer-relay/venv`에 설치하고, 해시를 `/etc/session-peer-relay/accounts.json`에 저장하며, 검토된 [systemd 템플릿](../../deploy/examples/static-account/session-peer-relay.service)을 맞게 수정하십시오. 활성화하기 전에 `systemd-analyze verify`로 검증하십시오. 이 템플릿은 동적 사용자, 권한 없음, 접근 불가능한 홈 디렉터리, 읽기 전용 시스템, 비공개 임시 디렉터리 및 명시적 리소스 제한으로 실행됩니다. 이는 네이티브 수신자가 아닌 **블라인드 릴레이**를 위한 것입니다. 후자는 에이전트 소유의 런타임 경로와 소켓이 필요합니다.

루프백 릴레이를 전용 호스트 이름의 HTTPS/WSS 역방향 프록시 뒤에 둡니다:

```caddyfile
relay.example.com {
    reverse_proxy 127.0.0.1:3769
}
```

이 예제는 기존 프로덕션 Caddyfile을 다시 로드하라는 지침이 아닙니다. 배포 환경의 기존 인증서/DNS 정책을 사용하고, 정확한 diff를 검증하며, 기존 WebSocket 사용자를 확인하고, 롤백을 계획하십시오. 다시 로드/엣지 업데이트로 인해 연결이 끊어질 수 있습니다. URL/쿼리에는 어떤 토큰도 들어가서는 안 됩니다. 헤더/본문 디버그 로그를 피하십시오. 프록시는 IP, 호스트 이름 및 입장 메타데이터를 볼 수 있지만, 애플리케이션 메시지와 페어링 시크릿은 엔드포인트 TLS1.3 내에 유지됩니다. 외부 TLS 검증을 비활성화하지 마십시오.

`--relay wss://relay.example.com/v1/connect` 및 `--admission-file /private/receiver.token`으로 수신자를 시작한 다음, 해당 `--relay` URL(및 선택적으로 `--direct`)을 사용하여 초대장을 생성합니다. 클라이언트는 `--route relay` 및 `--admission-file /private/client.token`을 사용하여 페어링할 수 있습니다. 일반 텍스트 `ws://`는 격리된 테스트를 위해 루프백으로 제한됩니다. 수신자 준비 완료 출력은 로컬 리스너를 확인하는 것이며, `relayReadyConfirmed: false`는 의도적으로 엔드투엔드 릴레이 준비 완료를 주장하지 않습니다.

## 페어링된 기기 일괄 조회

`list --paired`를 실행하면 지정한 기존 비공개 상태 디렉터리에 페어링된 수신 기기 여러 대에 접속합니다. 로컬 세션은 제외합니다. 기기 한 대를 조회하려면 `list --device`를 사용하세요. 일반 `list`와 `--all`의 범위는 기존과 같습니다.

```sh
session-peer list --paired --device-state /private/client-state --device-route direct --json
```

각 수신 기기가 자체 목록 조회 정책을 적용합니다. 결과는 허용된 대상 별칭을 기기와 경로별로 묶어 표시합니다. `--agent`로 필터링하세요. `--device-route`는 `auto`, `direct`, `relay`를 지원합니다. `--relay-admission-file`은 공통 릴레이 주소에만 사용하세요. 저장한 로그인 정보로 조회하려면 단일 기기 조회를 사용하세요. 이 명령은 페어링, 로그인, 전송, 깨우기를 실행하지 않습니다.

최대 16대를 한 번에 2대씩 조회합니다. 기기별 10초, 전체 30초, 정리 2초의 한도가 적용됩니다. 기기당 최대 256개 세션을 표시하며 JSON 출력은 256 KiB로 제한합니다. 조회 실패나 누락이 있으면 `complete`는 거짓입니다. 종료 코드는 완료 시 0, 불완전한 결과는 1, 중단 시 130입니다. 성공한 결과는 유지되므로 빈 목록을 해석할 때 각 기기의 `status`를 확인하세요.

상태 데이터베이스와 보조 파일의 크기 합계는 최대 64 MiB입니다. 읽기 도구는 두 번 읽은 내용을 비교한 뒤 데이터베이스와 WAL의 비공개 임시 복사본을 SQLite로 열고 네트워크 접속 전에 복사본을 제거합니다. 불안정하거나 안전하지 않은 스냅샷은 거부합니다. 수신 기기의 현재 정책이 접근 여부를 결정합니다.
지원되는 POSIX 시스템에서 Python 3.11 이상과 `relay` 추가 패키지가 필요합니다. 각 작업은 `/tmp` 아래의 비공개 디렉터리에 일시적으로 SQLite 복사본을 만들며 기기 키와 로그인 파일은 제외합니다. 시스템이 강제 종료되면 비공개 복사본이 남을 수 있습니다. 요청 중 공유 잠금으로 선택한 기기 신원을 보호하므로 동시에 키를 교체하거나 복구하면 사용 중으로 표시될 수 있습니다. 조회 전에 각 경로를 다시 확인합니다. 목록은 조회 시점의 정보이며 메시지 수신 여부는 별도로 확인해야 합니다.

## 목록 조회, 전송 및 조정

```sh
session-peer list --device RECEIVER-FINGERPRINT --device-state /private/client-state \
  --relay-admission-file /private/client.token --json
session-peer send --device RECEIVER-FINGERPRINT --device-state /private/client-state \
  --relay-admission-file /private/client.token --device-route auto \
  --to review --message 'Please inspect the proposed change' --json
```

`--to`는 수신 정책에서 허용된 대상 별칭이며, 임의의 네이티브 UUID나 셸 명령이 아닙니다. `--agent`는 허용된 목록 결과를 필터링합니다. 기기 라우팅은 `--host`와 상호 배타적입니다. 네이티브 홈/바이너리/SSH 옵션은 수신 정책에 속하며 페어링된 요청에서는 거부됩니다. 여기서는 `--wake` 및 명시적 SSH Reply-To가 지원되지 않습니다. 설명용 From 헤더는 유지되지만, 자동 페어링 Reply-To 경로는 공지되지 않습니다. 이 베타에서는 MCP 기기 목적지가 구현되지 않았으며, 기존 로컬/SSH 정책은 변경되지 않고 유지됩니다.

자동 라우팅은 인증된 준비 상태 프로브를 경합시켜 둘 다 동시에 완료되면 직접 연결을 선호합니다. 선택된 **하나의** 연결로 애플리케이션 요청을 전송합니다. 불확실한 제출 후 페일오버하여 재전송하지 않습니다. 경로를 강제하려면 `--device-route direct` 또는 `relay`를 설정하십시오. 메시지는 봉투를 포함하고 32 KiB UTF-8로 제한됩니다. `--dry-run`은 네이티브 제출 없이 구성된 네이티브 대상을 확인합니다.

32 KiB 한도는 발신자 봉투를 포함한 UTF-8 메시지 바이트입니다. 이스케이프된 전체 애플리케이션 JSON은 64 KiB, 운영자 소유 바인딩 경로를 포함한 내부 worker JSON은 256 KiB 이하여야 합니다. 이스케이프가 많은 본문은 32 KiB보다 작아도 애플리케이션 한도에 도달할 수 있습니다. 확실한 크기 초과는 애플리케이션 쓰기나 네이티브 journal intent 전에 `refused`로 거절됩니다. 이후의 불확실한 I/O 실패는 `unknown`이며 자동 재전송을 허용하지 않습니다.

`submitted`/`queued`는 소비와 명확히 구분됩니다. `consumptionConfirmed`는 항상 false입니다. 모델 ACK는 독립적으로 관찰되어야 합니다. 네이티브 작업은 제한된 하위 프로세스에서 실행되므로 입장/철회를 차단할 수 없습니다. 영구적인 요청 의도는 네이티브 효과가 발생하기 전에 커밋됩니다. 동일한 요청 ID 및 정규 대상 바인딩/본문은 기록된 결과를 반환하며, 대상/본문을 변경하면 충돌이 발생합니다.

시도 식별자를 유지하려면 `--request-id UUID`를 사용하십시오. 응답이 유실된 경우 새 ID를 생성하는 대신 원본 ID를 쿼리하십시오:

```sh
session-peer device status --state /private/client-state --peer RECEIVER-FINGERPRINT \
  --request-id ORIGINAL-UUID --admission-file /private/client.token
```

`unknown`(수신자/워커 비정상 종료 포함)은 결코 자동 재실행을 허용하지 않습니다. 이는 최대 한 번 실행 시도이며, 정확히 한 번 소비가 아닙니다. 저널은 10,000개의 요청으로 제한되며 가득 차면 더 이상의 새로운 제출을 거부합니다. 알 수 없는 항목을 재시도하기 위해 보류 중인 항목을 삭제하거나 저널을 비우지 마십시오. v1.0 CLI는 저널을 자동 순환하거나 장기 운영 플릿을 관리하지 않습니다. 운영자는 미확정 결과를 폐기하지 않는 범위에서 용량과 보존을 계획해야 합니다.

## 철회, 재시작 및 복구

```sh
session-peer device peers --state /private/device-state
session-peer device revoke --state /private/device-state --peer DEVICE-ID
```

`device peers`에 표시된 기기 ID를 사용하세요. 현재 인증서 지문이나 해당 기기에 등록된 이전 지문도 사용할 수 있습니다. 같은 요청을 반복해도 `revoked` 필드에는 저장된 기기 ID가 표시됩니다. 알 수 없거나 모호한 값은 0이 아닌 종료 코드를 반환합니다. `device peers`를 다시 실행해 상태가 `revoked`인지 확인하세요.

철회는 새로운 승인 작업을 방지하고 추적된 채널을 닫습니다. 이미 수락된 네이티브 호출은 완료될 수 있으며, 해당 ID를 조정하십시오. 수신자 재시작 시 신원, 페어링 및 저널이 보존됩니다. 릴레이 재시작 시 연결이 끊어지며, 엔드포인트가 다시 연결되어 새로운 입장을 획득합니다. 새 제출 전에 준비 상태 프로브가 성공해야 합니다. 릴레이 티켓은 수명이 짧고 일회용이며, 연결 및 프레임은 제한되어 있습니다. 릴레이에는 일반 텍스트/오프라인 네이티브 요청 큐가 없습니다.

기본 포그라운드 서비스 수명은 1시간입니다. `--seconds 0`은 서비스 관리자를 위한 영구 작동을 명시적으로 선택합니다. SIGTERM으로 중지하고 정리 전에 제한된 네이티브 종료를 기다리십시오. 일관된 SQLite 스냅샷과 신원 파일을 사용하여 비공개 상태를 백업하고, 해당 백업을 보호하며, 활성 DB를 WAL과 별도로 복사하지 마십시오. 신원 인증서의 유효 기간은 1년입니다. 만료 시 기기 핀을 조용히 교체하는 것이 아니라 계획된 새 신원/재페어링이 필요합니다.

격리된 실시간 검증은 루프백/SSH 터널을 사용하며, VPN이 꺼진 상태의 공용 WSS 준비 상태를 입증하지는 않습니다. 공개 파일럿, 재시작/소크 테스트 및 릴리스 게이트는 [진행 중인 개발 계획](relay-development-plan.md)에서 추적됩니다.

### 페어링된 경로 업데이트

페어링된 기기의 주소가 변경될 때 고정된 신원과 전달 저널을 유지합니다. 이는 저장된 경로를 대체하므로 유지하려는 모든 경로를 포함하십시오.

```sh
session-peer device routes --state ./client-state --peer RECEIVER_FINGERPRINT \
  --relay wss://relay.example.com/v1/connect
```

이미 페어링했다면 수신기에 사설 TCP로 도달할 수 있는지 확인하세요. `device routes --direct`로 저장된 경로를 갱신하고 `list --device-route direct`로 대상을 확인하세요. 수신 기기의 신원이 바뀌었거나 폐기됐다면 재페어링 절차를 따르세요.

경로 변경이 새 신원을 승인하거나 철회된 기기를 되살리지는 않습니다. 제한된 실시간 Antigravity 테스트 및 남은 릴리스 게이트에 대해서는 [공개 파일럿 근거](relay-public-pilot-2026-09-17.md)를 참조하십시오.

<a id="공개-relay-첫-연결"></a>

<a id="호스팅-relay-첫-연결"></a>

## 직접 운영하는 인증 Relay에 연결

직접 운영하는 Relay의 Control 주소와 WSS 주소를 사용하세요. 아래 예제의 `relay.example.com`은 예시 주소입니다.

Python 3.11+ macOS/Linux(Windows는 WSL)와 별도 Relay extra가 필요하며 스킬·플러그인만으로 설치되지 않습니다. 신규 pipx 설치는 `pipx install --python python3.11 'session-peer[relay]'`를 사용합니다. 기존 설치는 원래 관리자를 유지하고 standalone은 로컬·SSH용으로 보존한 채 별도 Relay 환경을 선택합니다. 양쪽에서 각각의 비공개 state로 다음을 실행하고 `FULL-UUID`는 새 작업 UUID로 바꿉니다. 응답이 불확실하면 해당 UUID를 보존합니다.

```sh
session-peer device init --state /private/device-state
session-peer device login --state /private/device-state --server https://relay.example.com
session-peer device enroll --state /private/device-state --name laptop --operation-id FULL-UUID
```

위 스키마로 수신 정책을 만든 뒤 `session-peer` `device serve --state /private/device-state --policy /private/receiver-policy.json --relay wss://relay.example.com/v1/connect --login --seconds 3600`를 실행합니다. 다른 터미널에서 `session-peer` `device invite --state /private/device-state --relay wss://relay.example.com/v1/connect --out /private/invite.json`로 초대장을 만들고 안전하게 클라이언트로 전달합니다. 로그인·등록된 클라이언트에서 10분 안에 `session-peer` `device pair --state /private/client-state --invite /private/invite.json --route relay --login`를 실행한 뒤 `session-peer list --device RECEIVER-ID --device-state /private/client-state --device-route relay --relay-login --json`로 확인합니다. 수신기는 계속 실행해야 합니다. 등록·페어링·native 권한은 별개이며 전송 전 dry-run을 사용합니다. queued는 ACK가 아닙니다. 안내는 자동 설치·로그인·재시도를 하지 않습니다. 일반 403/404나 `no_authenticated_route`만으로 수신기 종료를 단정하지 않습니다. 로그인 누락·만료와 명시적인 기기 미발견 증거에는 각각 별도의 안내를 제공하며, 불확실한 전송은 재전송하지 않고 대조합니다.

페어링된 수신기는 인증한 TLS 인증서의 지문을 인용된 본문 밖에 표시합니다. 이는 페어링된 기기 키를 식별할 뿐 사람이나 네이티브 에이전트 세션을 식별하지 않습니다. 본문 속 From이나 Reply-To 주장으로 이 지문을 대체할 수 없습니다. 최종 인용 본문과 지문·경고는 저널에 요청을 수용하거나 네이티브 전달을 수행하기 전에 32 KiB 한도에 들어가야 합니다. Reply-To의 신뢰 수준은 주변 표시의 신뢰 수준을 넘지 않습니다. 제삼자 경로는 세션 소유자에게 확인하십시오. 이 표시는 승인을 우회하지 않으며 프롬프트 주입에 대한 완전한 방어를 보장하지 않습니다.
