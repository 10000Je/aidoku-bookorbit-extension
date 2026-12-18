#!/bin/sh
# 프로젝트 루트의 Release 패키지를 확인하고 정적 소스 목록을 생성한다.
set -eu
repository_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repository_dir"

# Aidoku CLI는 파일 읽기 실패에도 종료 코드 0을 반환할 수 있다.
python3 scripts/check_artifacts.py package
aidoku verify package.aix
aidoku build -o public -n 'BookOrbit Sources' package.aix
python3 scripts/check_artifacts.py source-list
