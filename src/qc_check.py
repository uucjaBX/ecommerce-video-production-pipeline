#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""产出包质检：卖点覆盖、时长区间、命名规范、字段齐备与台账一致。"""
import argparse, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", default=os.path.join(ROOT, "output", "production_pack.json"))
    ap.add_argument("--stages", default=os.path.join(ROOT, "config", "production_stages.json"))
    ap.add_argument("--naming", default=os.path.join(ROOT, "config", "naming_rules.json"))
    args = ap.parse_args()
    if not os.path.exists(args.pack):
        print("未找到产出包，请先运行 python src/pipeline.py")
        return 1
    pack = json.load(open(args.pack, encoding="utf-8"))
    cfg = json.load(open(args.stages, encoding="utf-8"))
    naming = json.load(open(args.naming, encoding="utf-8"))
    lo, hi = cfg["target_duration_sec"]
    forbidden = naming["forbidden_chars"]

    items = []
    shots, finals, prompts, ledger = pack["shots"], pack["finals"], pack["prompts"], pack["ledger"]
    items.append(("生产阶段齐备", len(pack.get("stages", [])) == 8, "阶段=%d" % len(pack.get("stages", []))))
    bad_name = [f["final_name"] for f in finals if len(f["final_name"]) > naming["max_length"] or any(c in f["final_name"] for c in forbidden)]
    items.append(("成片命名规范", not bad_name, "异常=%s" % (bad_name or "无")))
    bad_dur = [f["final_name"] for f in finals if not (lo <= f["duration"] <= hi)]
    items.append(("成片时长区间", not bad_dur, "目标 %d-%ds｜异常=%s" % (lo, hi, bad_dur or "无")))
    bad_vo = [s["shot_id"] for s in shots if not s.get("vo", "").strip()]
    items.append(("口播内容非空", not bad_vo, "异常=%s" % (bad_vo or "无")))
    shot_ids = {s["shot_id"] for s in shots}
    prompt_ids = {p["shot_id"] for p in prompts}
    items.append(("参考图提示词覆盖", shot_ids.issubset(prompt_ids), "分镜=%d 提示词=%d" % (len(shot_ids), len(prompt_ids))))
    final_ids = {f["final_name"] for f in finals}
    ledger_ids = {l["material_id"] for l in ledger}
    items.append(("千川台账一致", final_ids == ledger_ids, "成片=%d 台账=%d" % (len(final_ids), len(ledger_ids))))
    need = {"material_id", "product", "angle", "version", "account", "plan_name", "status", "owner"}
    bad_fields = [l["material_id"] for l in ledger if not need.issubset(l.keys())]
    items.append(("台账字段完整", not bad_fields, "异常=%s" % (bad_fields or "无")))

    print("=== 带货短视频产出包质检 ===")
    fails = 0
    for name, ok, msg in items:
        if not ok: fails += 1
        print("[%s] %-18s %s" % ("PASS" if ok else "FAIL", name, msg))
    print("--- 通过 %d/%d｜结论：%s ---" % (len(items)-fails, len(items), "可进入人工复核" if fails == 0 else "需整改"))
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
