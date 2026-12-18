---
name: validate-and-package
description: >-
  Run formatting, Rust and Python tests, Wasm release build, AIX packaging,
  artifact integrity checks, and aidoku verify for this Aidoku extension.
  Use when asked to validate, test, build, or package the project on Windows or Linux.
---

# Validate and Package

BookOrbit Aidoku 확장의 전체 빌드·테스트·패키징 검증 절차입니다.

## 실행 절차

1. **운영체제에 맞는 통합 스크립트 실행**
   - Windows (PowerShell):
     ```powershell
     .\scripts\validate.ps1
     ```
   - Linux / GitHub Actions:
     ```sh
     sh scripts/validate.sh
     ```
2. **개별 검증 단계 확인**
   스크립트는 아래 순서로 중단 없이(`set -eu` / `$LASTEXITCODE` 확인) 실행됩니다.
   - `cargo fmt --check`
   - `cargo check --locked`
   - `cargo test --locked`
   - `python -m unittest discover -s tests -p "test_*.py"` (Linux는 `python3`)
   - `cargo build --locked --release --target wasm32-unknown-unknown`
   - `aidoku package --help` / `aidoku verify --help`
   - `aidoku package`
   - `python scripts/check_artifacts.py package`
   - `aidoku verify package.aix`
3. **로컬 소스 목록까지 확인하려면**
   - Windows: `.\scripts\build_source_list.ps1`
   - Linux: `sh scripts/build_source_list.sh`

## 주의사항

- `aidoku verify`는 파일 읽기 실패 시에도 종료 코드 `0`을 반환할 수 있습니다. 반드시 먼저 `scripts/check_artifacts.py package` 통과(`package.aix 구조: 확인`)와 `aidoku verify` 출력의 모든 검사 항목이 `yes`인지 확인하세요.
- `package.aix`와 `public/`은 빌드 산출물이며 Git 추적 대상이 아닙니다.
- 실제 BookOrbit 서버 점검(`probe_bookorbit.py`)과 아이폰/아이패드 실기기 확인은 이 검증에 포함되지 않습니다. 실행하지 않은 항목은 절대 PASS로 보고하지 마세요.
