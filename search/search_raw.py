"""Търсене по ключови думи в суровите .jsonl.gz (без индекс). Всички групи трябва да се срещат в акта;
група = няколко основи, достатъчна е една. Употреба: search_raw.py <папка> <заявка.json>"""
import gzip, json, sys, time
from pathlib import Path
t0 = time.time()
root, q = Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8"))
groups = [[s.lower() for s in g] for g in q["all"]]
hits, n, seen = [], 0, set()
for f in sorted(root.rglob("*.jsonl.gz")):
    with gzip.open(f, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            n += 1
            try:
                r = json.loads(line)
            except ValueError:
                continue
            t = (r.get("text", "") + " " + r.get("motive_text", "")).lower()
            if all(any(s in t for s in g) for g in groups):
                k = r.get("guid") or r.get("ecli") or r.get("url")
                if k in seen:
                    continue
                seen.add(k)
                hits.append(f'{r.get("act_kind","")} {r.get("act_no","")}/{r.get("act_date","")}, {r.get("case_kind","")} {r.get("case_no","")}/{r.get("case_year","")} {k}')
print(f"прочетени актове: {n}, намерени: {len(hits)}, време: {time.time()-t0:.1f} сек")
print("\n".join(hits))
