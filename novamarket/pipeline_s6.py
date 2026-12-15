import argparse
from collections import Counter
import json
import logging
import os
from uuid import uuid4
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
from novamarket.collecte_api import collect
from novamarket.contrats import FIELDS, TABLES, InvalidRecord, normalize
from novamarket.relais import relay
from novamarket.sources import read_csv, read_sql

def insert(db, scope, run_id, record, values):
    fields = (*FIELDS[record["source"]], "scope", "run_id", "source", "origin")
    query = sql.SQL("INSERT INTO nova_ingestion.{} ({}) VALUES ({}) ON CONFLICT DO NOTHING").format(
        sql.Identifier(TABLES[record["source"]]),
        sql.SQL(", ").join(map(sql.Identifier, fields)),
        sql.SQL(", ").join(sql.Placeholder() for _ in fields),
    )
    params = (*values.values(), scope, run_id, record["source"], record["origin"])
    return db.execute(query, params).rowcount == 1

def persist(scope, run_id, accepted, rejected, report):
    with psycopg.connect(connect_timeout=5) as db:
        db.execute("INSERT INTO nova_ingestion.runs (run_id, scope, summary) VALUES (%s, %s, '{}'::jsonb)",
                   (run_id, scope))
        for record, values in accepted:
            outcome = "accepted" if insert(db, scope, run_id, record, values) else "duplicates"
            report[record["source"]][outcome] += 1
        for record, reason in rejected:
            id_field = FIELDS[record["source"]][0]
            record_id = record["data"].get(id_field) if isinstance(record["data"], dict) else None
            if not isinstance(record_id, str) or "\0" in record_id:
                record_id = None
            db.execute(
                "INSERT INTO nova_ingestion.rejets (run_id, source, origin, record_id, reason, payload) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (run_id, record["source"], record["origin"], record_id, reason, json.dumps(record["data"])),
            )
        db.execute("UPDATE nova_ingestion.runs SET summary=%s WHERE run_id=%s", (Jsonb(report), run_id))

def run(scope, scenario, path, after):
    run_id = str(uuid4())
    orders = [{"source": "api", "origin": f"/orders#{i}", "data": data}
              for i, data in enumerate(collect(os.environ["API_URL"], scenario), 1)]
    records = [*orders, *read_csv(path), *read_sql(after)]
    report = {name: dict.fromkeys(("read", "accepted", "rejected", "duplicates"), 0)
              for name in FIELDS}
    for counters in report.values():
        counters["reasons"] = Counter()
        counters["extra_fields"] = Counter()
    seen = set()
    commands = []
    accepted = []
    rejected = []
    for record in records:
        counters = report[record["source"]]
        counters["read"] += 1
        try:
            values, extras = normalize(record)
        except InvalidRecord as error:
            reason = str(error)
            counters["rejected"] += 1
            counters["reasons"][reason] += 1
            rejected.append((record, reason))
            continue
        counters["extra_fields"].update(extras)
        key = (record["source"], values[FIELDS[record["source"]][0]])
        if key in seen:
            counters["duplicates"] += 1
            continue
        seen.add(key)
        if record["source"] == "api":
            commands.append((record["origin"], values))
        else:
            accepted.append((record, values))
    accepted.extend(relay(commands, run_id))
    persist(scope, run_id, accepted, rejected, report)
    return {"scope": scope, "run_id": run_id, "sources": report}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scope", required=True, help="Identifiant stable de l'équipe ou du jeu d'essai")
    parser.add_argument("--scenario", default="normal")
    parser.add_argument("--csv", default="donnees/produits.csv")
    parser.add_argument("--after", nargs=2, metavar=("HORODATAGE", "ID"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        if not args.scope.strip():
            raise ValueError("Portée vide")
        print(json.dumps(run(args.scope, args.scenario, args.csv, args.after), ensure_ascii=False))
    except Exception:
        logging.exception("Ingestion interrompue, aucun bilan validé pour cette exécution")
        raise SystemExit(1)
