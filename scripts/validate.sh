#!/bin/sh
# 네트워크 접근 가능한 개발 환경에서 전체 검증 후 실제 패키지만 검사한다.
set -eu
repository_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repository_dir"

cargo fmt --check
cargo check --locked
cargo test --locked
python3 -m unittest discover -s tests -p 'test_*.py'
cargo build --locked --release --target wasm32-unknown-unknown
aidoku package --help
aidoku verify --help
aidoku package
# CLI가 읽기 실패 시 종료 코드 0을 반환할 수 있으므로 존재·ZIP·Wasm을 먼저 확인한다.
python3 scripts/check_artifacts.py package
aidoku verify package.aix
