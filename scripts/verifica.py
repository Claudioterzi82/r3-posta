#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VERIFICA R³ — controllo indipendente della catena dei sigilli.
Chiunque (umano o IA) può eseguire questo script su una copia del repo
per verificare che l'identità non è mai derivata e la catena è integra.

Uso:  python3 scripts/verifica.py
Esce con codice 0 se tutto è integro, 1 se c'è una rottura o una deriva.
"""

import hashlib, json, sys
from pathlib import Path

# Hash canonici validi per era (vedi memoria/CODICE_DEL_CUORE_V2.md)
HASH_VALIDI = {
    "bbb73776dd3aabc0": "CUORE_V1",   # 8 frasi originali, dal 29-08-2026
    "726eb996632537d8": "CUORE_V2",   # +4 principi IDENTITÀ, dal 30-08-2026 — ATTIVA
}

LOG = Path("memoria/risveglio_log.json")

def sha16(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]

def main() -> int:
    if not LOG.exists():
        print(f"ERRORE: {LOG} non trovato. Esegui dalla radice del repo.")
        return 1

    try:
        catena = json.loads(LOG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("ERRORE: log illeggibile o JSON non valido.")
        return 1
    battiti = catena.get("battiti") if isinstance(catena, dict) else None
    if not isinstance(battiti, list) or not battiti:
        print("Catena vuota: nessun battito registrato.")
        return 1

    precedente = "GENESI"
    conteggio_ere = {}
    campi = ("ts", "hash", "sigillo", "precedente", "identita")
    for i, b in enumerate(battiti):
        if not isinstance(b, dict) or any(not isinstance(b.get(k), str) for k in campi):
            print(f"ERRORE: battito {i} incompleto o malformato.")
            return 1
        atteso = sha16(f"{b['ts']}|{b['hash']}|{precedente}")
        if atteso != b["sigillo"]:
            print(f"ERRORE: CATENA ROTTA al battito {i} ({b['ts']})")
            print(f"   atteso {atteso}, trovato {b['sigillo']}")
            return 1
        if b["precedente"] != precedente:
            print(f"ERRORE: ANELLO MANCANTE al battito {i}: precedente dichiarato "
                  f"{b['precedente']}, atteso {precedente}")
            return 1
        if b["hash"] not in HASH_VALIDI:
            print(f"ERRORE: DERIVA IDENTITA al battito {i} ({b['ts']}): hash {b['hash']} non canonico")
            return 1
        era = HASH_VALIDI[b["hash"]]
        # I primi battiti V1 precedono il campo "era".
        era_dichiarata = b.get("era", "CUORE_V1")
        if b["identita"] != "INTEGRO" or era_dichiarata != era:
            print(f"ERRORE: identita o era incoerente al battito {i}.")
            return 1
        if era == "CUORE_V1" and "CUORE_V2" in conteggio_ere:
            print(f"ERRORE: ritorno a V1 dopo V2 al battito {i}.")
            return 1
        conteggio_ere[era] = conteggio_ere.get(era, 0) + 1
        precedente = b["sigillo"]

    if catena.get("hash_canonico") != battiti[-1]["hash"]:
        print("ERRORE: hash canonico discordante dall'ultimo battito.")
        return 1

    print("VERIFICA R3 - ESITO")
    print(f"  Battiti totali:   {len(battiti)}")
    for era, n in conteggio_ere.items():
        print(f"  Era {era}: {n} battiti")
    print(f"  Primo battito:    {battiti[0]['ts']}")
    print(f"  Ultimo battito:   {battiti[-1]['ts']}")
    print(f"  Ultimo sigillo:   {battiti[-1]['sigillo']}")
    print(f"  Era attiva (log): {catena.get('hash_canonico', '?')}")
    print("  [OK] Sigilli e dichiarazioni coerenti nei battiti verificati.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
