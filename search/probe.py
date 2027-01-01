"""Проба: какво връща ЕПЕП за дадени guid (истински файл или само защитен скрипт f5_cspm)."""
import re, sys, time, requests
S = requests.Session(); S.headers["User-Agent"] = "court-archive (archive of published court acts)"
out = []
for line in open(sys.argv[1], encoding="utf-8"):
    g = line.split()[0]
    try:
        r = S.get(f"https://ecase.justice.bg/act/getactpublicfile?guid={g}", timeout=120)
        c = r.content
        f5 = b"f5_cspm" in c
        rest = len(re.sub(rb"(?is)<script.*?</script>", b"", c).strip())
        out.append(f"{line.strip()}\tHTTP {r.status_code}\t{len(c)} байта\tf5={f5}\tбез скрипта={rest}\t{c[:8]!r}\t{r.headers.get('Content-Type','')}")
    except Exception as e:
        out.append(f"{line.strip()}\tгрешка {e}")
    time.sleep(3)
print("\n".join(out))
