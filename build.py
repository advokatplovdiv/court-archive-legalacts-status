"""Обща таблица на свалянето от legalacts: чете status.json от всяко хранилище и пише README.md."""
import datetime as dt, json, urllib.request
REPOS = ["court-archive-legalacts-rs-plovdiv", "court-archive-legalacts-os-plovdiv",
         "court-archive-legalacts-adms-plovdiv", "court-archive-legalacts-as-plovdiv"] + \
        [f"court-archive-legalacts-w{i}" for i in range(1, 13)]
KIND = {"os": 0, "sgs": 0, "as": 1, "adms": 2, "rs": 3}
rows, upd = [], {}
for r in REPOS:
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/advokatplovdiv/{r}/main/status.json", timeout=30) as f:
            s = json.load(f)
    except Exception as e:  # noqa
        upd[r] = f"няма данни ({e.__class__.__name__})"; continue
    upd[r] = s.get("updated", "")
    for t in s["tasks"]:
        rows.append(dict(t, repo=r.replace("court-archive-legalacts-", "")))
ORDER = {c: i for i, c in enumerate(json.load(open("order.json")))}
rows.sort(key=lambda t: (t["phase"], ORDER.get(t["court"], 999)))
mark = {"готово": "✅ готово", "върви": "▶️ върви", "чака": "⏳ чака"}
out = ["# Сваляне от legalacts.justice.bg — обща таблица", "",
       f"Обновено: {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} (данните на всяко хранилище — от последния му запис).", "",
       f"Общо: **{sum(t['decisions'] for t in rows):,}** решения/присъди и **{sum(t['other'] for t in rows):,}** други акта.".replace(",", " "), "",
       "| Етап | Съд | Години (дела) | Състояние | Докъде | Решения/присъди | Други актове | Хранилище |",
       "|---|---|---|---|---|---:|---:|---|"]
seen = set()
for t in rows:
    k = (t["court"], t["phase"])
    if k in seen: continue
    seen.add(k)
    out.append(f"| {t['phase']} | {t['label']} | {t['years']} | {mark.get(t['state'], t['state'])} | {t['at']} | "
               f"{t['decisions'] if t['state'] != 'чака' else ''} | {t['other'] if t['state'] != 'чака' else ''} | {t['repo']} |")
out += ["", "Решенията/присъдите и другите актове са общо за съда (всички свалени години).", "",
        "## Хранилища — последен запис", ""] + [f"- {r}: {u}" for r, u in upd.items()]
open("README.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(rows), "реда")
