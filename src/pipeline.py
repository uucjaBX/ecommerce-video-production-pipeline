#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""带货短视频批量生产流水线：卖点表 → 分镜/口播/提示词 → 素材归档 → 成片命名 → 千川台账。"""
import argparse, csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def safe_name(s, forbidden):
    for ch in forbidden:
        s = s.replace(ch, "")
    return s.strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--products", default=os.path.join(ROOT, "examples", "sample_products.json"))
    ap.add_argument("--library", default=os.path.join(ROOT, "examples", "sample_shot_library.json"))
    ap.add_argument("--naming", default=os.path.join(ROOT, "config", "naming_rules.json"))
    ap.add_argument("--stages", default=os.path.join(ROOT, "config", "production_stages.json"))
    ap.add_argument("--output", default=os.path.join(ROOT, "output"))
    args = ap.parse_args()

    products = json.load(open(args.products, encoding="utf-8"))
    library = json.load(open(args.library, encoding="utf-8"))
    naming = json.load(open(args.naming, encoding="utf-8"))
    stages = json.load(open(args.stages, encoding="utf-8"))
    os.makedirs(args.output, exist_ok=True)
    forbidden = naming["forbidden_chars"]

    pack = {"stages": stages["stages"], "shots": [], "prompts": [], "assets": [], "finals": [], "ledger": []}
    seen = set()
    order = ["钩子", "卖点", "场景", "促单"]
    for p in products:
        base = safe_name("%s_%s_%s" % (p["brand"], p["product"], p["angle"]), forbidden)
        final_name = safe_name(naming["final_pattern"].format(
            brand=p["brand"], product=p["product"], angle=p["angle"], version="v1", date="20261228"), forbidden)
        for idx, key in enumerate(order):
            tpl = library[key]
            point = p["selling_points"][min(idx - 1 if idx >= 1 else 0, len(p["selling_points"]) - 1)]
            vo = tpl["vo_tpl"].format(hook=p["hook"], product=p["product"], point=point, audience=p["audience"])
            visual = tpl["visual_tpl"].format(product=p["product"], hook=p["hook"])
            dedup = (final_name, key)
            if dedup in seen:
                continue
            seen.add(dedup)
            shot_no = "%s_S%02d" % (final_name, idx + 1)
            pack["shots"].append({"shot_id": shot_no, "final_name": final_name, "stage": key,
                                  "duration": tpl["duration"], "shot": tpl["shot"], "vo": vo})
            pack["prompts"].append({"shot_id": shot_no, "prompt": visual + "；商品：" + p["product"]})
            pack["assets"].append({"asset_id": safe_name(naming["asset_pattern"].format(
                brand=p["brand"], product=p["product"], scene=key, version="v1"), forbidden),
                "final_name": final_name, "scene": key, "status": "待生成"})
        pack["finals"].append({"final_name": final_name, "brand": p["brand"], "product": p["product"],
                               "angle": p["angle"], "version": "v1", "duration": sum(library[k]["duration"] for k in order),
                               "qc_status": "待复核"})
        pack["ledger"].append({"material_id": final_name, "product": p["product"], "angle": p["angle"],
                               "version": "v1", "account": "", "plan_name": "", "status": "待上传", "owner": ""})

    def write_csv(fname, rows):
        if not rows: return
        with open(os.path.join(args.output, fname), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)

    with open(os.path.join(args.output, "production_pack.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(pack, f, ensure_ascii=False, indent=2); f.write("\n")
    write_csv("分镜与口播表.csv", pack["shots"])
    write_csv("参考图提示词清单.csv", pack["prompts"])
    write_csv("素材归档清单.csv", pack["assets"])
    write_csv("千川投放素材台账.csv", pack["ledger"])

    print("=== 带货短视频批量生产流水线 ===")
    print("商品=%d｜成片=%d｜分镜=%d｜参考图提示词=%d｜素材条目=%d｜投放台账=%d" % (
        len(products), len(pack["finals"]), len(pack["shots"]), len(pack["prompts"]), len(pack["assets"]), len(pack["ledger"])))
    for f in pack["finals"]:
        print(" - %s (%ds)" % (f["final_name"], f["duration"]))
    print("输出目录：" + args.output)
    return 0

if __name__ == "__main__":
    sys.exit(main())
