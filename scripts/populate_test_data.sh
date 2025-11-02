#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
API_BASE="http://127.0.0.1:8010"

upload_for_user() {
  local uid="$1"
  local pid="default-${uid}"
  echo "==> Populating for ${uid} (${pid})"
  for f in \
    "${PROJECT_ROOT}/test_files/project1_ai_chatbot/scenario_A/consultant_draft.txt" \
    "${PROJECT_ROOT}/test_files/project1_ai_chatbot/scenario_A/email_exchange.txt" \
    "${PROJECT_ROOT}/test_files/project1_ai_chatbot/scenario_A/freelancer_clarifications.txt" \
    "${PROJECT_ROOT}/test_files/project1_ai_chatbot/scenario_A/project_explanation.txt"; do
    echo "Uploading: $(basename "$f")"
    curl -s -X POST "${API_BASE}/chatbot/upload-kb?project_id=${pid}&user_id=${uid}" \
      -F "file=@${f}" | python3 -m json.tool || echo "Upload failed"
    echo ""
  done
}

for i in 1 2 3 4 5 6; do
  printf -v N "%03d" "$i"
  upload_for_user "user_${N}"
done

echo "==> Populate complete"


