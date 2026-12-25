#!/usr/bin/env bash
# Docker 없이 Linux에 설치된 PostgreSQL 16 + pgvector에 DB를 만든다.
# 실행: sudo POSTGRES_PASSWORD=비밀번호 scripts/native_db.sh [DB이름]
set -euo pipefail
DB="${1:-factory_docs}"
: "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD를 지정하세요}"
[[ "$DB" =~ ^[a-z_]+$ ]] || { echo "DB 이름은 영문 소문자와 _만 쓸 수 있습니다" >&2; exit 1; }

cd /
runuser -u postgres -- psql -v ON_ERROR_STOP=1 -v pw="$POSTGRES_PASSWORD" <<'SQL'
SELECT 'CREATE ROLE factory LOGIN' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'factory') \gexec
ALTER ROLE factory PASSWORD :'pw';
SQL
runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_database WHERE datname = '$DB'" | grep -q 1 \
  || runuser -u postgres -- createdb -O factory "$DB"
# pgvector 0.6은 일반 계정이 설치할 수 없어 관리자 계정으로 미리 설치한다.
runuser -u postgres -- psql -v ON_ERROR_STOP=1 -d "$DB" -c "CREATE EXTENSION IF NOT EXISTS vector"
echo "준비됨: postgresql://factory:***@localhost:5432/$DB"
