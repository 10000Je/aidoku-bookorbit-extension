---
name: probe-bookorbit
description: >-
  Run the read-only BookOrbit REST API probe script (scripts/probe_bookorbit.py)
  only when explicitly requested by the user with local credentials.
  Use when the user asks to verify live BookOrbit server compatibility safely.
---

# Read-Only BookOrbit Server Probe

사용자가 **명시적으로 요청하고 로컬 환경 변수를 제공할 때만** [scripts/probe_bookorbit.py](../../../scripts/probe_bookorbit.py)로 읽기 전용 REST 점검을 수행합니다.

## 보안 원칙

- API 키와 실제 개인 서버 URL은 코드, URL 쿼리, Git, 로그, 채팅 응답에 절대 남기지 마세요.
- `probe_bookorbit.py`는 GET 및 읽기 전용 `POST /api/v1/books/query`만 수행하며, 모든 HTTP 리다이렉트를 거부합니다.
- `BOOKORBIT_URL` 또는 `BOOKORBIT_API_KEY`가 없으면 네트워크 요청 없이 `SKIP`과 종료 코드 `2`를 반환합니다.

## 실행 방법

### Windows (PowerShell 5.1)

```powershell
$env:BOOKORBIT_URL = 'https://books.example.com/shelf'
$env:BOOKORBIT_API_KEY = python -c "import getpass; print(getpass.getpass('Read-only API key: '))"
python scripts/probe_bookorbit.py --query '검색할 제목'
# 특정 도서의 모든 페이지를 순차 점검하려면:
python scripts/probe_bookorbit.py --book-id 42 --all-pages
Remove-Item Env:BOOKORBIT_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:BOOKORBIT_URL -ErrorAction SilentlyContinue
```

### Linux / macOS (POSIX sh)

```sh
export BOOKORBIT_URL='https://books.example.com/shelf'
export BOOKORBIT_API_KEY="$(python3 -c 'import getpass; print(getpass.getpass("읽기 전용 API 키: "))')"
python3 scripts/probe_bookorbit.py --query '검색할 제목'
unset BOOKORBIT_API_KEY BOOKORBIT_URL
```

## 결과 해석

- 종료 코드 `0`: 서버 버전, API 키 인증, 검색/목록, 상세, 표지, 첫/마지막(또는 전체) 페이지 이미지 응답 확인. 단, Aidoku Wasm 실행이나 iOS 이미지 디코딩 성공을 보증하지는 않습니다.
- 종료 코드 `1`: 연결 실패, 인증/권한 오류, 계약 불일치 또는 리다이렉트 감지.
- 종료 코드 `2`: `SKIP` (자격 증명 미설정).
