#!/usr/bin/env python3
"""
拼豆图纸生成器 — 将像素化后的 JSON 数据渲染为可视化图纸 (HTML)。

用法:
    python3 generate_pattern.py <pixel_data.json> [--output OUTPUT.html] [--style classic|modern|pegboard]

参数:
    pixel_data.json  由 pixelate_image.py 输出的 JSON 文件
    --output          输出 HTML 文件路径（默认: pattern.html）
    --style           视觉风格: classic(经典网格) | modern(现代圆点) | pegboard(模拟钉板)（默认: pegboard）
"""

import argparse
import json
import sys
from pathlib import Path


def generate_html(data: dict, style: str) -> str:
    """根据像素数据和风格生成完整的 HTML 图纸"""
    grid = data["grid"]
    width, height = data["size"]
    colors_used = data["colors_used"]
    total_beads = data["total_beads"]
    brand = data.get("brand", "MARD")

    # 构建颜色 ID → HEX 映射
    color_map = {c["id"]: c["hex"] for c in colors_used}
    color_info = {c["id"]: c for c in colors_used}

    # ── 生成网格 HTML ──
    if style == "pegboard":
        bead_class = "bead-pegboard"
        cell_size = 22  # px
    elif style == "modern":
        bead_class = "bead-modern"
        cell_size = 20
    else:
        bead_class = "bead-classic"
        cell_size = 18

    grid_html_parts = []
    empty_count = 0
    for y, row in enumerate(grid):
        for x, cid in enumerate(row):
            if cid is None:
                # 空位：无豆，仅显示钉板底板
                grid_html_parts.append(f'<div class="bead-empty"></div>')
                empty_count += 1
            else:
                hex_color = color_map.get(cid, "#CCCCCC")
                info = color_info.get(cid, {})
                grid_html_parts.append(
                    f'<div class="{bead_class}" '
                    f'style="background:{hex_color}" '
                    f'title="{info.get("name", cid)} (行{y+1}列{x+1})">'
                    f'<span class="bead-highlight"></span>'
                    f'<span class="bead-label">{cid}</span>'
                    f"</div>"
                )

    grid_html = "".join(grid_html_parts)

    # ── 生成颜色图例 HTML ──
    legend_items = []
    for c in colors_used:
        legend_items.append(
            f'<div class="legend-item">'
            f'<span class="legend-swatch" style="background:{c["hex"]}"></span>'
            f'<span class="legend-name">{c["name"]}</span>'
            f'<span class="legend-count">×{c["count"]}</span>'
            f"</div>"
        )
    legend_html = "".join(legend_items)

    # ── 网格坐标轴标注 ──
    col_labels = "".join(
        f'<div class="axis-label col-label">{x+1}</div>' for x in range(width)
    )
    row_labels = "".join(
        f'<div class="axis-label row-label">{y+1}</div>' for y in range(height)
    )

    # ── 完整 HTML ──
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0, user-scalable=yes">
<title>拼豆图纸 — {width}×{height}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    background: #F5F0EB;
    color: #333;
    padding: 16px;
    max-width: 100vw;
    overflow-x: auto;
}}
.header {{
    text-align: center;
    margin-bottom: 20px;
}}
.header h1 {{
    font-size: 22px;
    font-weight: 700;
    color: #2C3E50;
}}
.header .meta {{
    font-size: 14px;
    color: #7F8C8D;
    margin-top: 4px;
}}
.header .meta span {{
    margin: 0 8px;
}}

/* ── 网格样式 ── */
.grid-section {{
    display: flex;
    justify-content: center;
    margin-bottom: 24px;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
}}
.grid-wrapper {{
    display: inline-block;
    padding: 12px;
    background: #FFF;
    border-radius: 12px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.08);
}}
.grid-labels-top {{
    display: flex;
    padding-left: 32px;
    margin-bottom: 2px;
}}
.grid-labels-left {{
    display: flex;
    flex-direction: column;
    float: left;
    margin-right: 2px;
    margin-top: 0;
}}
.axis-label {{
    font-size: 9px;
    color: #999;
    text-align: center;
    display: flex;
    align-items: center;
    justify-content: center;
    user-select: none;
}}
.col-label {{
    width: {cell_size}px;
    height: 24px;
}}
.row-label {{
    width: 28px;
    height: {cell_size}px;
}}
.bead-grid {{
    display: grid;
    grid-template-columns: repeat({width}, {cell_size}px);
    grid-template-rows: repeat({height}, {cell_size}px);
    gap: 1px;
    background: #E0D8CF;
    border: 2px solid #B0A898;
    border-radius: 3px;
    padding: 1px;
}}

