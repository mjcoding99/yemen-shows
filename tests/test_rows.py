"""Checks the built add-on files: every row in the manifests has its files, and no row could land on Home by accident."""
import json, pathlib
docs = pathlib.Path(__file__).resolve().parents[1] / "docs"
for root in (docs, docs / "kids"):
    m = json.loads((root / "manifest.json").read_text("utf8"))
    for c in m["catalogs"]:
        ex = (c.get("extra") or [{}])[0]
        if ex.get("name") == "search":
            continue
        for p in [f"genre={o}" for o in ex["options"]] if ex else [None]:
            f = root / "catalog" / c["type"] / c["id"] / f"{p}.json" if p else root / "catalog" / c["type"] / f"{c['id']}.json"
            metas = json.loads(f.read_text("utf8"))["metas"]
            assert metas and all(x["id"] and x["name"] and x["poster"] and x["type"] == c["type"] for x in metas), f
            assert len({x["id"] for x in metas}) == len(metas), f
            for x in metas:
                if x["id"].startswith(("kids:", "yemen:")):
                    for v in json.loads((root / "meta/series" / f"{x['id']}.json").read_text("utf8"))["meta"]["videos"]:
                        assert (root / "stream/series" / f"{v['id']}.json").exists(), v["id"]
        if root == docs and not c["id"].startswith(("yemen-", "ask")):
            assert ex.get("isRequired"), c["id"]
print("ok rows")
