#!/usr/bin/env bash
set -euo pipefail

# Prune legacy Ujang runtime/cache files from local working tree of branch `dadang`
echo "[Prune Dadang] Cleaning legacy Ujang runtime & cache artifacts..."

REMOVE_PATHS=(
  ".hermes/state.db"
  ".hermes/models_dev_cache.json"
  ".hermes/models_dev_cache.etag"
  ".hermes/.skills_prompt_snapshot.json"
  ".hermes/ollama_cloud_models_cache.json"
  ".hermes/provider_models_cache.json"
  ".hermes/gateway.lock"
  ".hermes/gateway.pid"
  ".hermes/gateway-starts.log"
  ".hermes/gateway_state.json"
  ".hermes/auth.lock"
  ".hermes/.mcp-discovery.lock"
)

for p in "${REMOVE_PATHS[@]}"; do
  if [ -e "${p}" ]; then
    rm -rf "${p}"
    echo "  removed ${p}"
  fi
done

echo "[Prune Dadang] Done."