/* 经典网格风格 */
.bead-classic {{
    width: {cell_size}px;
    height: {cell_size}px;
    border-radius: 2px;
    box-shadow: inset 1px 1px 2px rgba(255,255,255,0.4), inset -1px -1px 2px rgba(0,0,0,0.15);
}}

/* 现代圆点风格 */
.bead-modern {{
    width: {cell_size}px;
    height: {cell_size}px;
    border-radius: 50%;
    box-shadow: 1px 1px 3px rgba(0,0,0,0.2), inset 1px 1px 2px rgba(255,255,255,0.3);
}}

/* 钉板仿真风格 */
.bead-pegboard {{
    width: {cell_size}px;
    height: {cell_size}px;
    border-radius: 50%;
    box-shadow:
        inset 2px 2px 4px rgba(255,255,255,0.5),
        inset -2px -2px 4px rgba(0,0,0,0.2),
        1px 1px 3px rgba(0,0,0,0.25);
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    cursor: pointer;
}}
.bead-pegboard .bead-highlight {{
    position: absolute;
    top: 15%;
    left: 18%;
    width: 30%;
    height: 30%;
    border-radius: 50%;
    background: rgba(255,255,255,0.45);
    pointer-events: none;
}}
.bead-pegboard .bead-label {{
    position: relative;
    z-index: 1;
    font-size: 6.5px;
    font-weight: 700;
    color: rgba(0,0,0,0.55);
    text-shadow: 0 0 1px rgba(255,255,255,0.6);
    line-height: 1;
    pointer-events: none;
    user-select: none;
}}
/* 空位：无豆 */
.bead-empty {{
    width: {cell_size}px;
    height: {cell_size}px;
    border-radius: 3px;
    background: #F5F0EB;
    box-shadow: inset 1px 1px 1px rgba(0,0,0,0.06);
}}
/* 经典 & 现代 也有标签 */
.bead-classic, .bead-modern {{
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
}}
.bead-classic .bead-label,
.bead-modern .bead-label {{
    font-size: 6px;
    font-weight: 700;
    color: rgba(0,0,0,0.5);
    text-shadow: 0 0 1px rgba(255,255,255,0.5);
    line-height: 1;
    user-select: none;
}}
.bead-classic .bead-highlight,
.bead-modern .bead-highlight {{
    display: none;
}}

/* ── 图例样式 ── */
.legend-section {{
    margin-bottom: 24px;
}}
.legend-section h2 {{
    font-size: 18px;
    font-weight: 600;
    color: #2C3E50;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 2px solid #E0D8CF;
}}
.legend-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 8px;
}}
.legend-item {{
    display: flex;
    align-items: center;
    background: #FFF;
    padding: 8px 12px;
    border-radius: 8px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}}
.legend-swatch {{
    width: 20px;
    height: 20px;
    border-radius: 50%;
    margin-right: 10px;
    flex-shrink: 0;
    box-shadow: inset 0 1px 2px rgba(255,255,255,0.4), inset 0 -1px 2px rgba(0,0,0,0.15);
}}
.legend-name {{
    flex: 1;
    font-size: 14px;
    font-weight: 500;
}}
.legend-count {{
    font-size: 14px;
    color: #E67E22;
    font-weight: 700;
    min-width: 40px;
    text-align: right;
}}

/* ── 材料清单 ── */
.material-list {{
    margin-bottom: 24px;
}}
.material-list h2 {{
    font-size: 18px;
    font-weight: 600;
    color: #2C3E50;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 2px solid #E0D8CF;
}}
.material-table {{
    width: 100%;
    background: #FFF;
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}}
.material-table table {{
    width: 100%;
    border-collapse: collapse;
}}
.material-table th {{
    background: #34495E;
    color: #FFF;
    font-size: 13px;
    font-weight: 600;
    padding: 10px 12px;
    text-align: center;
}}
.material-table td {{
    padding: 10px 12px;
    font-size: 14px;
    text-align: center;
    border-bottom: 1px solid #F0EDE8;
}}
.material-table .swatch-cell {{
    width: 30px;
    padding: 6px;
}}
.material-table .swatch-dot {{
    width: 18px;
    height: 18px;
    border-radius: 50%;
    display: inline-block;
    vertical-align: middle;
    box-shadow: inset 0 1px 2px rgba(255,255,255,0.4), inset 0 -1px 2px rgba(0,0,0,0.15);
}}
.material-table .name-cell {{
    text-align: left;
    font-weight: 500;
}}
.material-table .count-cell {{
    font-weight: 700;
    color: #E67E22;
}}
.material-table .pkg-cell {{
    color: #7F8C8D;
    font-size: 13px;
}}
.total-row td {{
    font-weight: 700;
    background: #FDF2E9;
    color: #E67E22;
    border-top: 2px solid #E67E22;
}}

