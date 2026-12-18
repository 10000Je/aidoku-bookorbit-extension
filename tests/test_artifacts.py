"""합성 fixture로 패키지(package.aix) 및 소스 목록(public) 검증 로직을 테스트한다."""

import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location(
    "check_artifacts", Path(__file__).resolve().parents[1] / "scripts/check_artifacts.py"
)
check_artifacts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_artifacts)


def write_sample_aix(
    path: Path,
    *,
    wasm_header: bytes = b"\0asm\x01\0\0\0",
    omit: str | None = None,
    version: int = 5,
) -> None:
    entries = {
        "Payload/main.wasm": wasm_header + b"\x00\x00",
        "Payload/source.json": json.dumps({"info": {"id": "ko.bookorbitprivate", "version": version}}).encode("utf-8"),
        "Payload/settings.json": b"[]",
        "Payload/icon.png": b"\x89PNG\r\n\x1a\n",
    }
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            if name != omit:
                archive.writestr(name, data)


class ArtifactCheckTests(unittest.TestCase):
    def test_valid_package_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "package.aix"
            write_sample_aix(pkg)
            meta = check_artifacts.check_package(pkg)
            self.assertEqual(meta["info"]["id"], "ko.bookorbitprivate")

    def test_rejects_empty_missing_entry_and_bad_wasm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            empty_pkg = root / "empty.aix"
            empty_pkg.write_bytes(b"")
            with self.assertRaises(check_artifacts.ArtifactError):
                check_artifacts.check_package(empty_pkg)

            missing_pkg = root / "missing.aix"
            write_sample_aix(missing_pkg, omit="Payload/icon.png")
            with self.assertRaises(check_artifacts.ArtifactError):
                check_artifacts.check_package(missing_pkg)

            bad_wasm = root / "bad_wasm.aix"
            write_sample_aix(bad_wasm, wasm_header=b"notwasm!")
            with self.assertRaises(check_artifacts.ArtifactError):
                check_artifacts.check_package(bad_wasm)

    def test_valid_source_list_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "package.aix"
            write_sample_aix(pkg, version=5)
            pub = root / "public"
            (pub / "sources").mkdir(parents=True)
            (pub / "icons").mkdir(parents=True)
            (pub / "sources" / "ko.bookorbitprivate-v5.aix").write_bytes(pkg.read_bytes())
            (pub / "icons" / "ko.bookorbitprivate-v5.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            (pub / "index.min.json").write_text(
                json.dumps(
                    {
                        "name": "BookOrbit Sources",
                        "sources": [
                            {
                                "id": "ko.bookorbitprivate",
                                "version": 5,
                                "downloadURL": "sources/ko.bookorbitprivate-v5.aix",
                                "iconURL": "icons/ko.bookorbitprivate-v5.png",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            source_id, version = check_artifacts.check_source_list(pkg, pub)
            self.assertEqual((source_id, version), ("ko.bookorbitprivate", 5))

    def test_rejects_version_mismatch_path_traversal_and_byte_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "package.aix"
            write_sample_aix(pkg, version=5)
            pub = root / "public"
            (pub / "sources").mkdir(parents=True)
            (pub / "icons").mkdir(parents=True)
            (pub / "sources" / "app.aix").write_bytes(pkg.read_bytes())
            (pub / "icons" / "app.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            outside = root / "outside.aix"
            outside.write_bytes(pkg.read_bytes())

            def write_index(version: int, download_url: str) -> None:
                (pub / "index.min.json").write_text(
                    json.dumps(
                        {
                            "sources": [
                                {
                                    "id": "ko.bookorbitprivate",
                                    "version": version,
                                    "downloadURL": download_url,
                                    "iconURL": "icons/app.png",
                                }
                            ]
                        }
                    ),
                    encoding="utf-8",
                )

            write_index(4, "sources/app.aix")
            with self.assertRaises(check_artifacts.ArtifactError):
                check_artifacts.check_source_list(pkg, pub)

            write_index(5, "../outside.aix")
            with self.assertRaises(check_artifacts.ArtifactError):
                check_artifacts.check_source_list(pkg, pub)

            write_index(5, "sources/app.aix")
            (pub / "sources" / "app.aix").write_bytes(b"tampered")
            with self.assertRaises(check_artifacts.ArtifactError):
                check_artifacts.check_source_list(pkg, pub)

    def test_cli_returns_nonzero_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp, patch("sys.stderr", new_callable=io.StringIO):
            code = check_artifacts.main(["package", str(Path(tmp) / "missing.aix")])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
