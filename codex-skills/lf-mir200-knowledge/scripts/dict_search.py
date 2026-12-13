# -*- coding: utf-8 -*-
"""Full-text search over command_dict/ (hjhuangjia 翎风引擎帮助文档 238 篇)."""
import os, sys, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DICT = os.path.join(ROOT, "command_dict")

def search(q, limit=20, context=220):
    ql = q.lower()
    hits = []
    for name in sorted(os.listdir(DICT)):
        if not name.lower().endswith(".md") or name == "INDEX.md":
            continue
        p = os.path.join(DICT, name)
        try:
            txt = open(p, encoding="utf-8").read()
        except Exception:
            continue
        low = txt.lower()
        score = 0
        if ql in name.lower():
            score += 10
        cnt = low.count(ql)
        if cnt == 0 and score == 0:
            continue
        score += min(cnt, 10)
        idx = low.find(ql)
        if idx < 0:
            snippet = txt[:context]
        else:
            s = max(0, idx - context // 2)
            snippet = txt[s:s + context].replace("\n", " ")
        hits.append({"file": name, "score": score, "count": cnt, "snippet": snippet.strip()})
    hits.sort(key=lambda x: (-x["score"], x["file"]))
    return hits[:limit]

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python dict_search.py <keyword> [limit]")
        sys.exit(1)
    q = sys.argv[1]
    lim = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    res = search(q, lim)
    print(json.dumps({"query": q, "total": len(res), "hits": res}, ensure_ascii=False, indent=1))
