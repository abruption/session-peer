# session-peer 릴리스

## v1.8.1 준비

[후보 노트](docs/ko/releases/v1.8.1.md)는 보안 유지보수 변경을 다룹니다. 서명된 릴리스 준비 전에 후보 트리, 보호된 main의 검사 및 로컬 macOS 검증 근거를 확인합니다.

## v1.8.0 준비

[후보 노트](docs/ko/releases/v1.8.0.md)는 페어링된 수신기 검색, 메시징과 인계 수정, CI 변경을 다룹니다. 서명된 자산을 빌드하기 전에 보호된 main의 정확한 커밋과 로컬 macOS 검사 결과를 확인합니다.

## v1.7.3 준비

[후보 릴리스 노트](docs/ko/releases/v1.7.3.md)에 Control 안정성과 의존성 갱신, Python WebSocket 의존성의 최소 버전, Control 참조 런타임 변경을 정리했습니다. 준비 PR 병합 후 검증된 릴리스 커밋에서 서명된 아티팩트를 빌드합니다.

## v1.7.2 준비

[후보 릴리스 노트](docs/ko/releases/v1.7.2.md)에 MCP 수집·조회 상한, Claude 스킬 진단, Control 기기 목록 복구를 정리했습니다. 준비 PR 병합 후 검증된 릴리스 커밋에서 서명된 아티팩트를 빌드합니다.

## v1.7.1 준비

[후보 릴리스 노트](docs/ko/releases/v1.7.1.md)에 Control 의존성 업데이트와 Node 26 지원을 정리했습니다. 준비 PR이 병합되면 검증된 `main` 커밋에서 서명된 릴리스 파일을 준비합니다.

## v1.7.0 준비

[후보 릴리스 노트](docs/ko/releases/v1.7.0.md)에 선택형 로컬 Codex steering과 PR 워크플로 수정을 정리했습니다. 준비 PR 병합 후 검증된 `main` 커밋에서 릴리스 아티팩트를 준비합니다.

## v1.6.3 준비

[후보 릴리스 노트](docs/ko/releases/v1.6.3.md)에 Windows Claude 회신 수정, Control 의존성 업데이트, 호스팅 Relay 종료 안내를 정리했습니다. 준비 PR이 병합되면 검증된 main 커밋에서 릴리스 아티팩트를 준비합니다.

## v1.6.2 준비

2026-11-19. v1.6.2 소스 후보에는 #407의 Vite 8.3.8 보안 수정(GHSA-p4f5-76q4-ffq7)과 SQLite 3.51.3의 WAL 재설정 수정을 포함한 better-sqlite3 12.8.0이 들어 있습니다. Control은 검증된 소스와 잠금 파일로 빌드합니다. Python wheel과 sdist는 별도로 검증합니다.

## 공개 기록 — v1.6.1 (2026-11-17 확인)

