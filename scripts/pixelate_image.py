#!/usr/bin/env python3
"""
拼豆像素化引擎 — 将图片转换为拼豆色块网格。

支持多厂家色卡方案（MARD / Coco / DMC / 卡卡 / 咪小窝 / 漫漫 / 盼盼），
颜色数据从 references/colors/{brand}.json 动态加载。

用法:
    python3 pixelate_image.py <input_image> [--brand MARD] [--width 29] [--height 29] [--output OUTPUT]

参数:
    input_image      输入图片路径
    --brand          厂家色卡方案 (默认 MARD)，可用 --list-brands 查看
    --width W        目标网格宽度（默认 29）
    --height H       目标网格高度（默认 29）
    --exclude IDS    排除的颜色编号，逗号分隔
    --bg-ids IDS     背景颜色编号，逗号分隔，匹配的像素留空不填豆
    --list-brands    列出所有可用厂家色卡后退出
    --output OUTPUT  输出 JSON 文件路径（默认输出到 stdout）

输出 JSON 结构:
{
    "brand": "MARD",
    "grid": [[cid_or_null, ...], ...],
    "size": [width, height],
    "colors_used": [{"id": "A01", "name": "A01", "hex": "#FAF4C8", "count": N}, ...],
    "total_beads": N
}
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("错误: 需要安装 Pillow 库。运行: pip install Pillow", file=sys.stderr)
    sys.exit(1)

# ── 色卡数据目录 ─────────────────────────────────────────────
COLORS_DIR = Path(__file__).parent.parent / "references" / "colors"

# 厂家中文名映射
BRAND_NAMES = {
    "MARD": "MARD（码鞍）",
    "Coco": "Coco",
    "DMC": "DMC",
    "卡卡": "卡卡",
    "咪小窝": "咪小窝",
    "漫漫": "漫漫",
    "盼盼": "盼盼",
}


def list_brands() -> list:
    """列出所有可用的厂家色卡"""
    brands = []
    if COLORS_DIR.exists():
        for f in sorted(COLORS_DIR.glob("*.json")):
            name = f.stem
            count = len(json.loads(f.read_text(encoding="utf-8")))
            display = BRAND_NAMES.get(name, name)
            brands.append({"id": name, "name": display, "color_count": count})
    return brands


def load_brand_colors(brand: str) -> list:
    """从 JSON 文件加载指定厂家的颜色列表"""
    color_file = COLORS_DIR / f"{brand}.json"
    if not color_file.exists():
        available = [f.stem for f in COLORS_DIR.glob("*.json")]
        print(
            f"错误: 找不到厂家 '{brand}' 的色卡文件。可用: {', '.join(available)}",
            file=sys.stderr,
        )
        sys.exit(1)

    raw = json.loads(color_file.read_text(encoding="utf-8"))
    colors = []
    for key, val in raw.items():
        hex_val = val.get("HEX", "#000000")
        rgb_str = val.get("color", "rgb(0,0,0)")
        # 解析 "rgb(r, g, b)" 格式
        m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", rgb_str)
        if m:
            rgb = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
        else:
            rgb = hex_to_rgb(hex_val)
        cid = val.get("num", key)
        colors.append({"id": cid, "name": cid, "hex": hex_val, "rgb": rgb})
    return colors


def hex_to_rgb(hex_color: str) -> tuple:
    """将 HEX 颜色转为 RGB 元组"""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_lab(rgb: tuple) -> tuple:
    """将 sRGB 转为 CIE Lab 色彩空间 (D65 光源)"""
    r, g, b = [x / 255.0 for x in rgb]

    def srgb_inv(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = srgb_inv(r), srgb_inv(g), srgb_inv(b)

    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041

    ref_x, ref_y, ref_z = 0.95047, 1.0, 1.08883

    def xyz_fn(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = xyz_fn(x / ref_x), xyz_fn(y / ref_y), xyz_fn(z / ref_z)

    L = max(0, 116 * fy - 16)
    a = 500 * (fx - fy)
    b_lab = 200 * (fy - fz)
    return (L, a, b_lab)


def delta_e_cie76(c1: tuple, c2: tuple) -> float:
    """计算两个 Lab 颜色之间的 CIE76 色差"""
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(c1, c2)))


# ── 颜色匹配缓存（加速重复颜色匹配）──────────────────────────
_lab_cache = {}


def find_best_bead_color(pixel_rgb: tuple, bead_colors: list) -> dict:
    """为给定 RGB 找到最接近的拼豆颜色"""
    if pixel_rgb in _lab_cache:
        pixel_lab = _lab_cache[pixel_rgb]
    else:
        pixel_lab = rgb_to_lab(pixel_rgb)
        _lab_cache[pixel_rgb] = pixel_lab

    best_color = None
    best_distance = float("inf")

    for color in bead_colors:
        if "lab" in color:
            bead_lab = color["lab"]
        else:
            bead_lab = rgb_to_lab(color["rgb"])
            color["lab"] = bead_lab

        distance = delta_e_cie76(pixel_lab, bead_lab)

        if distance < best_distance:
            best_distance = distance
            best_color = color

    return best_color


def pixelate_image(
    image_path: str,
    width: int,
    height: int,
    brand: str = "MARD",
    exclude_ids: list = None,
    bg_ids: list = None,
) -> dict:
    """核心函数：将图片像素化为拼豆网格"""
    all_colors = load_brand_colors(brand)
    exclude_ids = set(exclude_ids or [])
    available_colors = [c for c in all_colors if c["id"] not in exclude_ids]
    bg_ids = set(bg_ids or [])

    # 预计算 Lab 值
    for c in available_colors:
        c["lab"] = rgb_to_lab(c["rgb"])

    img = Image.open(image_path).convert("RGB")

    # 保持宽高比裁剪（中心裁剪）
    img_w, img_h = img.size
    target_ratio = width / height
    img_ratio = img_w / img_h

    if img_ratio > target_ratio:
        new_w = int(img_h * target_ratio)
        offset = (img_w - new_w) // 2
        img = img.crop((offset, 0, offset + new_w, img_h))
    elif img_ratio < target_ratio:
        new_h = int(img_w / target_ratio)
        offset = (img_h - new_h) // 2
        img = img.crop((0, offset, img_w, offset + new_h))

    img = img.resize((width, height), Image.LANCZOS)

    grid = []
    color_counts = {}

    for y in range(height):
        row = []
        for x in range(width):
            pixel_rgb = img.getpixel((x, y))
            best = find_best_bead_color(pixel_rgb, available_colors)
            if best["id"] in bg_ids:
                row.append(None)
            else:
                row.append(best["id"])
                color_counts[best["id"]] = color_counts.get(best["id"], 0) + 1
        grid.append(row)

    # 构建使用的颜色列表
    color_lookup = {c["id"]: c for c in all_colors}
    colors_used = []
    for cid, count in color_counts.items():
        info = color_lookup.get(cid, {})
        colors_used.append(
            {
                "id": cid,
                "name": info.get("name", cid),
                "hex": info.get("hex", "#CCCCCC"),
                "count": count,
            }
        )

    colors_used.sort(key=lambda x: x["id"])

    return {
        "brand": brand,
        "grid": grid,
        "size": [width, height],
        "colors_used": colors_used,
        "total_beads": sum(1 for row in grid for cell in row if cell is not None),
    }


def main():
    parser = argparse.ArgumentParser(description="拼豆像素化引擎")
    parser.add_argument("input_image", nargs="?", help="输入图片路径")
    parser.add_argument("--brand", default="MARD", help="厂家色卡方案 (默认 MARD)")
    parser.add_argument("--width", type=int, default=29, help="目标网格宽度 (默认 29)")
    parser.add_argument("--height", type=int, default=29, help="目标网格高度 (默认 29)")
    parser.add_argument(
        "--exclude", type=str, default="",
        help="排除的颜色编号，逗号分隔，例如 'T01' 或 'T01,Q03'",
    )
    parser.add_argument(
        "--bg-ids", type=str, default="",
        help="背景颜色编号，逗号分隔，匹配的像素留空不填豆",
    )
    parser.add_argument("--output", "-o", help="输出 JSON 文件路径 (默认输出到 stdout)")
    parser.add_argument("--list-brands", action="store_true", help="列出可用厂家色卡后退出")
    args = parser.parse_args()

    if args.list_brands:
        brands = list_brands()
        print("可用厂家色卡方案:")
        for b in brands:
            print(f"  {b['id']:8s}  {b['color_count']:3d} 色  {b['name']}")
        return

    if not args.input_image:
        parser.error("请提供输入图片路径，或使用 --list-brands 查看可用色卡")

    if not Path(args.input_image).exists():
        print(f"错误: 找不到图片文件 {args.input_image}", file=sys.stderr)
        sys.exit(1)

    if args.width < 2 or args.height < 2:
        print("错误: 网格尺寸至少为 2x2", file=sys.stderr)
        sys.exit(1)

    if args.width > 200 or args.height > 200:
        print("错误: 网格尺寸不能超过 200x200", file=sys.stderr)
        sys.exit(1)

    exclude_ids = [s.strip() for s in args.exclude.split(",") if s.strip()]
    bg_ids = [s.strip() for s in args.bg_ids.split(",") if s.strip()]
    result = pixelate_image(
        args.input_image, args.width, args.height,
        brand=args.brand, exclude_ids=exclude_ids, bg_ids=bg_ids,
    )
    json_output = json.dumps(result, ensure_ascii=False, indent=2)

    if args.output:
        Path(args.output).write_text(json_output, encoding="utf-8")
        print(f"✅ 像素化完成 → {args.output}", file=sys.stderr)
        print(f"   厂家: {args.brand}", file=sys.stderr)
        print(f"   网格: {args.width}x{args.height}", file=sys.stderr)
        print(f"   总豆数: {result['total_beads']}", file=sys.stderr)
        print(f"   颜色种数: {len(result['colors_used'])}", file=sys.stderr)
    else:
        print(json_output)


if __name__ == "__main__":
    main()
