#!/bin/bash
# 把 Artifact 片段（无 doctype/head/body）包成 GitHub Pages 用的完整独立网页。
#
#   ./build.sh <片段文件>        # 默认读 digest-fragment.html
#
# 片段里只有 <title>、<style> 和页面内容 —— 这里补上 doctype、viewport、
# favicon、以及社媒分享用的 meta。输出到 index.html。

set -euo pipefail

FRAGMENT="${1:-digest-fragment.html}"
OUT="index.html"

if [[ ! -f "$FRAGMENT" ]]; then
  echo "找不到片段文件：$FRAGMENT" >&2
  exit 1
fi

TODAY=$(TZ=Asia/Shanghai date +%Y-%m-%d)

{
  cat <<'HEAD'
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="description" content="每日珠宝行业简报：金价、钻石与彩宝行情、流行趋势、社媒热点、商家与独立设计师动态。">
<meta property="og:title" content="珠宝日报">
<meta property="og:description" content="每日珠宝行业简报 · 价格 / 趋势 / 社媒 / 商家 / 独立设计师">
<meta property="og:type" content="article">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="珠宝日报">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>%F0%9F%92%8E</text></svg>">
HEAD

  # 片段自带 <title> 和 <style>，原样放进 head 之后再开 body。
  # <title>/<style> 在 body 里也能生效，所以整段直接落到 body 即可。
  cat <<'MID'
</head>
<body>
MID

  cat "$FRAGMENT"

  cat <<'FOOT'
</body>
</html>
FOOT
} > "$OUT"

echo "已生成 $OUT（$TODAY，$(wc -c < "$OUT") 字节）"
