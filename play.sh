#!/bin/sh
# Builds the game, starts the server and prints a link to share.
cd "$(dirname "$0")" || exit 1
PATH="$HOME/.local/bin:$PATH"
[ -d node_modules ] || npm install || exit 1
npx vite build --logLevel warn || exit 1
exec node server/index.ts --tunnel
