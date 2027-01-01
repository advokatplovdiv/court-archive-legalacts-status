"""Обща таблица на свалянето от legalacts: чете status.json от всяко хранилище и пише README.md."""
import datetime as dt, json, os, urllib.request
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
# ---------- разпределение (01.01.2027): свършил работник поема чакащи съдилища от най-дългата опашка ----------
MAX_ACTIVE = 18      # най-много работници едновременно (лимит 20 задачи на акаунта, вж. долу)
PER_GIVE = 2         # по колко съдилища наведнъж
MIN_LEFT = 3         # даващият трябва да има поне толкова чакащи (взимат се последните - далеч от текущия му съд)
A = json.load(open("assign.json", encoding="utf-8")) if os.path.exists("assign.json") else {"assign": []}
taken = {(x["court"], x["phase"]): x["to"] for x in A["assign"]}
by_repo = {}
for t in rows:
    by_repo.setdefault(t["repo"], []).append(t)
def waiting(r):
    return [t for t in by_repo.get(r, []) if t["state"] == "чака" and (t["court"], t["phase"]) not in taken]
def busy(r):
    if any(t["state"] in ("върви", "чака") and taken.get((t["court"], t["phase"]), r) == r for t in by_repo.get(r, [])):
        return True
    shown = {(t["court"], t["phase"]) for t in by_repo.get(r, [])}
    return any(x["to"] == r and ((x["court"], x["phase"]) not in shown or
               any(t["court"] == x["court"] and t["phase"] == x["phase"] and t["state"] != "готово" for t in by_repo.get(r, [])))
               for x in A["assign"])      # поето, но още незапочнато/недовършено
short = [r.replace("court-archive-legalacts-", "") for r in REPOS]
active = [r for r in short if r in by_repo and busy(r)]
plans = {}
def plan(r):
    if r not in plans:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/advokatplovdiv/court-archive-legalacts-{r}/main/plan.json", timeout=30) as fh:
            plans[r] = json.load(fh)
    return plans[r]
def new_in_plan(r):      # задачи, добавени в plan.json на ръка, които работникът още не е показал в status.json
    shown = {(t["court"], t["phase"]) for t in by_repo.get(r, [])}
    return any((p["court"], p.get("phase", 1)) not in shown and taken.get((p["court"], p.get("phase", 1)), r) == r for p in plan(r))
free = [r for r in short if r in by_repo and not busy(r) and not upd.get("court-archive-legalacts-" + r, "").startswith("няма")]
free = [r for r in free if not new_in_plan(r)]
active += [r for r in short if r in by_repo and r not in active and r not in free and not upd.get("court-archive-legalacts-" + r, "").startswith("няма")]
for f in free:
    if len(active) >= MAX_ACTIVE:
        break
    donors = sorted((r for r in active if r != f and len(waiting(r)) >= MIN_LEFT), key=lambda r: -len(waiting(r)))
    if not donors:
        break
    d = donors[0]
    give = waiting(d)[-PER_GIVE:]
    for t in give:
        task = next(p for p in plan(d) if p["court"] == t["court"] and p.get("phase", 1) == t["phase"])
        task = {k: v for k, v in task.items() if k != "from"}
        A["assign"].append({"to": f, "from": d, "court": t["court"], "phase": t["phase"], "label": t["label"],
                            "date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "task": task})
        taken[(t["court"], t["phase"])] = f
        print(f"разпределено: {t['label']} (етап {t['phase']}) от {d} на {f}")
    active.append(f)
json.dump(A, open("assign.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ред на собственика на съд, даден на друг, не се показва (докато собственикът сам не го махне от status.json)
rows = [t for t in rows if taken.get((t["court"], t["phase"]), t["repo"]) == t["repo"]]

ORDER = {c: i for i, c in enumerate(json.load(open("order.json")))}
rows.sort(key=lambda t: (t["phase"], ORDER.get(t["court"], 999)))
mark = {"готово": "✅ готово", "върви": "▶️ върви", "чака": "⏳ чака"}
out = ["# Сваляне от legalacts.justice.bg — обща таблица", "",
       f"Обновено: {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} (данните на всяко хранилище — от последния му запис).", "",
       f"Общо: **{sum(t['decisions'] for t in rows):,}** решения/присъди и **{sum(t['other'] for t in rows):,}** други акта.".replace(",", " "), "",
       "## Поредност (прочети преди да пипаш опашките)", "",
       "- **Етап 1**: дела от 2020 до 2015 г. (сваля се само акт до 31.12.2020; по-новите са в ЕПЕП) — за **всички** съдилища.",
       "- **Етап 2**: дела от 2014 до 2010 г. Започва чак след етап 1. В опашката на всеки работник етап 2 е след целия му етап 1.",
       "- **Етап 3** (от 01.01.2027): пловдивските съдилища (ОС, АС, АдмС, РС Пловдив) — дела от 2009 до 2000 г., в os-plovdiv. Ако две поредни години нямат нито един акт в legalacts, по-старите не се търсят (`stop_empty`).",
       "- **Автоматично разпределение** (от 01.01.2027): работник, свършил своята опашка, поема последните 2 чакащи съдилища от най-дългата опашка (ако в нея чакат поне 3). Решава `build.py` при всяко обновяване на таблицата и пише `assign.json`; работниците го четат при пускане и преди всеки нов съд. Собственикът пропуска дадения съд, поелият го добавя в края на своя `plan.json` (\"from\"). Най-много 18 работника наведнъж.",
       "- **Ред на съдилищата в етап 1**: първо окръжните (и СГС), после апелативните, после административните и **накрая районните**. "
       "Във всяка група — от най-големия към най-малкия (дела за 2021 г., ВСС). Таблицата е подредена точно така (`order.json`).",
       "- Всеки работник (w1–w15) има своя опашка (`plan.json`) и минава съдилищата ѝ подред. „⏳ чака“ значи, че работникът още е на по-преден съд. "
       "Районен съд не започва, докато горните в същата опашка не са готови.",
       "- Четирите пловдивски съдилища са в отделни хранилища (rs-, os-, adms-, as-plovdiv), всички до 2010 г. От 21.12.2026 os- и adms-plovdiv (свършили Пловдив) работят и като работници за етап 2 на други съдилища, заедно с w10–w12, w14, w15: първо апелативни и окръжни, после административни. Районните остават в w1–w9, w13.",
       "- АдмС Смолян и АдмС София-област не публикуват в legalacts (проверено 21.12 - нито един акт) и са махнати от опашките.",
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
        "## Разпределени съдилища (assign.json)", ""] + [f"- {x['date']}: {x['label']} (етап {x['phase']}) — от {x['from']} на {x['to']}" for x in A["assign"]] + ["",
        "## Хранилища — последен запис", ""] + [f"- {r}: {u}" for r, u in upd.items()]
open("README.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(rows), "реда")
