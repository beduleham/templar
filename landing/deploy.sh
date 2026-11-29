#!/usr/bin/env bash
# Deploys the landing page (index.html + media/) to the FastPass Netlify site.
#   bash landing/deploy.sh
# Auth: NETLIFY_AUTH_TOKEN if set, otherwise the token saved by `netlify login`
# (~/.config/netlify/config.json). The token is never printed.
set -euo pipefail
cd "$(dirname "$0")"
SITE_ID="${NETLIFY_SITE_ID:-566fb10d-0831-4f3d-8234-58b52a9d2a2d}"   # fastpass-ai.netlify.app

bash build.sh
TOKEN="${NETLIFY_AUTH_TOKEN:-$(python3 -I -c "import json,os;c=json.load(open(os.path.expanduser('~/.config/netlify/config.json')));print(c['users'][c['userId']]['auth']['token'])")}"

ZIP="$(mktemp -d)/site.zip"
python3 -I - "$ZIP" <<'EOF'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED) as z:
    for f in ('index.html', 'media/fastpass-motion.mp4', 'media/fastpass-motion-poster.jpg'):
        z.write(f, f)
EOF

DEPLOY_ID=$(curl -sS -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/zip" \
  --data-binary @"$ZIP" "https://api.netlify.com/api/v1/sites/$SITE_ID/deploys" |
  python3 -I -c "import sys,json; print(json.load(sys.stdin)['id'])")
for _ in $(seq 1 60); do
  STATE=$(curl -sS -H "Authorization: Bearer $TOKEN" "https://api.netlify.com/api/v1/deploys/$DEPLOY_ID" |
    python3 -I -c "import sys,json; print(json.load(sys.stdin).get('state'))")
  case "$STATE" in ready) echo "Deployed: https://fastpass-ai.netlify.app ($DEPLOY_ID)"; exit 0;; error) echo "Deploy failed ($DEPLOY_ID)"; exit 1;; esac
  sleep 2
done
echo "Deploy still processing ($DEPLOY_ID)"; exit 1
