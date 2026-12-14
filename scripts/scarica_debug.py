# Scarica alcune pagine pubbliche dei risultati e le salva in debug/ per analizzarne la struttura.
import urllib.request, os, json
URLS = {
 "se_home": "https://www.superenalotto.it/",
 "se_risultati": "https://www.superenalotto.it/risultati",
 "ej_ultima": "https://www.eurojackpot.it/ultima-estrazione",
 "ej_archivio": "https://www.eurojackpot.it/archivio-estrazioni",
 "se_com": "https://www.superenalotto.com/risultati",
 "ej_com": "https://www.eurojackpot.com/it/risultati",
 "lottologia_se": "https://www.lottologia.com/superenalotto/",
 "lottologia_ej": "https://www.lottologia.com/eurojackpot/",
}
os.makedirs("debug", exist_ok=True)
rep = {}
for k, u in URLS.items():
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15", "Accept-Language": "it-IT,it;q=0.9"}), timeout=30)
        b = r.read()
        open(f"debug/{k}.html", "wb").write(b)
        rep[k] = {"status": r.status, "bytes": len(b), "url": r.geturl()}
    except Exception as e:
        rep[k] = {"error": repr(e)[:300]}
json.dump(rep, open("debug/report.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
