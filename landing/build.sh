#!/usr/bin/env bash
# Wraps fastpass.html (page content only) into a standalone index.html
# that can be hosted anywhere (Vercel, Netlify, GitHub Pages, any static host).
set -euo pipefail
cd "$(dirname "$0")"
{
  printf '<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
  printf '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
  printf '<style>:root{padding-top:env(safe-area-inset-top);padding-bottom:env(safe-area-inset-bottom)}body{margin:0}img{max-width:100%%}[hidden]{display:none!important}</style>\n'
  printf '</head>\n<body>\n'
  cat fastpass.html
  printf '\n</body>\n</html>\n'
} > index.html
echo "Built landing/index.html"
