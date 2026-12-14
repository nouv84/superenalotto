"""Aggiorna data.json con le ultime estrazioni dei giochi numerici mostrati sullo schermo
(SuperEnalotto, Eurojackpot, VinciCasa, Super Win for Life, Win for Italia Team, Si Vince Tutto).

Fonte principale: le locandine di stampe.alecama.link (numeri, concorso e jackpot).
Per SuperEnalotto i numeri vengono confrontati anche con superenalotto.com:
se le due fonti non coincidono, l'estrazione non viene scritta.
"""
import json, re, sys, time, urllib.request, datetime, os

UA = {"User-Agent": "Mozilla/5.0 (schermo-estrazioni; aggiornamento serale)", "Accept-Language": "it-IT,it;q=0.9"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data.json")
KEEP = 3


def get(url, serve=None):
    """Scarica una pagina; se manca il testo atteso riprova fino a 3 volte con una pausa."""
    import time
    for tentativo in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                html = r.read().decode("utf-8", "replace")
                info = f"HTTP {r.status}, {len(html)} byte"
        except Exception as e:
            html, info = "", repr(e)
        if html and (serve is None or serve in html):
            return html
        t = re.search(r"<title>(.*?)</title>", html, re.S)
        info += ", titolo: " + clean(t.group(1))[:80] if t else ""
        time.sleep(20 * (tentativo + 1))
    raise ValueError(f"{url.rsplit('/', 1)[-1]}: risposta inattesa ({info})")


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def importo(v):
    """'€ 67.600.000,00' -> '67.600.000 €'; '€ 16.240,00 / mese' -> '16.240 € al mese'."""
    v = clean(v).replace("€", "").strip()
    m = re.fullmatch(r"([\d.]+)(?:,(\d{2}))?\s*(/\s*mese)?", v)
    if not m:
        return ""
    out = m.group(1) + ("," + m.group(2) if m.group(2) and m.group(2) != "00" else "") + " €"
    return out + (" al mese" if m.group(3) else "")


def locandina(html):
    """Estrae concorso, data, numeri e importo (jackpot o montepremi) dalla prima locandina."""
    i = html.find('class="locandina"')
    if i < 0:
        raise ValueError("locandina non trovata")
    s = html[i:]
    m = re.search(r"Concorso n°\s*<strong>([\d/]+)</strong>\s*del\s*<strong>(\d{2})/(\d{2})/(\d{4})</strong>", s)
    if not m:
        raise ValueError("concorso non trovato")
    conc = m.group(1).split("/")[0]
    data = f"{m.group(4)}-{m.group(3)}-{m.group(2)}"
    bm = re.search(r'class="box-(?:jackpot|montepremi)"', s)
    box = s[: bm.start()] if bm else s
    main = [int(x) for x in re.findall(r'<div class="pallina">\s*(\d+)\s*</div>', box)]
    jack, label = "", ""
    jm = re.search(r'class="box-(?:jackpot|montepremi)">\s*<span>(.*?)</span>\s*<h3>(.*?)</h3>', s, re.S)
    if jm:
        label, jack = clean(jm.group(1)), importo(jm.group(2))
    return conc, data, main, box, jack, label


def semplice(pagina, quanti, massimo):
    """Giochi con una sola serie di numeri: VinciCasa, Super Win for Life, Win for Italia Team, Si Vince Tutto."""
    def fn():
        conc, data, n, _, jack, label = locandina(get("https://stampe.alecama.link/data/" + pagina, 'class="locandina"'))
        if not (len(n) == quanti and len(set(n)) == quanti and all(1 <= x <= massimo for x in n)):
            raise ValueError(f"numeri non validi: {n}")
        return {"n": sorted(n), "c": conc, "d": data, "k": jack, "kl": label}
    return fn


def superenalotto():
    html = get("https://stampe.alecama.link/data/superenalotto.php", 'class="locandina"')
    conc, data, n, box, jack, _ = locandina(html)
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
    html = get("https://stampe.alecama.link/data/eurojackpot.php", 'class="locandina"')
    conc, data, _, box, jack, _ = locandina(html)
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
    giochi = (("se", superenalotto), ("ej", eurojackpot),
              ("vc", semplice("vincicasa.php", 5, 40)), ("swfl", semplice("swfl.php", 8, 90)),
              ("wit", semplice("wflitalia.php", 6, 90)), ("svt", semplice("svt.php", 6, 90)))
    new = {k: cur.get(k, []) for k, _ in giochi}
    stato = []
    for key, fn in giochi:
        time.sleep(3)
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
    if all(new[k] == cur.get(k) for k in new):
        print("nessuna novità")
        return
    new = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **new}
    with open(DATA, "w", encoding="utf-8") as f:
        f.write(json.dumps(new, ensure_ascii=False, separators=(",", ":")))
    print("data.json aggiornato")


if __name__ == "__main__":
    main()