[GitHub v1.6.1](https://github.com/abruption/session-peer/releases/tag/v1.6.1)은 `2026-11-17T03:19:08Z`에 안정판·Latest로 공개됐으며 불변 상태입니다. 소스는 `23ec62bf0f25cbf1cdbf6ea04710d0854ad34e80`이며 경량 태그가 그 커밋을 직접 가리킵니다. PyPI의 철회되지 않은 wheel 업로드 시각은 `2026-11-17T03:21:20.924302Z`, sdist는 `2026-11-17T03:21:22.395012Z`이고 실제 다운로드가 잠긴 자산과 일치했습니다. 정확한 해시와 별도 GitHub 설치 프로그램 자산은 [공개 기록](docs/ko/releases/v1.6.1.md#v161-publication-record)에 있으며 이 자산은 PyPI의 세 번째 파일이 아닙니다.

[main CI](https://github.com/abruption/session-peer/actions/runs/44007602649) 49개, [CodeQL](https://github.com/abruption/session-peer/actions/runs/44007603025) 3개, [준비](https://github.com/abruption/session-peer/actions/runs/44008951082) 5개와 [발행](https://github.com/abruption/session-peer/actions/runs/44009347500) 6개 작업이 모두 통과했습니다. 자산 7개의 해시·출처·인증된 증명을 검증했으며 발행 후 wheel/sdist를 각각 새 환경에 독립 설치했습니다. PyPI 환경의 필수 검토자 승인을 확인했으며 이 작업에서는 승인을 자동화하거나 보호를 우회하지 않았습니다. API는 정확한 승인 시각을 제공하지 않으며 관찰한 대기 상태의 정확한 UTC 시각은 별도로 기록하지 않았습니다. 아래 모든 기록을 바이트 그대로 보존합니다. 공개는 기존 설치 수리나 전역·서비스·Control·스킬 배포, 새 네이티브·SSH·ACK 검증을 뜻하지 않습니다.

## v1.6.1 준비

공개된 v1.6.0을 기준으로 2026-11-17에 준비했습니다. 이 점검에서 v1.6.1은 미공개 소스 후보입니다. 통합 기준은 `0154c33f14dc5b9a64c4a3937c2eb50901ed28a4`이며 버전 준비 전 소스로 최종 릴리스 커밋이 아닙니다. [준비 기록](docs/ko/releases/v1.6.1.md)은 #401 내장 설치 검증기 시작 격리와 #403 Ubuntu/Python 3.9 runner 고정을 다룹니다. 다른 Python/SDK 하한, 런타임 계약과 독립 스킬 v0.5.1/최소 0.9.1/전체 1.4.0은 그대로입니다. 기존 설치나 옛 불변 자산을 수리하거나 실제 악용을 입증하거나 네이티브·SSH·ACK 검증을 추가하지 않습니다. #367은 제외됩니다.

소유자는 준비, 정상 검토·병합, 태그 생성과 발행을 승인했습니다. 독립 검토, 정확한 준비 head와 최종 보호 main 검사, 재현 가능한 자산, 최신 감사와 새 환경 wheel/sdist 설치 검사가 필요합니다. `SHA256SUMS`와 `release-provenance.json`을 포함한 고정 자산 7개, 정확한 태그·소스와 인증된 attestation을 검증하고, 비공개 로그인·binding 재확인을 생략해도 PyPI 환경의 필수 검토자 승인은 유지합니다. 보호를 우회하거나 검증 전에 제공을 발표하지 않습니다. 전역 설치, receiver, MCP 서버 재시작, Node Control과 스킬 보급은 별개입니다.

아래 모든 기록을 바이트 그대로 보존합니다. 실제 GitHub/PyPI 공개 근거는 별도로 추가하고, 문구 변경을 위해 옛 태그·자산을 다시 만들거나 교체하지 않습니다.

## 공개 기록 — v1.6.0 (2026-11-15 확인)

[GitHub v1.6.0](https://github.com/abruption/session-peer/releases/tag/v1.6.0)은 `2026-11-15T05:34:06Z`에 안정판·Latest로 공개됐으며 불변 상태입니다. 경량 태그는 소스 `8a45803748baf371dd31bb33db5db68373cd45f5`를 직접 가리키며 주석 태그가 아닙니다. PyPI의 철회되지 않은 wheel 업로드 시각은 `2026-11-15T05:36:12.216330Z`, sdist는 `2026-11-15T05:36:13.738944Z`입니다. 실제 다운로드가 잠긴 자산과 일치했으며 정확한 해시·태그 설명은 [공개 기록](docs/ko/releases/v1.6.0.md#v160-publication-record)에 있습니다.

[main CI](https://github.com/abruption/session-peer/actions/runs/43680720785) 49개, [CodeQL](https://github.com/abruption/session-peer/actions/runs/43680720818) 3개, [준비](https://github.com/abruption/session-peer/actions/runs/43681446312) 5개, [발행](https://github.com/abruption/session-peer/actions/runs/43681634997) 6개 작업이 모두 통과했습니다. 자산 7개의 해시·출처 증명·인증된 증명을 검증했으며 wheel/sdist 발행 후 검증은 각각 별도의 새 설치 환경을 사용했습니다. `pypi` 환경의 필수 담당자 승인(`abruption`)을 확인했지만 API는 정확한 승인 시각을 제공하지 않습니다. 관리자 우회나 보호 변경은 없었습니다. 아래 준비 기록은 모두 그대로 보존하십시오. 공개는 전역·전체 기기·서비스·Control·스킬 전파나 더 넓은 네이티브·플랫폼·ACK 지원을 입증하지 않습니다.

## v1.6.0 준비

2026-11-15 준비의 기준은 공개된 v1.5.0입니다. 이 점검에서 v1.6.0은 미공개 소스 후보였으며 공개 발표가 아닙니다. 통합 기준은 `0c5bd4243d76ac951dd70bca2b56c8a103fa4231`로, 버전 준비 전이며 최종 릴리스 커밋이 아닙니다. [준비 노트](docs/ko/releases/v1.6.0.md)는 #393/#396의 제한된 MCP 페이지와 #394/#395의 Claude 권한 오류 보고를 다룹니다. MCP 도구는 일곱 개이며 기존 정책·호스트 승인, 네이티브 제출·소비·ACK 구분, Python·SDK 하한은 유지됩니다. #367과 의존성·연구 작업은 제외합니다.

예정된 `SKILL.md` 자산은 독립 공개된 v0.5.1, 최소 0.9.1/문서상 전체 범위 1.4.0, 수신측 `codexBin` 하한 1.0.1을 유지하며 기존의 정확한 소스·해시로 wheel/sdist 밖에 둡니다. Control·서비스·전체 기기·스킬 전파는 포함하지 않습니다.

요청 범위는 릴리스 PR 준비뿐입니다. 독립 검토, 정확한 준비 HEAD와 최종 보호된 main 검사, 재현 가능한 빌드, 최신 감사와 새 설치가 필요합니다. 태그·초안 생성, 워크플로 실행, 발행과 운영은 나중의 별도 승인 사항입니다. 발행 시에는 `SHA256SUMS`, `release-provenance.json`을 포함한 동결 자산 7개, 인증된 증명, 필수 PyPI 환경 담당자 승인을 확인해야 합니다. 아래 날짜가 있는 기록은 바이트 단위로 보존하고 실제 공개 근거를 별도로 추가하며 기존 불변 자산은 교체하지 마십시오.

## 공개 기록 — v1.5.0 (2026-11-09 확인)

[GitHub v1.5.0](https://github.com/abruption/session-peer/releases/tag/v1.5.0)은 소스 `9a0b23ff5e1f83e1cee4dc22bec7e3c0ca8063bb`에서 `2026-11-09T11:53:51Z`에 안정판·Latest로 공개됐으며 불변 상태입니다. PyPI의 wheel 업로드 시각은 `2026-11-09T11:56:07.458092Z`, sdist는 `2026-11-09T11:56:09.127893Z`입니다. 둘 다 철회되지 않았으며 잠긴 자산 해시와 일치합니다. [공개 기록](docs/ko/releases/v1.5.0.md#v150-publication-record)에 정확한 해시·태그 객체·근거 링크를 보존합니다.

해당 소스의 [main CI](https://github.com/abruption/session-peer/actions/runs/42609705390), [준비](https://github.com/abruption/session-peer/actions/runs/42612126606), [게시](https://github.com/abruption/session-peer/actions/runs/42612614015)가 인증된 자산과 독립 패키지 설치 검증을 포함해 성공했습니다. `abruption`의 필수 `pypi` 사람 승인을 확인했으며 검토 응답은 정확한 승인 시각을 제공하지 않습니다. 아래 준비 절은 모두 날짜별 이력으로 보존합니다. 태그·자산을 교체하지 않았으며 서비스·전체 기기·Control·스킬 적용이나 새로운 네이티브·SSH·ACK 검증을 뜻하지 않습니다.

## v1.5.0 준비

공개된 v1.4.2를 기준으로 한 2026-11-09 준비 점검의 미공개 소스 후보였으며, 이 기록은 발행 공지가 아닙니다. 통합 소스 기준은 `a622dc0d9f04a252af65147eb36188998bf0c8b4`로, 버전 준비 전의 값이지 최종 공개 커밋이 아닙니다. [후보 노트](docs/ko/releases/v1.5.0.md)는 #390 SDK 1/2 호환성, 의존성 유지보수 #386/#383/#385/#382, #379의 테스트 전용 Paramiko 5.1.0·단언 갱신, #381의 Control 의존성·검사를 다룹니다. 도구 6개와 결과·정책·권한·ACK 경계 및 Python 하한은 유지하며, 새로운 실제 OAuth·운영 데이터베이스·네이티브·SSH·Windows 검증을 주장하지 않습니다. #387/#388과 연구 Draft는 별도입니다.

예정된 `SKILL.md` 자산은 스킬 v0.5.1/최소 0.9.1/문서에 안내된 전체 사용 흐름의 기준 1.4.0, 수신측 `codexBin` 하한 1.0.1과 기존의 정확한 소스·해시를 유지합니다. wheel/sdist에 포함되지 않습니다. Control은 비공개 버전 0.1.0이며 Python 패키지에 들어가지 않습니다. 서비스 배포와 독립 스킬 설치는 별개입니다.

소유자의 요청은 준비 PR까지입니다. 병합·태그·초안 생성·워크플로 실행·발행·전역 설치·운영 배포를 수행하지 않습니다. 현재 HEAD 리뷰·검사와 최종 보호된 main CI가 필요합니다. 이후 별도로 승인된 발행은 `SHA256SUMS`와 `release-provenance.json`을 포함한 고정 자산 7개, 인증된 증명, 정확한 태그·소스, 최신 감사, 새 환경의 wheel/sdist 독립 설치와 PyPI 환경의 필수 사람 승인을 검증해야 합니다. 이는 남은 조건이며 이번 준비의 완료 결과가 아닙니다. 과거 SDK 1 보안·CI 기록과 불변 자산을 보존하고, 기존 자산을 바꾸지 않은 채 실제 공개 기록을 별도로 남깁니다.

## 공개 기록 — v1.4.2 (2026-11-05 확인)

[GitHub v1.4.2](https://github.com/abruption/session-peer/releases/tag/v1.4.2)는 `27b088735f065b6785dc6f3892cf132926657bdf`에서 `2026-11-05T09:45:30Z`에 안정판·Latest로 공개됐으며 불변 상태입니다. PyPI의 wheel 업로드 시각은 `2026-11-05T09:47:52.170326Z`, sdist는 `2026-11-05T09:47:54.295391Z`입니다. 둘 다 철회되지 않았으며 잠긴 자산의 해시와 일치합니다. [공개 기록](docs/ko/releases/v1.4.2.md#v142-publication-record)에 정확한 파일명·해시·검증 범위를 남겼습니다.

해당 소스의 [준비 워크플로](https://github.com/abruption/session-peer/actions/runs/42004210137)와 [게시 워크플로](https://github.com/abruption/session-peer/actions/runs/42005013865)가 자산·provenance 인증, 최신 의존성 감사와 wheel/sdist의 독립 설치 검사를 포함해 성공했습니다. 검토 내역에서 `abruption`의 필수 `pypi` 사람 승인을 확인했으며 응답은 정확한 승인 시각을 제공하지 않습니다. 아래의 날짜별 준비 기록과 불변 자산을 보존합니다. 공개가 전체 기기 배포·서비스 재시작·독립 스킬 갱신이나 새로운 네이티브·SSH·ACK·플랫폼 검증을 뜻하지는 않습니다.

## v1.4.2 준비

공개된 v1.4.1([GitHub](https://github.com/abruption/session-peer/releases/tag/v1.4.1), [PyPI](https://pypi.org/project/session-peer/1.4.1/))을 기준으로 2026-11-05에 준비했습니다. 이 날짜의 확인 시점에서 v1.4.2는 미공개 유지보수 후보입니다. 통합 유지보수 기준은 버전 준비 이전의 `c265861d5251f8bab65229521444168e23bc13a9`이며, 최종 릴리스 커밋이 아닙니다. [유지보수 노트](docs/ko/releases/v1.4.2.md)는 PR #372 / #370의 테스트·CI 시간 제한과 PR #374 / #373의 다국어 운영 용어·문서 검사를 다룹니다. 런타임 동작은 버전 값만 바뀌며, 원래 CI 정지 원인이나 런타임 결함 수정을 주장하지 않습니다. #316 모니터링, #367 전체 조회와 Long-term 작업은 별도입니다.

예정된 `SKILL.md` 지원 자산은 스킬 v0.5.1, 최소 0.9.1/문서에 안내된 전체 사용 흐름의 기준(full) 1.4.0과 수신측 `codexBin` 하한 1.0.1을 유지하며 wheel/sdist 밖에 있습니다. 정확한 소스·해시는 유지보수 노트에 기록했습니다. 이번 패치는 새 스킬을 발행하거나, 별도로 관리되는 설치를 갱신하거나, 수신기를 재시작하거나, Node Control을 배포하지 않습니다.

소유자의 요청은 준비이며 병합·태그·초안 생성·워크플로 실행·발행·운영 변경은 아닙니다. 현재 HEAD 리뷰·검사와 최종 보호된 main CI가 필요합니다. 이후 별도로 승인된 발행에서는 고정 자산 7개(`SHA256SUMS`와 `release-provenance.json` 포함)와 인증된 증명을 정확한 태그·소스에 대조하고, 최신 의존성 감사와 새 환경의 wheel/sdist 설치 검사를 수행하며, PyPI 환경의 필수 사람 승인을 유지해야 합니다. 이는 남은 조건이며 여기서 완료를 주장하지 않습니다. 비공개 로그인·연결 재확인을 생략해도 사람 승인이나 저장소 보호 절차가 면제되지는 않습니다. 기존 태그·자산과 날짜별 기록을 보존하고 실제 공개 근거는 별도로 남깁니다. 새로운 네이티브·SSH·ACK·플랫폼 검증은 포함하지 않습니다.

## v1.4.1 준비

공개된 v1.4.0을 기준으로 2026-11-03에 준비했습니다. 이 날짜의 확인 시점에서 v1.4.1은 미공개 유지보수 후보입니다. 통합 유지보수 기준은 버전 준비 이전의 `192b77ec4a168859c26fe886ff42901f24060608`이며, 최종 릴리스 커밋이 아닙니다. [유지보수 노트](docs/ko/releases/v1.4.1.md)는 PR #366 / #369의 독립 공개 스킬 v0.5.1 호환 사본과 공개 안내를 다룹니다. 런타임 결함이나 #370 테스트 수정을 주장하지 않으며, #367과 Long-term 작업은 별도입니다.

예정된 `SKILL.md` 지원 자산은 스킬 v0.5.1, 소스 `95cf5e1dd92654775b2f0ea86c1cb4b6107f49c3`, UTF-8 31688바이트, SHA-256 `922512869577cc3d8b9d305641479e2dd659f0e669298584ca06f1ca15de1d31`, 최소 0.9.1/문서 전체 기준 1.4.0과 수신측 `codexBin` 하한 1.0.1이며 wheel/sdist 밖에 있습니다. 스킬 릴리스 API는 `immutable=false`를 반환하고, 정확한 소스·해시 고정은 GitHub의 불변성 보장이 아닙니다. 불변 런타임 v1.4.0의 스킬 자산은 v0.4.1로 유지됩니다.

소유자는 정상 병합·태그·발행을 승인했으며 보호 절차 우회는 승인하지 않았습니다. 현재 HEAD 리뷰·검사, 최종 보호된 main CI, 고정 자산 7개, `SHA256SUMS`, `release-provenance.json`, 인증된 증명, 의존성 감사, 새 환경의 wheel/sdist 설치 검사와 PyPI 환경의 필수 사람 승인이 필요합니다. 여기서 이 조건의 완료를 주장하지 않으며, 비공개 로그인·연결 재확인을 생략해도 사람 승인은 유지합니다. 기존 태그·자산과 역사를 보존하고 실제 공개 기록은 별도로 남깁니다. 새로운 native/SSH/ACK/플랫폼 검증, 전역 설치나 운영 배포는 포함하지 않습니다.

## v1.4.0 공개 기록 (2026-11-03 확인)

런타임 v1.4.0은 `476c67e636ef02cb93797dd2f42252dfe577625f`에서 GitHub에 `2026-11-02T04:36:59Z`에 공개됐습니다. PyPI wheel과 sdist 업로드 시각은 각각 `2026-11-02T04:38:34.686393Z`, `2026-11-02T04:38:36.363777Z`입니다. [공개 기록](docs/ko/releases/v1.4.0.md#v140-publication-record)에 정확한 해시와 준비·게시 성공 근거를 연결했습니다. 런타임의 불변 스킬 자산은 v0.4.1을 유지하며, 이후 별도로 공개된 스킬 v0.5.1로 저장소 스냅샷을 동기화해도 이 자산이나 설치된 스킬은 변경하지 않습니다. 아래 날짜별 준비 절은 당시 기록으로 보존합니다. 공개 사실만으로 운영 배포나 새로운 네이티브·ACK 수락이 입증되지는 않습니다.

## v1.4.0 준비

공개된 v1.3.3을 기준으로 2026-11-02에 준비했습니다. 이 날짜의 점검 시점에서 v1.4.0은 미공개 후보입니다. 통합 소스 기준은 버전 준비 이전의 `f290973962c63548f24153eeee12a8e3666fd043`이며 최종 릴리스 커밋이 아닙니다. [릴리스 노트](docs/ko/releases/v1.4.0.md)는 #356–#359 / #361–#364의 범위를 제한한 MCP 탐색, 전달 사전 점검·진단과 승인된 경로 프리셋을 다룹니다. 통합 기준의 [CI](https://github.com/abruption/session-peer/actions/runs/41381070618)는 작업 37개가 통과했고 같은 기준의 [CodeQL](https://github.com/abruption/session-peer/actions/runs/41381070309)도 통과했습니다. 어느 쪽도 최종 준비 커밋이나 보호된 main 검사를 대신하지 않습니다.

기존 호환 스냅샷과 향후 `SKILL.md` 지원 자산은 공개된 스킬 v0.4.1을 유지합니다. 소스는 `263b0c333d539dc4e885b16ae3369a26f33097d8`, UTF-8 27126바이트, SHA-256 `fdf5697c04f4a37194986622afb3a7966bb02631c128cf18a323e3fbe5ae90ed`, 최소 0.9.1/full 1.3.2, 수신기 `codexBin` 하한 1.0.1이며 wheel/sdist 밖에 둡니다. 스킬 0.5.0/최소 0.9.1/full 1.4.0 제안은 실제 런타임 공개와 별도 승인 이후 정확한 태그·소스·해시 스냅샷 PR이 필요합니다. 미래 스킬 태그가 없어도 런타임 준비를 막지 않으며 변경된 바이트를 0.4.1로 다시 표시하거나 여기서 설치된 스킬을 갱신하지 않습니다.

이 준비는 병합, 태그·초안 생성, 워크플로 실행, 공개나 운영 작업을 승인하지 않습니다. 정확한 현재 커밋을 리뷰하고 현재 커밋 검사와 최종 보호된 main CI를 요구합니다. 별도 승인된 공개에서는 `SHA256SUMS`, `release-provenance.json`을 포함한 고정 자산 7개를 정확한 태그·소스 및 인증된 attestation과 대조하고 감사와 새 환경 설치 검사를 수행하며 비공개 로그인·연결 재확인을 생략해도 필수 PyPI 환경의 사람 승인을 유지해야 합니다. v1.3.3 기록과 아래 과거 운영 절차를 모두 그대로 보존하고 공개를 미리 선언하지 않는 날짜별 안내를 고정하며 실제 공개 근거를 별도로 추가한 뒤 [공개 후 문서 확인](#post-publication-documentation-check)을 수행합니다. 새로운 실제 Native/SSH, Windows 3.14 또는 free-threaded 수락, ACK·중복 제거·handoff 보장, 소유 app-server 지원이나 지원 수준 승격을 주장하지 않습니다. 알 수 없는 역할·결과의 제한, 큐 제출은 ACK가 아니라는 원칙과 자동 재시도 금지는 유지합니다. Python 공개, 전역 MCP 환경, 서비스, Node Control과 독립 스킬에는 별도 운영 승인이 필요합니다.

## v1.3.3 준비

공개된 v1.3.2를 기준으로 2026-10-30에 준비했습니다. 해당 준비 시점에 v1.3.3은 미공개 후보였습니다. 통합 소스 기준은 버전 준비 이전의 `ec2f7fc808f1e22519348091d51c28a2fd522caf`이며 최종 릴리스 커밋이 아닙니다. [유지보수 안내](docs/ko/releases/v1.3.3.md)는 #349/#352의 PR 안내와 경고 전용 참조 검사, #350/#353의 일반 CPython 3.14의 전용 테스트 구성(fixture) 기반 시험·패키지 CI, #351/#354의 공개 후 문서 정리, 공개된 Python 스킬 v0.4.1의 호환 사본을 다룹니다. 향후 `SKILL.md` 지원 자산은 `abruption/session-peer-skill` 저장소의 `v0.4.1` 태그에 해당하는 커밋 `263b0c333d539dc4e885b16ae3369a26f33097d8`, SHA-256 `fdf5697c04f4a37194986622afb3a7966bb02631c128cf18a323e3fbe5ae90ed`, 하한 0.9.1/full 1.3.2와 수신기 `codexBin` 하한 1.0.1을 사용합니다. 이 사본은 wheel/sdist 밖에 있으며 런타임 1.3.3과 독립적입니다.

위 통합 소스 기준의 [CI](https://github.com/abruption/session-peer/actions/runs/40982760413)와 [CodeQL](https://github.com/abruption/session-peer/actions/runs/40982759604)은 성공했습니다. 이 결과는 준비 커밋이나 최종 보호된 main 소스의 검사를 대신하지 않습니다. 먼저 [첫 CI](https://github.com/abruption/session-peer/actions/runs/40880779432)에서 신규 3.14 셀 10개가 통과한 뒤 분류자를 추가했고, 이후 [갱신된 전체 CI](https://github.com/abruption/session-peer/actions/runs/40882642483)도 통과했습니다. 코어 POSIX 셀은 3.9/3.13/3.14를 검증하며 Windows는 3.13을 유지합니다.

준비는 병합·태그 생성·발행을 승인하지 않습니다. 정상 리뷰와 현재 커밋의 검사, 최종 보호된 main CI의 성공이 필요합니다. 별도로 승인된 발행에서는 `SHA256SUMS`, `release-provenance.json`을 포함한 고정 자산 7개, 정확한 태그·소스, 인증된 attestation, 의존성 감사와 새 환경 설치를 검증하고 필수 PyPI 환경의 사람 승인을 유지해야 합니다. 비공개 PyPI 로그인·연결 재확인 생략은 이 승인을 면제하지 않습니다. 공개를 미리 선언하거나 이전 태그·자산을 재사용하지 마십시오. 아래 v1.3.2 기록은 그대로 보존하고 실제 GitHub·PyPI 근거를 확보한 뒤에만 [공개 후 문서 확인](#post-publication-documentation-check)을 따릅니다. 새로운 네이티브·Windows 3.14·free-threaded 수락, 런타임 인증·프로토콜·ACK 동작, 서비스 배포, 전역 설치나 독립 스킬 발행은 포함하지 않습니다.

## 공개 기록 — v1.3.2(2026-10-29 확인)

2026-10-29 읽기 전용 재확인에서 [GitHub v1.3.2 릴리스](https://github.com/abruption/session-peer/releases/tag/v1.3.2)가 소스 `f5e7c49554ff02771990a151e00b52f2abf3df0a`의 정식 불변 릴리스로 2026-10-28T01:52:40Z에 공개됐음을 확인했습니다. 별도로 확인한 [PyPI 버전 기록](https://pypi.org/pypi/session-peer/1.3.2/json)의 wheel과 sdist 업로드 시각은 각각 2026-10-28T01:55:11.612762Z와 2026-10-28T01:55:13.659910Z이며 둘 다 철회되지 않았습니다. 정확한 파일 해시와 근거는 [유지보수 공개 기록](docs/ko/releases/v1.3.2.md#v132-publication-record)에 있습니다.

아래 준비 절은 과거 시점의 기록이며 현재 공개 상태나 이전 태그를 재사용하라는 지시가 아닙니다. Python 공개, Node Control 배포, 수신기 환경 갱신·재시작, 별도 관리 스킬 갱신은 서로 다른 작업입니다.

<a id="post-publication-documentation-check"></a>

## 향후 릴리스의 공개 후 문서 확인

1. 정확한 GitHub 태그·커밋, 릴리스 상태와 공개 시각을 확인하고, PyPI의 파일 목록·철회 여부·해시를 잠금·서명 검증을 마친 후보 파일과 별도로 대조합니다. GitHub 공개만으로 PyPI 제공 여부가 입증되지는 않습니다.
2. 소스 커밋, UTC 시각, 근거 링크와 산출물 해시를 담은 별도의 날짜별 공개 기록을 추가합니다. 준비 시점 기록을 완료된 수락으로 바꾸지 않고 보존합니다.
3. 현재 설치·상태 안내를 README 네 언어판과 해당 버전의 현행 가이드에 반영합니다. 제공 여부는 릴리스·PyPI 링크를 우선해 특정 최신 버전에 고정하지 않고 안내하며, 역사적 버전 참조는 유지합니다.
4. 문서·다국어·링크·앵커·생성기·릴리스 정합 검사를 실행한 뒤 정상 문서 PR 절차를 따릅니다. 공개를 미리 선언하거나 문구를 고치기 위해 공개 태그·자산을 다시 만들거나 교체하지 말고, 서비스·스킬의 자동 배포를 암시하지 않습니다.

## v1.3.2 준비

PR #345의 게이트 수정 소스 기준은 `a68c6cf16c234cd3fe72926e519e4178c093081a`입니다. 병합된 PR #347 이후 통합 준비 기준은 버전 준비 커밋 이전의 `ef7748a78e6b466f67074708f5c14decf37f31d7`입니다. 최종 발행 증거에서 릴리스 커밋을 별도로 식별합니다.

공개된 v1.3.1을 기준으로 2026-10-28에 준비했습니다. [유지보수 안내](docs/ko/releases/v1.3.2.md)는 #341/#342의 Direct 시작·accept·TLS 진단, 구버전 Python 실험 프로브 수정과 macOS 방화벽 안내를 다룹니다. Direct 기능 소스 기준은 `dac1c30b1553136b9379be0c6d94eef34ccbad51`이며 최종 통합 릴리스 커밋은 아닙니다. 기존 런타임의 페어링은 소유자의 Python.app 방화벽 허용 후 복구됐으며, Direct 진단 변경은 그 권한을 자동화하거나 Direct 전송·인증·재시도 동작을 바꾸지 않습니다. 최신 준비 리뷰, 보호된 main의 CI, 감사, 재현 가능한 산출물과 신규 설치 검증이 필요합니다. 준비·첨부가 성공한 뒤 불변 자산 7개, SHA256SUMS, release-provenance.json과 인증된 attestation을 정확한 태그·소스와 대조하고 공개하십시오. 사람이 수행하는 필수 PyPI 환경 승인은 유지합니다. 발행은 서비스 배포나 별도 관리 스킬 갱신을 포함하지 않습니다. 아래의 과거 절차는 태그를 재사용하지 않고 보존합니다. 선택적 수신기 진단을 적용하려면 수신기 자체의 패키지·환경 갱신과 명시적인 프로세스 재시작이 필요하며, 독립 실행형 session_peer.py만 갱신해서는 적용되지 않습니다.

PR #345의 #343 Better Auth/core 1.7.7 보안 갱신과 #344 보호된 읽기 구간 SIGINT 시험 동기화는 별도로 검토된 커밋으로 병합됐고, PR #347의 MCP 하한·CI 프로필도 병합됐습니다. 검토한 PR #347 커밋은 MCP 8개 셀을 포함한 검사 32개를 모두 통과했으며, 자동 Codex 코드·보안 리뷰도 별도로 지적 없이 완료됐습니다. 릴리스 준비 PR 병합 전에 현재 main 검사의 성공을 확인해야 하며, 로컬·PR 검증은 이를 대신하지 않습니다. Node Control은 Python wheel/sdist에 포함되지 않으며 별도로 승인된 서비스 배포가 필요합니다. 업스트림의 OAuth 검증 접두어 변경을 검토하고 검증 저장소를 공유하는 서버들의 갱신을 조율하십시오. 진행 중인 OAuth 로그인은 처음부터 다시 시작해야 할 수 있습니다. 이 준비에서는 운영 배포·세션 취소·데이터 마이그레이션을 수행하지 않습니다. 시험 수정은 제품의 시그널 동작을 바꾸지 않으며, 재실행 통과만으로 과거 CI 실패 원인이 입증되지는 않습니다.

#346/#347의 MCP 변경은 `mcp>=1.30,<2`를 요구하며 정확한 SDK 하한 `1.30.0`과 최신 호환 `1.x` 프로필을 검증합니다. 코어 Python 3.9와 MCP Python 3.10+ 마커는 그대로입니다. POSIX CI는 Mac/Linux × Python 3.10/3.13 × SDK 프로필의 8개 셀로 구성하며, 간접 의존성은 모두 최소 버전으로 고정하지 않고 일반 규칙으로 해석합니다. 설치된 실제 `stdio` 계약을 검사하며 HTTP/OAuth 악용 가능성을 검증한 것은 아닙니다. 로컬 Mac에서는 프로필 4개 각각의 MCP 테스트 28개, 취약점 0건을 보고한 감사와 문서 검사 69개를 통과했으며 최종 CI는 별도로 확인해야 합니다.

## v1.3.1 준비

공개된 v1.3.0을 기준으로 2026-10-27에 준비했습니다. [유지보수 안내](docs/ko/releases/v1.3.1.md)는 Node Control의 Zod 수정(#338/#339), 공개된 호환 스킬 v0.4.0(#334/#335), 다운로드 배지(#336/#337)를 다룹니다. 이 준비 변경보다 의존성 수정을 먼저 병합하십시오. 최신 리뷰와 보호된 main의 CI를 통과한 뒤 불변 산출물 검증과 필수 PyPI 환경의 사람 승인을 거쳐야 합니다. Python 발행은 실행 중인 Control 서비스나 별도 관리 스킬을 갱신하지 않습니다. 아래의 과거 릴리스 절차에서 이전 태그를 재사용하지 마십시오.

## v1.3.0 준비

공개된 1.2.1을 기준으로 2026-10-23에 준비했습니다. [릴리스 기록](docs/ko/releases/v1.3.0.md)은 병합된 기능 PR 6개와 남은 제한을 설명합니다. 통합 소스 기준은 버전 준비 커밋 이전의 `a0e7af032fd372334782cc3ac3d97b21c71dd797`입니다. 해당 CI·CodeQL은 통과했으며, 최종 준비 리뷰·보호된 main의 정확한 커밋 CI·의존성 감사·생성된 독립 실행 파일·패키지와 설치 검증은 여전히 필요합니다. 스킬과 플러그인 버전은 독립적입니다.

저장소 소유자는 버전 준비·태그·공개를 승인했으며, 저장소 보호 규칙이나 사람이 수행하는 필수 PyPI 환경 승인을 면제한 것은 아닙니다. 빌드 전에 공개 여부를 단정하지 않는 문구로 기록을 고정합니다. preparation workflow를 실행한 뒤 attach-draft 성공을 기다리고 SHA256SUMS와 release-provenance.json을 포함한 불변 산출물 7개와 인증된 attestation을 정확한 태그·커밋과 대조합니다. 실제 공개 증거는 별도로 기록합니다. 로컬 빌드는 사전 검증 자료이며 패키지 공개는 서비스 배포나 설치된 기기 업데이트를 포함하지 않습니다. 아래 절은 과거 절차를 보존하며 이전 태그를 재사용하라는 지시가 아닙니다.

1.1.0은 공개됐습니다. GitHub는 커밋 8ca77cf31254c8287a2593fe484bb30a7dba2727의 v1.1.0을 2026-10-09 06:46:41 UTC에 공개했으며, PyPI는 wheel과 sdist를 각각 08:04:35와 08:04:37 UTC에 공개했습니다. [GitHub 릴리스](https://github.com/abruption/session-peer/releases/tag/v1.1.0)와 [PyPI 버전 기록](https://pypi.org/pypi/session-peer/1.1.0/json)을 참고하십시오. 공개는 운영 배포나 실험적 handoff의 모든 수락 조건 완료를 뜻하지 않습니다.

아래 소스·설정 검사부터 공개 검증·복구까지는 2026-10-09 릴리스 절차의 역사 기록이며 재실행 요청이 아닙니다. v1.1.0을 다시 생성하거나 이동·재사용하지 말고 공개 예제를 다시 실행하지 마십시오. 후속 버전에서는 새로 검토한 버전, 새로운 검증 자료와 명시적 승인으로 각 조건을 다시 확인합니다. 준비, 불변 GitHub 공개, 사람이 수행하는 필수 PyPI 환경 검토와 운영 배포는 별개입니다. 보호된 main에 반영하려면 검토를 마치고 최신 main을 반영한 PR과, Python 플랫폼 매트릭스·문서·셸·패키지/독립 실행 파일/MCP/Relay/Control 테스트·통합 테스트·Python/Node 의존성 감사를 포함한 릴리스 게이트가 필요합니다.

## 공개된 v1.1.2 — 과거 준비 기록

GitHub는 f3993bf8988dd301b7e14402e63e8ac04e5e2300의 v1.1.2를 2026-10-13 06:39:11 UTC에 공개했습니다. 이전의 미공개 후보 설명은 과거 기록입니다. v1.1.2를 다시 생성하거나 이동·재사용하지 마십시오. 아래 v1.1.0 명령도 과거 예제입니다.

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

실행 요청 후 중단: `gh workflow run`은 준비가 끝나기 전에 반환합니다. 정확한 릴리스 커밋의 v1.1.2 실행을 확인하고 `gh run watch <prepare-run-id> --repo abruption/session-peer --exit-status`로 완료를 기다립니다. `attach-draft`를 포함한 해당 실행이 성공하기 전에는 아래 게시 명령을 실행하지 않습니다. 릴리스를 초안으로 유지한 채 첨부 자산이 정확히 7개인지 확인하고, SHA256SUMS, release-provenance.json 및 인증된 증명을 태그·커밋과 대조합니다. 실패, 누락 또는 미검증 자료가 있으면 게시하지 않고 중단합니다. 이 별도 검증을 완료한 후에만 아래 명령을 실행합니다.

```bash
# Historical v1.1.2 example: do not rerun or reuse this version.
gh release edit v1.1.2 --repo abruption/session-peer \
  --draft=false --prerelease=false --latest
```

## v1.2.1 준비 — 공개 권한 없음

공개 버전 1.2.0을 기준으로 2026-10-19에 준비했습니다. [후보 노트](docs/ko/releases/v1.2.1.md)는 PR #319/#317(macOS Orca Claude의 제한된 검색), #320/#318(제한된 스킬 frontmatter), #303/#302(정본 호환 스킬 0.3.3)을 기록합니다. 통합 소스 기준 `32e76d2c85d945d66466f630d9729ec0be5288d8`은 최종 준비·공개 커밋이 아닙니다. 플러그인·스킬 버전은 Python 1.2.1과 별개이며 전역 설치나 운영 배포는 포함하지 않습니다. 준비 PR #321에는 #322의 처리 대상 신호에 대한 임시 디렉터리 소유 경로 인계 수정도 포함합니다. 제어된 로컬 재현과 원인 미확정인 원래 CI 실패는 구분합니다. SIGKILL·호스트 손실·정리의 임의 중단은 보장하지 않으며 unknown은 자동 재시도를 허용하지 않습니다.

범위 내 PR 3개를 모두 병합했습니다. 최종 커밋 검증·독립 검수·패키지 설치 검사·최신 의존성 감사를 완료합니다. 별도 승인으로 준비 PR을 병합한 뒤 정확한 보호 main의 CI 성공이 필요합니다. 2026-10-19 태그·PyPI 미사용 검사는 해당 시점의 관찰이지 버전 예약이 아닙니다. 현재 비공개 Trusted Publisher 검증은 주장하지 않으며 필수 사람 pypi 환경 승인은 유지합니다. #316과 남은 native·handoff 수락 조건은 별개이며 이 준비로 닫지 않습니다.

이 절에는 실행용 릴리스 명령이 없으며 병합, 태그·초안 생성, 워크플로 실행 요청, 공개·배포를 승인하지 않습니다. 별도 승인 후 모든 조건을 재확인하고 실행 요청 뒤 attach-draft 성공까지 멈추며 불변 자산 7개, SHA256SUMS, release-provenance.json과 인증된 증명을 정확한 태그·커밋에 대조합니다. 로컬 준비 빌드는 게시할 릴리스 자산이 아니며 공개 완료를 미리 선언하거나 메타데이터 갱신을 위해 불변 자산을 교체하지 않습니다.

## v1.2.0 — 공개 기록 및 과거 준비

GitHub는 `4fc526f36afc65bb6ec460439eb0986c09ecc8ee`에서 정식·불변 v1.2.0을 2026-10-16 12:39:13 UTC에 공개했습니다. PyPI wheel은 12:41:38.903354 UTC, sdist는 12:41:40.537212 UTC에 업로드됐습니다. 2026-10-19 읽기 전용 재확인으로 [GitHub 릴리스](https://github.com/abruption/session-peer/releases/tag/v1.2.0)와 [PyPI 기록](https://pypi.org/pypi/session-peer/1.2.0/json)을 확인했습니다. 아래의 미공개·PR #315 열림 문구는 2026-10-15/16 준비 당시 기록을 보존한 것이며 현재 상태나 실행 지시가 아닙니다. v1.2.0을 재사용하거나 불변 자산을 수정하지 마십시오.

공개 버전 1.1.2를 기준으로 2026-10-15에 준비했습니다. 마일스톤 목표는 2026-10-18이며 공개 약속이 아닙니다. PR #305, #311, #310, #308, #313, #314를 이 순서로 병합했으며 정확한 병합 커밋은 [후보 노트](docs/ko/releases/v1.2.0.md)에 기록했습니다. 이 버전·문서 전용 준비는 main의 해당 변경을 포함합니다. 이슈 #180, #181, #268, #304, #306, #307은 열린 상태로 유지합니다.

통합 소스 기준 `21a0be0c0c5bcb8bca214d90a873b7479d7ba97a`를 반영해 2026-10-16에 갱신했습니다. PR #315는 최종 커밋의 로컬 검증·CI·검토를 위해 열린 상태로 유지합니다. 이 소스 기준은 최종 릴리스 준비·공개 커밋이 아니며 v1.2.0은 미공개입니다.

#311의 macOS 검색은 메타데이터 전용 정책을 유지합니다. 독립 list는 Codex를 실행하거나 버전을 조회하지 않고 일반·강제 환경설정을 보수적으로 검사합니다. 따라서 일반 값을 무시하는 최신 native 환경도 거부할 수 있습니다. send/dry-run은 제한된 native 버전 증거를 사용하며 검토한 정확한 0.162.1만 강제 값 전용 검사를 선택합니다. 이전·확인 불가·미검토 버전은 일반 값도 검사합니다. 물리 child cwd와 소비자 경로 별칭 검사는 알려진 설정 모호성을 줄일 뿐 기동 시 저장소나 원자적 신원 불확실성을 해소하지 않습니다.

send/dry-run 버전 조회의 시간 제한은 3초이며 별도로 최대 2초의 정리 시간을 허용합니다. 메타데이터 전용 list에는 이 조회가 포함되지 않습니다.

원인 미확정 Relay exit139와 별도의 로컬 transport 생성·종료 진단은 #316에서 모니터링합니다. 재실행 성공은 원인·상호관계·수정의 증거가 아닙니다. 테스트·감사·보호 규칙을 우회하지 않습니다.

PR #315 병합·공개 전에 최종 커밋을 검토하고 독립 실행 CLI 재생성과 문서 해시를 검사하며 전체 테스트, 패키지 설치와 최신 의존성 감사를 수행합니다. 별도 승인에 따른 준비 PR 병합 후 정확한 main 커밋의 CI 성공이 필수입니다. v1.2.0/PyPI 1.2.0 미사용과 불변 릴리스·태그 규칙을 재확인합니다. 소유자가 현재 비공개 Trusted Publisher 연결 재확인을 생략했으므로 검증 완료로 기록하지 않습니다. PR #315 병합, 태그·초안 생성, 워크플로 실행 요청과 공개에는 여전히 명시적 승인이 필요하며 필수 사람 pypi 환경 검토도 생략하지 않습니다. 승인된 준비를 실행 요청한 뒤에는 attach-draft 성공과 SHA256SUMS와 release-provenance.json을 포함한 자산 7개와 해당 증명의 정확한 커밋 일치를 확인할 때까지 중단합니다. 이 준비에는 실행할 릴리스 명령을 제공하지 않습니다. 운영 배포는 별개입니다.

릴리스 준비 PR은 범위 내 PR 6개를 모두 병합한 뒤 마지막으로 병합합니다. 병합된 main을 반영한 최종 준비 커밋을 갱신·검토하며 과거 승인은 v1.2.0 승인이 아닙니다. 준비 브랜치 CI와 로컬 통합 산출물은 예행 검증 자료이며 게시할 릴리스 자산이 아닙니다. 최종 릴리스 빌드 전에 README 4개 언어의 상태 안내를 공개 여부와 무관하게 정확한 문구로 고정합니다. 보호된 최종 main의 CI 성공 후 승인된 준비 워크플로로 정확한 main 커밋에서 자산을 다시 빌드·검증하고, 공개 전에 SHA256SUMS와 release-provenance.json을 포함한 불변 자산 7개와 해당 증명을 모두 검토합니다. 공개 시 실제 공개 증거에 따른 별도 문서 기록을 추가합니다. 고정된 메타데이터를 바꾸려고 불변 자산을 다시 빌드하거나 교체하지 않으며 미리 공개 완료를 선언하지 않습니다.


## 과거 증거와 현재 경계

다섯 호스트에서 진행한 v1.0.0 RC4 rc4-rerun-02 캠페인은 14,436.65초 동안 실행됐습니다. 상태는 complete(완료)였고, 공개 health(서비스 상태) 점검 241/241, 프로브(연결 점검) 147/147, 제출 21/21, Relay 재시작 후 복구 시간 3.182초를 기록했습니다. 독립적으로 확인한 ACK(수신 확인)는 20/21입니다. T120 Windows 네이티브 Claude의 원래 ACK는 TUI가 종료되어 확인되지 않았지만, 별도의 단발 확인에서 정확한 ACK를 받았습니다. 소유자는 #164에서 이 예외를 수락했습니다. 집계는 20/21로 유지하십시오. 이 과거 증거는 v1.0.4 또는 v1.1.0을 검증하지 않습니다. #161은 계속 열려 있으며 외부 경로 정체의 근본 원인은 확인되지 않았습니다.

2026-10-09 당시 기록: 공개된 Python/PyPI 버전은 1.1.0이며 태그와 GitHub 릴리스는 v1.1.0입니다. 플러그인 버전은 별도로 관리합니다. 코어에는 Python 3.9 이상, MCP에는 Python 3.10 이상이 필요합니다. Relay 수신기와 서버에는 Unix 또는 WSL 환경 및 Python 3.11 이상이 필요합니다. 서비스로 실행되는 수신기는 서비스 PATH에서 Codex를 찾을 수 있거나 운영자가 관리하는 codexBin 바인딩이 있어야 합니다. 패키지를 공개해도 호스팅 서비스에 대응 조치가 적용되거나, 전체 기기에 설치되거나, 운영 환경이 재시작되거나, 실시간 OAuth 상태가 확인되거나, 에이전트 ACK가 수신됐다는 뜻은 아닙니다. 결과가 불확실하면 자동으로 재전송하지 않습니다.

## 소스와 설정 게이트

1. v1.1.0 후보를 공개판 1.0.4 및 네 언어 릴리스 노트와 대조합니다. PR #261과 기능 PR #283–#290은 정상 보호 절차에 따라 통합 기준 `3b328799b73b69e3640534ce229ec5ba565ca894`에 병합됐습니다. 준비 PR의 정확한 커밋과 최종 통합 main의 검사를 요구하며 두 parser 보호와 고정 계약의 바이트를 보존하며, #180/#181/#268 미지원 조건과 별도 스킬 PR #30을 재확인합니다. 공개된 v1.0.3 보안 기록과 스킬 0.3.2/최소 0.9.1/전체 1.0.1을 유지합니다. 패키지·생성 버전, 네 언어 README의 공개판/후보 구분과 아카이브를 확인합니다. 레거시 cc_peer.py는 동결하고 배포에서 제외합니다. 자격정보·키·DB·재전송 방지 상태·브라우저 프로필·로컬 증거·채팅도 제외합니다.
2. 전체 로컬 테스트와 PR(풀 리퀘스트) 릴리스 게이트를 실행합니다. 병합 후 공개 main에 통합된 정확한 커밋에서 CI(지속적 통합)가 성공해야 합니다. 비공개 보안 포크의 검사는 공개 릴리스 게이트를 대체하지 않습니다. 깨끗한 환경에서 wheel/sdist를 설치하고, 격리 환경의 설치 패키지를 import하며, 정확한 CLI 버전, 초기화된 홈에서의 JSON list, 선택 의존성(extras)과 pip check를 검증합니다. 명시적으로 선택한 Codex 홈에 상태 DB가 없으면 state_db_missing으로 차단 상태에서 실패해야 하며, 이는 모든 빈 검색 결과를 뜻하지 않습니다. 이 게이트에서는 실제 메시지를 전송하지 않습니다.
3. PyPI에 1.1.0 파일이 없는지 확인합니다. 2026-10-07 준비 확인 당시 과거 1.0.4 버전의 JSON 응답은 HTTP 404였습니다. GitHub 불변 릴리스 기능과 v* 태그 규칙을 확인합니다. 태그 생성은 허용되고, 수정·삭제는 우회 없이 차단돼야 합니다. 소유자는 2026-10-03에 이를 활성화했고(규칙 24408525), 2026-10-05 확인에서는 엄격한 main 릴리스 게이트를 확인했습니다. 2026-10-07 GitHub API 확인에서도 불변 릴리스 기능과 규칙 24408525가 활성 상태이고, refs/tags/v*에 적용되며, 우회 없이 수정·삭제를 차단하는 것을 재확인했습니다. 과거 v1.0.2는 불변 릴리스가 아니었고 자산도 없어 검증된 독립형 설치 릴리스가 아닙니다. 공개 전에 현재 설정을 다시 확인합니다.
4. Trusted Publisher(신뢰된 게시자)가 session-peer를 abruption/session-peer, publish.yml, pypi에 연결하는지 확인합니다. 2026-10-05 로그인된 PyPI 브라우저에서 해당 연결을 확인했습니다. 이는 과거 증거이며 새 PyPI 브라우저 검증은 아닙니다. 2026-10-07 GitHub API 확인에서는 필수 검토자가 `abruption`이고, 자기 검토가 허용되며 (`prevent_self_review: false`), `v*` 태그가 허용되는 것을 재확인했습니다. 2026-10-05 확인 당시에는 관리자 우회도 활성화돼 있었습니다 (`can_admins_bypass: true`). 이 과거 관찰을 현재 우회 정책의 증거로 간주하지 않습니다. 소유자의 이전 [2026-09-29 연결 확인](https://github.com/abruption/session-peer/issues/235#issuecomment-5882178667)도 과거 증거입니다. 설정을 다시 확인하고 정해진 사람 검토 절차를 따르며, 이 절차를 숨긴 채 우회하지 않습니다.

## 변경 불가능한 초안 준비

준비 PR 병합 후 정확한 main 커밋을 기록하고 그 커밋에 lightweight(주석 없는) 태그를 만듭니다. 기존 태그를 옮기지 않습니다. 저장소 소유자가 보호된 main의 해당 커밋에서 준비 작업을 실행합니다. 실행 요청과 검증 사이에 main이 바뀌면 작업은 차단 상태에서 실패합니다.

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

prepare-release.yml은 소스/ref/버전/커밋 계보를 확인하고, 재현 가능한 빌드 두 번과 아카이브 검사, 격리 설치 테스트 및 감사를 수행합니다. 비어 있는 초안에 wheel, sdist, session_peer.py, install.sh, SKILL.md, SHA256SUMS, release-provenance.json 등 정확히 일곱 개의 릴리스 파일을 증명과 함께 첨부합니다. manifest(릴리스 파일 목록)에는 배포 파일 다섯 개가 포함되며, 서명된 출처 증명에는 manifest와 검증 자료도 포함됩니다. 기존 파일은 덮어쓰지 않습니다. 공개 전에 준비 실행의 성공 여부, 정확한 커밋, 일곱 파일, 해시와 증명을 검토합니다. 초안에 파일을 첨부해도 공개된 것은 아닙니다.

## 불변 GitHub 릴리스 공개

해당 버전에 대해 소유자의 명시적 승인이 있을 때만 공개합니다. 이미 릴리스 완료를 지시했다면 이 런북의 승인 요건은 충족되므로, 런북에 적힌 절차만을 이유로 두 번째 확인을 요구하지 않습니다. 다만 이 지시는 필수적인 사람의 pypi 환경 검토를 승인하거나 대체하지 않습니다. 공개하면 태그와 릴리스 파일이 고정되고 publish.yml이 시작됩니다.

```bash
# Historical v1.1.0 example: do not rerun or reuse this version.
gh release edit v1.1.0 --repo abruption/session-peer \
  --draft=false --prerelease=false --latest
```

publish.yml은 소유자, 정확한 태그/소스/main 계보를 확인한 뒤 고정된 불변 릴리스 파일을 내려받고 인증된 출처 증명과 manifest를 검증합니다. 다시 빌드하거나 파일을 추가하지 않습니다. PyPI 작업 전에 설치 검사와 최신 의존성 감사가 다시 통과해야 합니다. 준비 단계에서 감사가 성공했더라도 현재의 감사 증거로 간주하지 않습니다.

## PyPI 배포 승인 대기 중 사람의 검토

1. #235: 업로드 전에 해당 Actions 실행이 pypi 환경의 승인 대기 상태인지 확인합니다. 실행 URL/ID와 시도 번호, 태그, 커밋, SHA256SUMS, release-provenance.json, 승인 대기를 실제로 관찰한 시각을 기록합니다. 워크플로나 릴리스 파일의 시각만으로는 대기 시작을 알 수 없습니다. 소스 테스트와 설정만으로도 대기를 입증할 수 없으므로, 각 릴리스에서 직접 확인한 증거를 기록합니다.
2. 필수 검토자는 후보 증거와 현재 Trusted Publisher/환경 설정을 확인합니다. **Review deployments**에서 **pypi**를 선택하고, 승인된 경우에만 **Approve and deploy**를 명시적으로 선택합니다. GitHub 릴리스 공개 승인은 이 검토를 대신하지 않습니다. 배포가 대기 상태가 되면 필수적인 사람 검토를 요청하고 환경 게이트를 유지합니다.
3. 업로드를 거부하려면 **pypi**를 선택하고 사유를 적은 뒤 **Reject**를 선택합니다. 예상한 대기 상태나 제어가 없다면 업로드 전에 중단하고 취소합니다. 거부/취소된 실행을 보존하고 원인을 해결합니다. 거부를 피하려고 태그를 옮기거나 버전을 재사용하지 않습니다.
4. 검토자, 결정, 의견, 시각과 결과를 기록하고 업로드·검증 증거를 보존합니다. 거부는 공개 성공도, 승인 대기 검증 성공도 아닙니다. 관리자 우회는 예외적인 경우에만 별도의 명시적 소유자 승인을 받아야 하며, 사유·수행자·시각·실행·태그·커밋을 기록해야 합니다.

## 공개 검증 또는 복구

정확한 태그/커밋에 대해 publish.yml과 PyPI 검증이 성공했는지 확인합니다. PyPI 파일 두 개를 내려받아 파일 목록과 해시가 고정된 후보/출처 증명과 일치하는지 확인하고, 깨끗한 환경에서 각각 설치합니다. 격리 환경에서 버전, 초기화된 홈의 JSON list, extras와 pip check를 다시 확인합니다. 안정판/Latest 설정과 일반 업데이트가 v1.1.0를 선택하는지도 확인합니다. 마일스톤을 닫기 전에 증거를 기록하고, #161은 모니터링 이슈로 계속 열어 둡니다.

GitHub와 PyPI 공개는 서로 별개이며 되돌릴 수 없습니다. GitHub 릴리스 공개 후 감사에 실패하면 PyPI 파일이 없는 고정 릴리스가 남을 수 있습니다. 두 실행 기록과 해당 릴리스 파일을 보존합니다. 감사를 우회하거나, 수정된 파일로 업로드를 다시 실행하거나, 이미 존재하는 파일을 건너뛰거나, 버전을 재사용하지 않습니다. 1.1.0 파일 일부만 업로드되거나 파일이 일치하지 않으면 승격을 중단합니다. 처음 실패한 게이트의 원인을 진단하고 검토된 수정 사항을 새 버전(일반적으로 1.1.1)에 반영해 진행합니다. PyPI에서 yank(일반 의존성 해결에서 해당 버전을 제외하는 표시)해도 버전을 재사용할 수 없습니다.

## 검증된 독립 실행 파일 설치

최신 인증된 GitHub CLI는 gh attestation verify와 서명자 워크플로, 소스 ref/digest, OIDC(OpenID Connect) 발급자, 호스팅 러너 정책을 지원해야 합니다. 테스트 기준 버전은 2.102.0이며 모든 플래그를 지원하는 최초 버전은 확인되지 않았습니다. 저장소와 증명을 읽을 권한이면 충분하며 공개 권한은 필요하지 않습니다. [GitHub CLI 검증 소스](https://github.com/cli/cli/blob/v2.102.0/pkg/cmd/attestation/verify/verify.go)에 정책 플래그가 정의되어 있습니다. 로컬 fixture(준비된 테스트 자료)는 정책·순서·오류 처리를 확인할 뿐 실제 서명 검증의 성공 여부를 입증하지 않습니다.

설치 스크립트는 검증된 Latest 불변 릴리스 파일을 기본으로 사용합니다. --local-source는 인접한 소스를 명시적으로 신뢰하며, --main은 검증되지 않은 개발 소스를 명시적으로 선택합니다. 증명이 없거나 과거의 미서명 릴리스이면 설치가 차단됩니다. 검증할 수 없다면 pipx/uv/pip을 사용하십시오. 실행 전에 install.sh를 인증하십시오:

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

다운로드 상한은 독립 실행 파일 8 MiB, 지원 파일 256 KiB, 메타데이터 1 MiB입니다. 인증된 manifest/출처 증명, 정확한 태그/버전, 스테이징된 파일의 --version 검사 후에 기존 파일을 교체합니다. SSH 배포 전에 송신자가 다운로드·검증하므로 대상에는 SSH 접근 권한, Python과 POSIX 셸이 필요하지만 인터넷 연결이나 사전 설치된 session-peer CLI는 필요하지 않습니다. 이후 메시지를 보내려면 대상 에이전트의 기본 수신함이나 큐도 필요하며, 런타임 파일 설치가 수신 세션을 생성하지는 않습니다. 검증에 실패하면 기존 파일은 그대로 유지됩니다. SSH 옵션 허용 목록, 기존 페어링 바인딩 검토, Control 로그인 세션 전환은 릴리스 노트를 확인하십시오.
