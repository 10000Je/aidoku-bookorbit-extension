#!/usr/bin/env python3
"""패키지(package.aix) 구조와 소스 목록(public/index.min.json) 일관성을 검증한다."""

import argparse
import json
from pathlib import Path
import sys
import zipfile

WASM_MAGIC = b"\0asm\x01\0\0\0"
REQUIRED_PACKAGE_FILES = ("main.wasm", "source.json", "settings.json", "icon.png")


class ArtifactError(Exception):
    pass


def _read_package_json(archive: zipfile.ZipFile, entry: str, expected_type: type = dict):
    try:
        raw = archive.read(entry).decode("utf-8")
        value = json.loads(raw)
    except (UnicodeDecodeError, ValueError) as exc:
        raise ArtifactError(f"패키지 JSON 파싱 실패({entry}): {exc}") from None
    if not isinstance(value, expected_type):
        raise ArtifactError(f"패키지 JSON 형식이 올바르지 않습니다: {entry}")
    return value


def check_package(package_path: Path) -> dict:
    if not package_path.is_file() or not package_path.stat().st_size:
        raise ArtifactError("package.aix가 없거나 비어 있습니다.")
    try:
        with zipfile.ZipFile(package_path) as archive:
            if archive.testzip() is not None:
                raise ArtifactError("패키지 ZIP이 손상되었습니다.")
            names = set(archive.namelist())
            for name in REQUIRED_PACKAGE_FILES:
                if f"Payload/{name}" not in names:
                    raise ArtifactError(f"패키지 필수 파일이 누락되었습니다: {name}")
            if archive.read("Payload/main.wasm")[:8] != WASM_MAGIC:
                raise ArtifactError("Wasm 파일 헤더가 올바르지 않습니다.")
            source_meta = _read_package_json(archive, "Payload/source.json", dict)
            _read_package_json(archive, "Payload/settings.json", list)
            return source_meta
    except zipfile.BadZipFile:
        raise ArtifactError("패키지 ZIP 형식이 올바르지 않습니다.") from None


def check_source_list(package_path: Path, public_dir: Path) -> tuple[str, int]:
    source_meta = check_package(package_path)
    info = source_meta.get("info")
    if not isinstance(info, dict) or "id" not in info or "version" not in info:
        raise ArtifactError("패키지 source.json의 info 필드가 올바르지 않습니다.")

    root = public_dir.resolve()
    index_path = root / "index.min.json"
    if not index_path.is_file():
        raise ArtifactError("소스 목록 파일(index.min.json)이 없습니다.")
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ArtifactError("index.min.json 형식이 올바르지 않습니다.") from None

    sources = index.get("sources") if isinstance(index, dict) else None
    if not isinstance(sources, list) or len(sources) != 1 or not isinstance(sources[0], dict):
        raise ArtifactError("소스 목록에는 BookOrbit 하나만 있어야 합니다.")

    source = sources[0]
    if source.get("id") != info["id"] or source.get("version") != info["version"]:
        raise ArtifactError("소스 목록의 ID 또는 버전이 패키지와 다릅니다.")

    for key in ("downloadURL", "iconURL"):
        rel = source.get(key)
        if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
            raise ArtifactError(f"소스 목록의 배포 파일이 없거나 경로가 잘못되었습니다: {key}")
        asset = (root / rel).resolve()
        if not asset.is_relative_to(root) or not asset.is_file() or not asset.stat().st_size:
            raise ArtifactError(f"소스 목록의 배포 파일이 없거나 경로가 잘못되었습니다: {key}")

    download_asset = (root / source["downloadURL"]).resolve()
    if download_asset.read_bytes() != package_path.read_bytes():
        raise ArtifactError("배포할 AIX가 Release 패키지와 다릅니다.")

    return str(source["id"]), int(source["version"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    pkg_parser = subparsers.add_parser("package", help="package.aix 구조 검증")
    pkg_parser.add_argument("path", nargs="?", default="package.aix", help="검사할 AIX 경로")

    list_parser = subparsers.add_parser("source-list", help="public/index.min.json 및 배포 파일 검증")
    list_parser.add_argument("--package", default="package.aix", help="기준 AIX 경로")
    list_parser.add_argument("--public", default="public", help="소스 목록 디렉터리")

    args = parser.parse_args(argv)
    try:
        if args.command == "package":
            check_package(Path(args.path))
            print("package.aix 구조: 확인")
        elif args.command == "source-list":
            source_id, version = check_source_list(Path(args.package), Path(args.public))
            print(f"소스 목록: {source_id} 버전 {version}, AIX 일치 확인")
    except ArtifactError as exc:
        print(f"실패: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
