import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import boto3
from botocore.config import Config


def client():
    return boto3.client(
        "s3",
        endpoint_url=os.environ["NOVA_S3_ENDPOINT"],
        region_name="us-east-1",
        aws_access_key_id=os.environ["NOVA_S3_KEY"],
        aws_secret_access_key=os.environ["NOVA_S3_SECRET"],
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=2,
            read_timeout=10,
            retries={"total_max_attempts": 2},
        ),
    )


def journal(chemin, run_id, source, status, volumes, **details):
    entree = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "source": source,
        "status": status,
        "volumes": volumes,
        **details,
    }
    with chemin.open("a", encoding="utf-8") as fichier:
        fichier.write(json.dumps(entree, ensure_ascii=False) + "\n")
    return entree


def ecrire(s3, bucket, cle, donnees, run_id):
    s3.put_object(
        Bucket=bucket,
        Key=cle,
        ContentType="application/json",
        Body=json.dumps(donnees, ensure_ascii=False).encode("utf-8"),
        Metadata={"run-id": run_id},
    )


def lire(s3, bucket, cle):
    with s3.get_object(Bucket=bucket, Key=cle)["Body"] as flux:
        return json.load(flux)


def archiver(chemin_rapport):
    chemin_rapport = Path(chemin_rapport)
    rapport = json.loads(chemin_rapport.read_text(encoding="utf-8"))
    run_id = str(UUID(rapport["run_id"]))
    prefixe = f"runs/{run_id}/"
    bucket = os.environ["NOVA_S3_BUCKET"]
    logs = chemin_rapport.with_name("execution.jsonl")
    alertes = chemin_rapport.with_name("alertes.jsonl")
    volumes = {"read": 0, "validated": 0, "rejected": 0}
    sources = {}
    for source, contenu in rapport["sources"].items():
        sources[source] = {
            cle: contenu[cle] for cle in ("volumes", "pydantic", "gx")
        }
        for cle in volumes:
            volumes[cle] += contenu["volumes"][cle]
    try:
        s3 = client()
        for source, contenu in rapport["sources"].items():
            for zone in ("raw", "validated", "rejected"):
                cle = f"{prefixe}{zone}/{source}.json"
                ecrire(s3, bucket, cle, contenu[zone], run_id)
            journal(logs, run_id, source, "archived", contenu["volumes"])
        bilan = {
            "run_id": run_id,
            "created_at": rapport["created_at"],
            "scenario": rapport["scenario"],
            "status": rapport["status"],
            "volumes": volumes,
            "sources": sources,
            "bucket": bucket,
            "prefix": prefixe,
        }
        ecrire(s3, bucket, prefixe + "summary.json", bilan, run_id)
    except Exception as erreur:
        journal(logs, run_id, "pipeline", "storage_error", volumes,
                reason=str(erreur))
        journal(alertes, run_id, "pipeline", "alert", volumes,
                reason="storage_error")
        raise
    journal(logs, run_id, "pipeline", bilan["status"], volumes)
    if bilan["status"] == "quality_failed":
        journal(alertes, run_id, "pipeline", "alert", volumes,
                reason="quality_failed")
        print(f"ALERTE qualité {run_id} → {alertes}", file=sys.stderr)
    return bilan


def main():
    parser = argparse.ArgumentParser(description="Stockage S3 NovaMarket")
    commandes = parser.add_subparsers(dest="action", required=True)
    commandes.add_parser("init")
    depot = commandes.add_parser("archive")
    depot.add_argument("rapport")
    inspection = commandes.add_parser("inspect")
    inspection.add_argument("run_id")
    lecture = commandes.add_parser("read")
    lecture.add_argument("cle")
    args = parser.parse_args()
    try:
        bucket = os.environ["NOVA_S3_BUCKET"]
        if args.action == "archive":
            resultat = archiver(args.rapport)
        else:
            s3 = client()
            if args.action == "init":
                existants = {b["Name"] for b in s3.list_buckets()["Buckets"]}
                if bucket not in existants:
                    s3.create_bucket(Bucket=bucket)
                resultat = {"bucket": bucket, "status": "ready"}
            elif args.action == "inspect":
                prefixe = f"runs/{UUID(args.run_id)}/"
                pages = s3.get_paginator("list_objects_v2").paginate(
                    Bucket=bucket, Prefix=prefixe)
                cles = [o["Key"] for page in pages
                        for o in page.get("Contents", [])]
                resultat = {"keys": cles,
                            "summary": lire(s3, bucket, prefixe + "summary.json")}
            else:
                resultat = lire(s3, bucket, args.cle)
        print(json.dumps(resultat, ensure_ascii=False, indent=2))
    except Exception as erreur:
        parser.exit(1, f"Erreur S3 : {erreur}\n")


if __name__ == "__main__":
    main()
