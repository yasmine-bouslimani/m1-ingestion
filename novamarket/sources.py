import csv
import json
from datetime import datetime
from pathlib import Path
import psycopg
from psycopg.rows import dict_row

def read_csv(path="donnees/produits.csv"):
    with Path(path).open(encoding="utf-8-sig", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        if not lecteur.fieldnames:
            raise ValueError("En-tête CSV absent")
        if len(lecteur.fieldnames) != len(set(lecteur.fieldnames)):
            raise ValueError("Colonnes CSV dupliquées")
        for numero, ligne in enumerate(lecteur, start=2):
            yield {"source": "csv", "origin": f"{path}:{numero}",
                   "data": ligne}

def read_sql(after=None):
    query = ("SELECT customer_id, name, updated_at "
             "FROM nova_source.clients")
    params = ()
    if after is not None:
        horodatage, identifiant = after
        date_curseur = datetime.fromisoformat(horodatage)
        if date_curseur.utcoffset() is None:
            raise ValueError("Indiquez le fuseau du curseur")
        query += " WHERE (updated_at, customer_id) > (%s, %s)"
        params = (date_curseur, identifiant)
    query += " ORDER BY updated_at, customer_id"
    with psycopg.connect(connect_timeout=5, row_factory=dict_row) as db:
        for ligne in db.execute(query, params):
            ligne["updated_at"] = ligne["updated_at"].isoformat()
            yield {"source": "sql", "origin": ligne["customer_id"],
                   "data": ligne}

if __name__ == "__main__":
    import argparse
    import os
    from novamarket.collecte_api import collect

    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=["api", "csv", "sql"])
    parser.add_argument("--after", nargs=2,
                        metavar=("HORODATAGE", "ID"))
    args = parser.parse_args()
    if args.source == "api":
        donnees = [{"source": "api", "origin": x["order_id"],
                    "data": x} for x in collect(os.environ["API_URL"])]
    elif args.source == "csv":
        donnees = list(read_csv())
    else:
        donnees = list(read_sql(args.after))
    print(json.dumps(donnees, ensure_ascii=False, indent=2))
    print(f"TOTAL {len(donnees)}")
