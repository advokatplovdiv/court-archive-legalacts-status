"""Проверка на всички хранилища court-archive*: записи, в които вместо акт е записана
защитна страница на сайта (f5_cspm / Request Rejected) или празен текст. Пише search/scan_bad.txt."""
import gzip, json, os, subprocess, shutil, sys, time, urllib.request
out = open("search/scan_bad.txt", "w", encoding="utf-8")
repos, page = [], 1
while True:
    with urllib.request.urlopen(f"https://api.github.com/users/advokatplovdiv/repos?per_page=100&page={page}") as f:
        d = json.load(f)
    if not d: break
    repos += [r["name"] for r in d if r["name"].startswith("court-archive") and r["name"] != "court-archive-legalacts-status"]
    page += 1
out.write(f"хранилища: {len(repos)}\n"); out.flush()
for name in sorted(repos):
    t0 = time.time(); tmp = f"/tmp/r_{name}"
    r = subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/advokatplovdiv/{name}", tmp])
    if r.returncode:
        out.write(f"{name}\tне се клонира\n"); out.flush(); continue
    per = {}
    for root, _, files in os.walk(os.path.join(tmp, "data")):
        for fn in files:
            if not fn.endswith(".jsonl.gz"): continue
            court = os.path.relpath(root, os.path.join(tmp, "data")).split(os.sep)[0]
            c = per.setdefault(court, [0, 0, 0])
            try:
                with gzip.open(os.path.join(root, fn), "rt", encoding="utf-8", errors="replace") as fh:
                    for l in fh:
                        c[0] += 1
                        if "f5_cspm" in l or "Request Rejected" in l or "requested URL was rejected" in l:
                            c[1] += 1
                        elif '"text": ""' in l:
                            c[2] += 1
            except Exception as e:
                out.write(f"{name}\t{fn}\tгрешка {e}\n")
    for court, (n, bad, empty) in sorted(per.items()):
        out.write(f"{name}\t{court}\tактове {n}\tзащитна страница {bad}\tпразен текст {empty}\n")
    out.write(f"{name}\t({time.time()-t0:.0f} сек)\n"); out.flush()
    shutil.rmtree(tmp, ignore_errors=True)
out.write("КРАЙ\n")