/* ── 响应式 ── */
@media (max-width: 600px) {{
    .header h1 {{ font-size: 18px; }}
    .legend-grid {{ grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); }}
    .legend-item {{ padding: 6px 10px; }}
    .legend-name {{ font-size: 12px; }}
    .material-table th, .material-table td {{ font-size: 12px; padding: 8px 6px; }}
}}
</style>
</head>
<body>

<div class="header">
    <h1>🧩 拼豆图纸</h1>
    <div class="meta">
        <span>网格: {width}×{height}</span>
        <span>|</span>
        <span>色卡: {brand}</span>
        <span>|</span>
        <span>成品豆数: {total_beads}</span>
        {f'<span>|</span><span>留空: {empty_count}</span>' if empty_count else ''}
        <span>|</span>
        <span>颜色: {len(colors_used)} 种</span>
    </div>
</div>

<div class="grid-section">
    <div class="grid-wrapper">
        <div class="grid-labels-top">{col_labels}</div>
        <div style="display:flex;">
            <div class="grid-labels-left">{row_labels}</div>
            <div class="bead-grid">{grid_html}</div>
        </div>
    </div>
</div>

<div class="legend-section">
    <h2>🎨 颜色图例</h2>
    <div class="legend-grid">{legend_html}</div>
</div>

<div class="material-list">
    <h2>📋 材料清单</h2>
    <div class="material-table">
        <table>
            <thead>
                <tr>
                    <th>色样</th>
                    <th>颜色名称</th>
                    <th>编号</th>
                    <th>数量</th>
                    <th>参考包数</th>
                </tr>
            </thead>
            <tbody>
"""

    # 材料清单行
    pkg_size = 1000  # Perler 标准包 1000 颗
    for c in colors_used:
        pkgs = max(1, -(-c["count"] // pkg_size))  # 向上取整
        html += (
            f'<tr>'
            f'<td class="swatch-cell"><span class="swatch-dot" style="background:{c["hex"]}"></span></td>'
            f'<td class="name-cell">{c["name"]}</td>'
            f'<td>{c["id"]}</td>'
            f'<td class="count-cell">{c["count"]}</td>'
            f'<td class="pkg-cell">{pkgs} 包</td>'
            f"</tr>"
        )

    html += f"""
                <tr class="total-row">
                    <td></td>
                    <td>合计</td>
                    <td></td>
                    <td>{total_beads}</td>
                    <td>{sum(max(1, -(-c["count"] // pkg_size)) for c in colors_used)} 包</td>
                </tr>
            </tbody>
        </table>
    </div>
</div>

</body>
</html>"""

    return html


def main():
    parser = argparse.ArgumentParser(description="拼豆图纸生成器")
    parser.add_argument("pixel_data", help="像素数据 JSON 文件路径")
    parser.add_argument(
        "--output", "-o", default="pattern.html", help="输出 HTML 文件路径"
    )
    parser.add_argument(
        "--style",
        choices=["classic", "modern", "pegboard"],
        default="pegboard",
        help="视觉风格 (默认: pegboard)",
    )
    args = parser.parse_args()

    if not Path(args.pixel_data).exists():
        print(f"错误: 找不到数据文件 {args.pixel_data}", file=sys.stderr)
        sys.exit(1)

    with open(args.pixel_data, "r", encoding="utf-8") as f:
        data = json.load(f)

    html = generate_html(data, args.style)

    Path(args.output).write_text(html, encoding="utf-8")
    print(f"✅ 图纸生成完成 → {args.output}", file=sys.stderr)
    print(f"   风格: {args.style}", file=sys.stderr)
    print(f"   网格: {data['size'][0]}×{data['size'][1]}", file=sys.stderr)
    print(f"   总豆数: {data['total_beads']}", file=sys.stderr)


if __name__ == "__main__":
    main()
