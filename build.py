"""Обща таблица на свалянето от legalacts: чете status.json от всяко хранилище и пише README.md."""
import datetime as dt, json, urllib.request
REPOS = ["court-archive-legalacts-rs-plovdiv", "court-archive-legalacts-os-plovdiv",
         "court-archive-legalacts-adms-plovdiv", "court-archive-legalacts-as-plovdiv"] + \
        [f"court-archive-legalacts-w{i}" for i in range(1, 16)]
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
       "## Поредност (прочети преди да пипаш опашките)", "",
       "- **Етап 1**: дела от 2020 до 2015 г. (сваля се само акт до 31.12.2020; по-новите са в ЕПЕП) — за **всички** съдилища.",
       "- **Етап 2**: дела от 2014 до 2010 г. Започва чак след етап 1. В опашката на всеки работник етап 2 е след целия му етап 1.",
       "- **Ред на съдилищата в етап 1**: първо окръжните (и СГС), после апелативните, после административните и **накрая районните**. "
       "Във всяка група — от най-големия към най-малкия (дела за 2021 г., ВСС). Таблицата е подредена точно така (`order.json`).",
       "- Всеки работник (w1–w15) има своя опашка (`plan.json`) и минава съдилищата ѝ подред. „⏳ чака“ значи, че работникът още е на по-преден съд. "
       "Районен съд не започва, докато горните в същата опашка не са готови.",
       "- Четирите пловдивски съдилища са в отделни хранилища (rs-, os-, adms-, as-plovdiv) и вървят независимо от този ред.",
       "- Не се свалят: ВКС, ВАС, военни и специализирани съдилища, наказателни дела (НОХД, ЧНД, НЧХД); АНД/ЧАНД и КАНД се свалят. При районните съдилища (от 17.12.2026) се свалят само решенията: определенията, разпорежданията и др. се отбелязват като видени, но не се свалят (plan.json \"only_decisions\"). Изключение: РС Пловдив, Варна, Бургас и София - решения и определения (plan.json \"act_kinds\").",
       "- **Докъде**: година на делото, вид (кодът в ECLI: 01 гр., 05 въззивни гр., 09 търг., 02 АНД, 06 КАНД, 07 адм.) и номер. "
       "„✅ готово“ = основното обхождане, повторната проверка и досвалянето на празните номера са минали.", "",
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
        "## Как се обновява таблицата", "",
        "- `build.py` чете `status.json` от всяко хранилище-работник и пише този README. Работникът обновява своя `status.json` при всеки запис (на ~30 мин и в края на всяко пускане).",
        "- Пуска се от `.github/workflows/status.yml`: по разписание всеки час (GitHub често пропуска разписанията) и ръчно: "
        "`gh workflow run status.yml -R advokatplovdiv/court-archive-legalacts-status` или Actions → status table → Run workflow.",
        "- Нов работник: добави го в `REPOS` в `build.py`. Нов съд: добави го в `order.json` на мястото му по реда горе.",
        "- **Най-много 18 работника на legalacts.** Лимитът на акаунта е 20 едновременни задачи; едно място постоянно е за веригата будилник/daily (court-archive-daily), едно остава свободно за таблицата, монитора и резервните разписания.",
        "- При преместване на съдилища между опашки: пипай само задачите **след** текущата (`state/legalacts.json` → `task`), иначе курсорът се размества. "
        "Пази реда: горните съдилища от етап 1 преди районните, етап 2 накрая.", "",
        "## Хранилища — последен запис", ""] + [f"- {r}: {u}" for r, u in upd.items()]
open("README.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(rows), "реда")
