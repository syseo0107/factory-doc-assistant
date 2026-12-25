#!/usr/bin/env bash
# DB 백업. 실행: scripts/backup.sh [저장 폴더]
# DATABASE_URL이 있으면 그 DB를, 없으면 compose의 db 컨테이너를 백업한다.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/backups}"
FILE="$OUT/factory_docs_$(date +%Y%m%d_%H%M%S).dump"
# 표, 뷰, 시퀀스만 담는다. vector 확장까지 담으면 일반 계정으로 복원할 때 권한 오류가 난다.
OPTIONS=(--format=custom --no-owner --table='public.*')
umask 077   # 질문 기록이 들어 있으므로 본인만 읽게 한다
mkdir -p "$OUT"

if [[ -n "${DATABASE_URL:-}" ]]; then
  pg_dump "${OPTIONS[@]}" --file="$FILE.part" "$DATABASE_URL"
else
  docker compose --project-directory "$ROOT" exec -T db \
    pg_dump "${OPTIONS[@]}" -U factory factory_docs > "$FILE.part"
fi
# 끝까지 성공한 파일에만 진짜 이름을 준다. 중간에 끊긴 백업을 정상으로 착각하지 않기 위해서다.
mv "$FILE.part" "$FILE"
echo "백업 완료: $FILE ($(du -h "$FILE" | cut -f1))"
