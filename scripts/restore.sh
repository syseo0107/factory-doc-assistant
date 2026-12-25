#!/usr/bin/env bash
# DB 복원. 지금 DB 내용을 백업 시점으로 덮어쓴다.
# 실행: scripts/restore.sh 백업파일 --yes
# 새 서버라면 API를 한 번 띄워 vector 확장이 만들어진 뒤에 실행한다.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FILE="${1:?백업 파일을 지정하세요}"
[[ -s "$FILE" ]] || { echo "파일이 없거나 비어 있습니다: $FILE" >&2; exit 1; }
[[ "${2:-}" == "--yes" ]] || { echo "현재 DB를 덮어씁니다. 계속하려면 끝에 --yes를 붙이세요." >&2; exit 1; }

# 한 트랜잭션으로 처리해 실패하면 원래 상태로 남긴다.
OPTIONS=(--clean --if-exists --no-owner --single-transaction --exit-on-error)
if [[ -n "${DATABASE_URL:-}" ]]; then
  pg_restore "${OPTIONS[@]}" --dbname="$DATABASE_URL" "$FILE"
else
  docker compose --project-directory "$ROOT" exec -T db \
    pg_restore "${OPTIONS[@]}" -U factory -d factory_docs < "$FILE"
fi
echo "복원 완료: $FILE"
