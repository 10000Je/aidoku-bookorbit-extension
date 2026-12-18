---
name: release-and-pages
description: >-
  Bump source version, publish a GitHub Release with package.aix, trigger the
  GitHub Pages source list workflow from main, and verify published artifacts.
  Use when preparing or verifying a new release or GitHub Pages deployment.
---

# Release and GitHub Pages Deployment

새 버전의 `package.aix`를 GitHub Release에 게시하고 GitHub Pages 소스 목록을 갱신·검증하는 절차입니다.

## 사전 확인

- [res/source.json](../../../res/source.json)의 `info.id`(`ko.bookorbitprivate`)는 기존 설치 유지용이므로 변경하지 않습니다.
- 정식 릴리스 시 `info.version`을 정수(+1)로 올립니다.
- 현재 GitHub Pages 환경 보호 규칙상 Release 태그 이벤트에서 자동 실행되는 `pages.yml`은 배포 단계가 거부될 수 있으므로, 정식 Release 게시 후 허용된 `main` 브랜치에서 수동 워크플로를 실행합니다. 환경 보호 규칙은 변경하지 않습니다.

## 배포 절차

1. **전체 검증 및 패키지 생성**
   - Windows: `.\scripts\validate.ps1` (필요 시 `.\scripts\build_source_list.ps1`로 로컬 `public/` 사전 확인)
   - Linux: `sh scripts/validate.sh`
2. **변경 커밋 및 푸시**
   - `res/source.json`, `docs/VALIDATION.md` 등 변경 사항을 `main` 브랜치에 커밋하고 `git push origin main`을 실행합니다.
   - `package.aix`, `public/`, `target/`은 커밋하지 않습니다.
3. **정식 Release 게시 (`package.aix` 첨부)**
   - 예: `gh release create v<N> package.aix --title "v<N>" --notes "..."` (사전/초안 Release가 아닌 정식 Release로 게시).
4. **GitHub Pages 수동 배포 실행 (`main` 기준)**
   ```powershell
   gh workflow run pages.yml --ref main -f release_tag=v<N>
   ```
   - `gh run list --workflow pages.yml --limit 5` 또는 `gh run watch`로 `build`와 `deploy` job이 모두 `success`인지 확인합니다.
5. **공개 배포 파일 검증**
   - `https://10000je.github.io/aidoku-bookorbit-extension/index.min.json` 응답(HTTP 200), `version` 값, `downloadURL`/`iconURL` 응답 및 내려받은 AIX의 SHA-256이 로컬 `package.aix`와 일치하는지 확인합니다.
   - 검증 결과를 [docs/VALIDATION.md](../../../docs/VALIDATION.md)에 기록할 때, 실기기/실서버 확인을 생략했다면 미실행으로 구분합니다.
