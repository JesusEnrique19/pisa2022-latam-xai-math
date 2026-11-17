"""Verify every reference DOI against the Crossref API and write a formatted APA-like list."""
import html, json, time, urllib.parse, urllib.request
from pathlib import Path

DOIS = {
 "oecd2023vol1": "10.1787/53f23881-en",
 "oecd2024tech": "10.1787/01820d6d-en",
 "oecd2024vol5": "10.1787/c2e44201-en",
 "lundberg2020": "10.1038/s42256-019-0138-9",
 "chen2016": "10.1145/2939672.2939785",
 "akiba2019": "10.1145/3292500.3330701",
 "rubin1987": "10.1002/9780470316696",
 "collins2024": "10.1136/bmj-2023-078378",
 "rutkowski2010": "10.3102/0013189X10363170",
 "bandura1977": "10.1037/0033-295X.84.2.191",
 "ashcraft2002": "10.1111/1467-8721.00196",
 "sirin2005": "10.3102/00346543075003417",
 "perry2010": "10.1177/016146811011200401",
 "delprato2026": "10.1016/j.engappai.2026.115154",
 "liu2026": "10.1186/s40536-026-00320-y",
 "frontiers2026lac": "10.3389/feduc.2026.1810210",
 "frontiers2026ea": "10.3389/fpsyg.2026.1840049",
 "breiman2001": "10.1023/A:1010933404324",
 "yarkoni2017": "10.1177/1745691617693393",
 "gunnarsson2006": "10.1093/wber/lhj003",
 "caro2016": "10.1016/j.stueduc.2016.03.005",
 "delprato2026covid": "10.1016/j.ijedudev.2025.103483",
 "delprato2025resil": "10.2139/ssrn.5528993",
 "zhu2025": "10.1016/j.ijer.2025.102537",
 "huang2024": "10.3390/jintelligence12100093",
 "lee2018": "10.1016/j.lindif.2018.05.009",
 "murillo2023": "10.15366/reice2023.21.1.005",
 "barroso2021": "10.1037/bul0000307",
}
UA = {"User-Agent": "pisa-latam-refcheck/1.0 (research script)"}
out, rows = [], []
for key, doi in DOIS.items():
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    try:
        m = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))["message"]
        auth = m.get("author", [])
        names = ", ".join(f"{a.get('family','')}, {a.get('given','')[:1]}." for a in auth[:6]) or (m.get("publisher") or "")
        if len(auth) > 6: names += " et al."
        year = (m.get("issued", {}).get("date-parts") or [[None]])[0][0]
        title = html.unescape((m.get("title") or [""])[0]).rstrip(".")
        sub = (m.get("subtitle") or [""])[0]
        if sub and sub.lower() not in title.lower(): title += ": " + html.unescape(sub).rstrip(".")
        if not auth and "OECD" in (m.get("publisher") or "") + doi: names = "OECD"
        if doi.startswith("10.1787"): names = "OECD"
        cont = html.unescape((m.get("container-title") or [""])[0])
        if doi.startswith("10.1787"): cont = "OECD Publishing"
        vol, iss, pg = m.get("volume", ""), m.get("issue", ""), m.get("page", m.get("article-number", ""))
        ref = f"{names} ({year}). {title}. {cont}" + (f", {vol}" if vol else "") + (f"({iss})" if iss else "") + (f", {pg}" if pg else "") + f". https://doi.org/{doi}"
        rows.append({"key": key, "doi": doi, "status": "OK", "year": year, "title": title, "container": cont})
        out.append(ref)
        print("OK  ", key, "|", year, "|", title[:90], "|", cont[:50])
    except Exception as e:
        rows.append({"key": key, "doi": doi, "status": f"FAIL {e}"})
        print("FAIL", key, doi, e)
    time.sleep(1.5)
Path("../manuscript/references_verified.txt").write_text("\n".join(sorted(out)), encoding="utf8")
json.dump(rows, open("../manuscript/references_check.json", "w"), indent=1)
# References without a DOI (conference proceedings): checked manually against the proceedings pages
MANUAL = [
 "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems, 30, 3146-3154.",
 "Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems, 30, 4765-4774.",
]
Path("../manuscript/references_verified.txt").write_text("\n".join(sorted(out + MANUAL)), encoding="utf8")
print(len(out), "verified via Crossref +", len(MANUAL), "manual")
