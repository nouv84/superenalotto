"""Aggiorna data.json con le ultime estrazioni di SuperEnalotto ed Eurojackpot.

Fonte principale: le locandine di stampe.alecama.link (numeri, concorso e jackpot).
Per SuperEnalotto i numeri vengono confrontati anche con superenalotto.com:
se le due fonti non coincidono, l'estrazione non viene scritta.
"""
import json, re, sys, urllib.request, datetime, os

UA = {"User-Agent": "Mozilla/5.0 (schermo-estrazioni; aggiornamento serale)", "Accept-Language": "it-IT,it;q=0.9"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data.json")
KEEP = 3


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def locandina(html):
    """Estrae concorso, data, numeri e jackpot dalla prima locandina della pagina."""
    i = html.find('class="locandina"')
    if i < 0:
        raise ValueError("locandina non trovata")
    s = html[i:]
    m = re.search(r"Concorso n°\s*<strong>([\d/]+)</strong>\s*del\s*<strong>(\d{2})/(\d{2})/(\d{4})</strong>", s)
    if not m:
        raise ValueError("concorso non trovato")
    conc = m.group(1).split("/")[0]
    data = f"{m.group(4)}-{m.group(3)}-{m.group(2)}"
    box = s[: s.find('class="box-jackpot"')]
    main = [int(x) for x in re.findall(r'<div class="pallina">\s*(\d+)\s*</div>', box)]
    jack = ""
    jm = re.search(r'class="box-jackpot".*?<h3>(.*?)</h3>', s, re.S)
    if jm:
        v = clean(jm.group(1)).replace("€", "").strip()
        v = re.sub(r",00$", "", v)
        if re.fullmatch(r"[\d.]+(,\d+)?", v):
            jack = v + " €"
    return conc, data, main, box, jack


def superenalotto():
    html = get("https://stampe.alecama.link/data/superenalotto.php")
    conc, data, n, box, jack = locandina(html)
    j = re.search(r'class="pallina jolly">\s*(\d+)', box)
    s = re.search(r'class="testo-stella">\s*(\d+)', box)
    if not (j and s):
        raise ValueError("Jolly o SuperStar non trovati")
    rec = {"n": n, "j": int(j.group(1)), "s": int(s.group(1)), "c": conc, "d": data, "k": jack, "nextD": ""}
    ok = len(n) == 6 and len(set(n)) == 6 and all(1 <= x <= 90 for x in n) \
        and 1 <= rec["j"] <= 90 and rec["j"] not in n and 1 <= rec["s"] <= 90
    if not ok:
        raise ValueError(f"numeri non validi: {rec}")
    # Seconda fonte: superenalotto.com
    other = get("https://www.superenalotto.com/risultati-estrazione")
    om = re.search(r"concorso n\.\s*(\d+)\s*</div>\s*<div class=\"boxDrawNumbers\">(.*?)</div>\s*</div>\s*<div class=\"boxDrawFooter\"", other, re.S)
    if not om:
        raise ValueError("seconda fonte: blocco non trovato")
    nums = [int(x) for x in re.findall(r'boxDrawNumber[^"]*">\s*(\d+)', om.group(2))]
    if om.group(1) != conc or nums != n + [rec["j"], rec["s"]]:
        raise ValueError(f"le fonti non coincidono: {conc} {n} vs {om.group(1)} {nums}")
    rec["n"] = sorted(n)
    return rec


def eurojackpot():
    html = get("https://stampe.alecama.link/data/eurojackpot.php")
    conc, data, _, box, jack = locandina(html)
    main = [int(x) for x in re.findall(r'<div class="pallina">\s*(\d+)\s*</div>', box)]
    euro = [int(x) for x in re.findall(r'<div class="pallina euronumero">\s*(\d+)\s*</div>', box)]
    ok = len(main) == 5 and len(set(main)) == 5 and all(1 <= x <= 50 for x in main) \
        and len(euro) == 2 and len(set(euro)) == 2 and all(1 <= x <= 12 for x in euro)
    if not ok:
        raise ValueError(f"numeri non validi: {main} {euro}")
    return {"n": sorted(main), "e": sorted(euro), "c": conc, "d": data, "k": jack, "nextD": ""}


def merge(old, rec):
    rest = [r for r in old if not (r.get("d") == rec["d"] and str(r.get("c")) == rec["c"])]
    out = sorted([rec] + rest, key=lambda r: (r.get("d", ""), int(str(r.get("c", "0")) or 0)), reverse=True)
    return out[:KEEP]


def main():
    try:
        cur = json.load(open(DATA, encoding="utf-8"))
    except Exception:
        cur = {"se": [], "ej": []}
    new = {"se": cur.get("se", []), "ej": cur.get("ej", [])}
    stato = []
    for key, fn in (("se", superenalotto), ("ej", eurojackpot)):
        try:
            rec = fn()
            new[key] = merge(new[key], rec)
            stato.append(f"{key}: ok, concorso {rec['c']} del {rec['d']}")
        except Exception as e:
            stato.append(f"{key}: SALTATO - {e!r}"[:400])
    print("\n".join(stato))
    # stato.txt cambia solo quando cambia l'esito, quindi non crea commit inutili
    with open(os.path.join(ROOT, "stato.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(stato) + "\n")
    if new["se"] == cur.get("se") and new["ej"] == cur.get("ej"):
        print("nessuna novità")
        return
    new = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **new}
    with open(DATA, "w", encoding="utf-8") as f:
        f.write(json.dumps(new, ensure_ascii=False, separators=(",", ":")))
    print("data.json aggiornato")


if __name__ == "__main__":
    main()
