#!/usr/bin/env bash
# 폐쇄망 납품용 이미지 묶음을 만든다. 인터넷이 되는 PC에서 실행한다.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p images
docker compose build
docker compose pull db
docker save factory-doc-api:0.1.0 factory-doc-web:0.1.0 pgvector/pgvector:pg16 | gzip > images/factory-doc-images.tar.gz
(cd images && sha256sum factory-doc-images.tar.gz > SHA256SUMS)
echo "만듦: images/factory-doc-images.tar.gz"
