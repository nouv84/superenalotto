# Schermo estrazioni

Pagina personale (non ufficiale) con le ultime estrazioni di SuperEnalotto, Eurojackpot, VinciCasa, Super Win for Life, Win for Italia Team e Si Vince Tutto, pensata per un vecchio iPad mini usato come cornice.

- `index.html`: la pagina, compatibile con Safari di iOS 9. Ricarica `data.json` ogni 5 minuti.
- `data.json`: gli ultimi numeri.
- `scripts/aggiorna.py` + `.github/workflows/aggiorna.yml`: ogni sera GitHub legge i risultati e aggiorna `data.json`. Per SuperEnalotto i numeri vengono confrontati fra due fonti; se non coincidono, non vengono scritti.
