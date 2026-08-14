#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
取近两年贵金属月度行情，写出 prices.json，并渲染一张指数化趋势图 chart.svg。

    python3 fetch_prices.py

数据源是雅虎财经的公开 chart 接口（免密钥）：
    GC=F 黄金期货 / SI=F 白银期货 / PL=F 铂金期货

为什么指数化：足金约 ¥1,300/克、白银约 ¥10/克，绝对价格画在同一坐标轴上
银会被压成一条直线。统一以两年前为 100 之后，三条线才能比出"谁涨得更猛"。
"""

import json
import datetime
import urllib.request

SERIES = [
    ("gold", "GC=F", "黄金", "var(--c-gold, #B4841C)"),
    ("platinum", "PL=F", "铂金", "var(--c-diamond, #4A6FA5)"),
    ("silver", "SI=F", "白银", "var(--c-stone, #A63D5B)"),
]

API = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range=2y&interval=1mo"


def fetch(symbol):
    req = urllib.request.Request(
        API.format(symbol), headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    result = data["chart"]["result"][0]
    stamps = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]
    points = []
    for ts, close in zip(stamps, closes):
        if close is None:
            continue
        month = datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m")
        points.append((month, round(close, 2)))
    return points


def build_svg(series_data, width=640, height=260):
    """指数化折线图。左侧留 y 轴标签，底部留年份刻度。"""
    pad_l, pad_r, pad_t, pad_b = 46, 8, 16, 26
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    # 统一以各自第一个点为 100
    indexed = {}
    for key, _sym, _label, _color in SERIES:
        pts = series_data[key]
        base = pts[0][1]
        indexed[key] = [(m, v / base * 100.0) for m, v in pts]

    n = max(len(v) for v in indexed.values())
    all_vals = [v for pts in indexed.values() for _m, v in pts]
    lo, hi = min(all_vals), max(all_vals)
    span = hi - lo or 1.0
    lo -= span * 0.08
    hi += span * 0.08

    def x_of(i):
        return pad_l + (plot_w * i / (n - 1) if n > 1 else 0)

    def y_of(val):
        return pad_t + plot_h * (1 - (val - lo) / (hi - lo))

    out = []
    out.append(
        '<svg viewBox="0 0 %d %d" width="100%%" role="img" '
        'aria-label="近两年黄金、铂金、白银价格指数化走势" '
        'style="display:block;max-width:100%%;height:auto;font-family:inherit">'
        % (width, height)
    )

    # 纵轴标题：说清楚刻度是指数不是价格
    out.append(
        '<text x="2" y="%.1f" font-size="9" fill="var(--faint,#8A96A5)" '
        'transform="rotate(-90 2 %.1f)" text-anchor="middle">指数（起点=100）</text>'
        % (pad_t + plot_h / 2, pad_t + plot_h / 2)
    )

    # 横向网格 + y 轴刻度
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        val = lo + (hi - lo) * frac
        y = y_of(val)
        out.append(
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
            'stroke="var(--hairline,#E3E6EB)" stroke-width="1"/>'
            % (pad_l, y, width - pad_r, y)
        )
        out.append(
            '<text x="%.1f" y="%.1f" text-anchor="end" font-size="9" '
            'fill="var(--faint,#8A96A5)" '
            'style="font-variant-numeric:tabular-nums">%d</text>'
            % (pad_l - 5, y + 3, round(val))
        )

    # 年份刻度：每逢 1 月标一次
    months = [m for m, _v in indexed["gold"]]
    for i, m in enumerate(months):
        if m.endswith("-01") or i == 0:
            out.append(
                '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="9" '
                'fill="var(--faint,#8A96A5)">%s</text>'
                % (x_of(i), height - 8, m[:4])
            )

    # 三条折线 + 末端圆点
    for key, _sym, label, color in SERIES:
        pts = indexed[key]
        d = " ".join(
            ("M" if i == 0 else "L") + "%.1f %.1f" % (x_of(i), y_of(v))
            for i, (_m, v) in enumerate(pts)
        )
        out.append(
            '<path d="%s" fill="none" stroke="%s" stroke-width="2" '
            'stroke-linejoin="round" stroke-linecap="round"/>' % (d, color)
        )
        last_i = len(pts) - 1
        out.append(
            '<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>'
            % (x_of(last_i), y_of(pts[last_i][1]), color)
        )

    out.append("</svg>")
    return "".join(out)


def build_legend(series_data):
    items = []
    for key, _sym, label, color in SERIES:
        pts = series_data[key]
        change = (pts[-1][1] / pts[0][1] - 1) * 100
        items.append(
            '<span style="display:inline-flex;align-items:center;gap:5px">'
            '<span style="width:10px;height:2px;background:%s;display:inline-block"></span>'
            '%s <b style="font-variant-numeric:tabular-nums">%+.0f%%</b></span>'
            % (color, label, change)
        )
    return (
        '<div style="display:flex;gap:14px;flex-wrap:wrap;font-size:12px;'
        'color:var(--muted,#5F6B7A);margin-top:6px">%s</div>' % "".join(items)
    )


def main():
    series_data = {}
    for key, symbol, _label, _color in SERIES:
        series_data[key] = fetch(symbol)
        print("%-9s %2d points  %s -> %s" % (
            key, len(series_data[key]),
            series_data[key][0][0], series_data[key][-1][0]))

    payload = {
        "updated": datetime.datetime.now().strftime("%Y-%m-%d"),
        "source": "Yahoo Finance chart API (GC=F / SI=F / PL=F), 月度收盘",
        "series": {k: [{"month": m, "usd": v} for m, v in pts]
                   for k, pts in series_data.items()},
    }
    with open("prices.json", "w") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)

    svg = build_svg(series_data)
    legend = build_legend(series_data)
    with open("chart.svg", "w") as fh:
        fh.write(svg)
    with open("chart-block.html", "w") as fh:
        fh.write(svg + "\n" + legend + "\n")

    print("\n写出 prices.json / chart.svg / chart-block.html")
    for key, _s, label, _c in SERIES:
        pts = series_data[key]
        print("  %s 两年 %+.0f%%（%.2f -> %.2f）" % (
            label, (pts[-1][1] / pts[0][1] - 1) * 100, pts[0][1], pts[-1][1]))


if __name__ == "__main__":
    main()
