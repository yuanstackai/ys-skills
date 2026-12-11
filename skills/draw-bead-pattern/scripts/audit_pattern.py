#!/usr/bin/env python3
"""检查拼豆矩阵、派生数量与可选平涂预览；不修改输入或进行视觉修格。"""

import argparse
from collections import Counter, deque
import csv
import hashlib
import json
from pathlib import Path
import re


def natural_key(code):
    return tuple((1, int(s)) if s.isdigit() else (0, s.casefold())
                 for s in re.split(r"(\d+)", code)) + ((0, code),)


def positive_int(value):
    return type(value) is int and value > 0


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()


def components(cells):
    pending = set(cells)
    sizes = []
    while pending:
        start = pending.pop()
        queue = deque([start])
        size = 0
        while queue:
            x, y = queue.popleft()
            size += 1
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if neighbor in pending:
                    pending.remove(neighbor)
                    queue.append(neighbor)
        sizes.append(size)
    return sorted(sizes, reverse=True)


def audit(data):
    """标准JSON接口见 references/数据与检查接口.md；错误不静默归一化。"""
    errors, warnings = [], []
    result = {"scope": "matrix_counts_constraints_only", "errors": errors,
              "warnings": warnings, "not_checked": ["reference_similarity", "pdf", "physical_beads"]}
    if not isinstance(data, dict):
        errors.append("根节点须为对象")
        return result
    w, h = data.get("width"), data.get("height")
    grid, palette = data.get("grid"), data.get("palette")
    if not positive_int(w) or not positive_int(h):
        errors.append("width/height须为正整数")
        return result
    if not isinstance(grid, list) or len(grid) != h or any(
            not isinstance(row, list) or len(row) != w for row in grid):
        errors.append("grid行列数与width/height不符")
        return result
    if not isinstance(palette, dict) or not palette:
        errors.append("palette须为非空色号对象")
        return result
    for code, entry in palette.items():
        if not isinstance(code, str) or not code.strip() or code != code.strip():
            errors.append("palette色号须为非空且无首尾空格的字符串")
        rgb = entry.get("rgb") if isinstance(entry, dict) else None
        if not isinstance(rgb, list) or len(rgb) != 3 or any(
                type(v) is not int or not 0 <= v <= 255 for v in rgb):
            errors.append(f"色号{code}须有三个0..255整数rgb，不支持半透明")
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not entry["name"].strip():
            errors.append(f"色号{code}缺少描述名name")
    by_code = {}
    invalid = 0
    for y, row in enumerate(grid, 1):
        for x, code in enumerate(row, 1):
            if code is None:
                continue
            if not isinstance(code, str) or code not in palette:
                invalid += 1
            else:
                by_code.setdefault(code, []).append((x, y))
    if invalid:
        errors.append(f"{invalid}格不是null或已定义色号（空字符串也不作空格）")
    if errors:
        return result
    counts = {code: len(cells) for code, cells in by_code.items()}
    if not counts:
        errors.append("图纸没有放豆格")
        return result
    constraints = data.get("constraints", {})
    if not isinstance(constraints, dict):
        errors.append("constraints须为对象")
        return result
    unknown = set(constraints) - {"max_colors", "min_margin", "allowed_codes", "protected_codes", "single_piece", "inventory_only"}
    if unknown:
        errors.append(f"未知约束键:{sorted(unknown)}；不会静默忽略约束")
    cells = {p for group in by_code.values() for p in group}
    xs, ys = zip(*cells)
    margins = {"left": min(xs)-1, "right": w-max(xs), "top": min(ys)-1, "bottom": h-max(ys)}
    for key in ("max_colors", "min_margin"):
        value = constraints.get(key)
        if value is not None and (type(value) is not int or value < (1 if key == "max_colors" else 0)):
            errors.append(f"{key}类型或范围错误")
    limit = constraints.get("max_colors")
    if positive_int(limit) and len(counts) > limit:
        errors.append(f"实际{len(counts)}色超过上限{limit}")
    margin = constraints.get("min_margin")
    if type(margin) is int and margin >= 0 and min(margins.values()) < margin:
        errors.append(f"实际边距{margins}小于要求{margin}")
    allowed = constraints.get("allowed_codes")
    if allowed is not None:
        if not isinstance(allowed, list) or any(not isinstance(c, str) for c in allowed):
            errors.append("allowed_codes须为色号字符串数组")
        elif set(counts) - set(allowed):
            errors.append(f"使用了候选色库之外的色号:{sorted(set(counts)-set(allowed))}")
    protected = constraints.get("protected_codes", [])
    if not isinstance(protected, list) or any(not isinstance(c, str) for c in protected):
        errors.append("protected_codes须为色号字符串数组")
    elif set(protected) - set(counts):
        errors.append(f"受保护色号消失:{sorted(set(protected)-set(counts))}")
    anchors = data.get("anchors", [])
    if not isinstance(anchors, list):
        errors.append("anchors须为数组")
        anchors = []
    for anchor in anchors:
        if not isinstance(anchor, dict) or not anchor.get("name") or not isinstance(anchor.get("cells"), list) or not anchor["cells"]:
            errors.append("每个anchor须有name和非空cells")
            continue
        for cell in anchor["cells"]:
            if not isinstance(cell, list) or len(cell) != 3:
                errors.append(f"{anchor['name']}:cells须为[x,y,code]数组")
                continue
            x, y, code = cell
            if not positive_int(x) or not positive_int(y) or x > w or y > h or not isinstance(code, str) or code not in palette:
                errors.append(f"{anchor['name']}:非法锚点{cell}")
            elif grid[y-1][x-1] != code:
                errors.append(f"{anchor['name']}:({x},{y})应为{code}，实际{grid[y-1][x-1]}")
    sizes = components(cells)
    if "single_piece" in constraints and type(constraints["single_piece"]) is not bool:
        errors.append("single_piece须为布尔值")
    elif constraints.get("single_piece") is True and len(sizes) != 1:
        errors.append(f"单件作品存在{len(sizes)}个4邻接部件")
    elif len(sizes) > 1:
        warnings.append(f"存在{len(sizes)}个独立部件，请核对是否为分件设计")
    purchase = {code: (n*105 + 99)//100 for code, n in counts.items()}
    for field, computed in (("counts", counts), ("purchase_counts", purchase)):
        if field in data:
            value = data[field]
            if not isinstance(value, dict) or any(type(n) is not int for n in value.values()) or value != computed:
                errors.append(f"{field}与矩阵推导结果不符")
    total = sum(counts.values())
    if "total_beads" in data and (type(data["total_beads"]) is not int or data["total_beads"] != total):
        errors.append("total_beads与矩阵不符")
    inventory = data.get("inventory", {})
    if not isinstance(inventory, dict) or any(not isinstance(c, str) or type(n) is not int or n < 0 for c, n in inventory.items()):
        errors.append("inventory须为色号到非负整数库存的对象")
        inventory = {}
    rows = []
    for code in sorted(counts, key=natural_key):
        stock = inventory.get(code)
        rows.append({"code": code, "name": palette[code]["name"], "actual": counts[code],
                     "purchase": purchase[code], "stock": stock,
                     "shortfall": max(0, purchase[code]-stock) if stock is not None else None})
    if constraints.get("inventory_only") is not None and type(constraints["inventory_only"]) is not bool:
        errors.append("inventory_only须为布尔值")
    if constraints.get("inventory_only") is True:
        for row in rows:
            if row["stock"] is None or row["stock"] < row["actual"]:
                errors.append(f"仅库存模式: {row['code']}实际用量的库存未知或不足")
    if not data.get("palette_source"):
        warnings.append("缺palette_source，未核实采购色卡来源")
    result.update({"width": w, "height": h, "total_beads": total, "color_count": len(counts),
                   "margins": margins, "component_sizes": sizes, "shopping": rows,
                   "single_cell_color_regions": {code: sum(n == 1 for n in components(group)) for code, group in by_code.items()},
                   "matrix_hash": digest({"width":w,"height":h,"grid":grid}),
                   "palette_hash": digest({"palette":palette,"palette_source":data.get("palette_source")})})
    return result


def check_preview(data, path, background):
    """仅检查无文字、无网格的整格平涂预览，允许透明空格。"""
    from PIL import Image
    with Image.open(path) as image:
        image = image.convert("RGBA")
        w, h = data["width"], data["height"]
        step = image.width // w
        if not step or image.size != (w*step, h*step):
            return {"errors": ["预览尺寸不是矩阵的整数倍方格"], "mismatch_cells": None}
        mismatches, samples = 0, []
        for y, row in enumerate(data["grid"]):
            for x, code in enumerate(row):
                crop = image.crop((x*step,y*step,(x+1)*step,(y+1)*step))
                colors = crop.getcolors(maxcolors=2)
                if code is None:
                    extrema = crop.getextrema()
                    good = extrema[3] == (0, 0) or colors == [(step*step, tuple(background)+(255,))]
                else:
                    good = colors == [(step*step, tuple(data["palette"][code]["rgb"])+(255,))]
                if not good:
                    mismatches += 1
                    if len(samples) < 10:
                        samples.append([x+1,y+1,code])
        return {"errors": [f"预览有{mismatches}格与矩阵/色卡不符"] if mismatches else [],
                "mismatch_cells": mismatches, "samples": samples, "cell_pixels": step}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--background", default="#FFFFFF", help="预览空格底色#RRGGBB，默认白；透明空格也可")
    args = parser.parse_args()
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", args.background):
        parser.error("--background须为#RRGGBB")
    output_paths = [p.resolve() for p in (args.report,args.csv) if p]
    input_paths = [p.resolve() for p in (args.input,args.preview) if p]
    if len(set(output_paths)) != len(output_paths) or set(output_paths) & set(input_paths):
        parser.error("输出路径必须互不相同且不能覆盖输入/预览")
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        report = audit(data)
    except (OSError, ValueError) as exc:
        report = {"errors":[f"输入无法读取:{type(exc).__name__}"],"warnings":[]}
    if args.preview and not report["errors"]:
        try:
            background = tuple(int(args.background[i:i+2],16) for i in (1,3,5))
            report["preview"] = check_preview(data,args.preview,background)
            report["errors"].extend(report["preview"]["errors"])
        except (ImportError, OSError, ValueError) as exc:
            report["errors"].append(f"预览未能检查:{type(exc).__name__}（需要可读图像及Pillow）")
    report["passed"] = not report["errors"]
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if args.csv and report["passed"]:
        args.csv.parent.mkdir(parents=True,exist_ok=True)
        with args.csv.open("w",encoding="utf-8-sig",newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["色号","颜色名称","实际数量","建议购买数量（+5%备用）","库存","缺口"])
            for row in report["shopping"]:
                writer.writerow([row[k] for k in ("code","name","actual","purchase","stock","shortfall")])
    print(json.dumps({"passed":report["passed"],"errors":report["errors"],"report":str(args.report)},ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
