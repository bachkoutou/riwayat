#!/bin/sh
# Run wrangler for this project only: the token from app/.env, wrangler's settings and logs kept in
# app/.wrangler-home (never the Mac's shared ~/Library/Preferences/.wrangler, which another project uses),
# no usage reporting. Usage: ./cf.sh <wrangler arguments>
set -e
cd "$(dirname "$0")"
set -a; . ./.env; set +a
export XDG_CONFIG_HOME="$PWD/.wrangler-home"
export WRANGLER_LOG_PATH="$PWD/.wrangler-home/logs"
export WRANGLER_SEND_METRICS=false
export WRANGLER_SEND_ERROR_REPORTS=false
export npm_config_cache="$PWD/.npm-cache"
mkdir -p "$WRANGLER_LOG_PATH"
exec ./node_modules/.bin/wrangler "$@"
