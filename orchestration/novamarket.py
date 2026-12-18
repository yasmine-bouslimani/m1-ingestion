"""Pont Airflow vers les programmes ETUDIANTS de S7 et S8."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

from novamarket.sources import read_sql
from novamarket.qualite.stockage import client

ETAPES = {
    "verifier_les_sources",
    "collecter_donnees",
    "controler_qualite",
    "auditer_integrite",
    "archiver_resultats",
    "produire_bilan",
}

scenario = os.environ.get("NOVA_S9_SCENARIO", "nominal")
run_airflow = os.environ.get("NOVA_S9_RUN", "essai-local")
tentative = int(os.environ.get("NOVA_S9_ATTEMPT", "1"))
identifiant = hashlib.sha256(run_airflow.encode()).hexdigest()[:16]
dossier = Path(".runtime/s9/runs") / identifiant
dossier.mkdir(parents=True, exist_ok=True)
etat_path = dossier / "etat.json"


def lire_etat():
    return json.loads(etat_path.read_text()) if etat_path.exists() else {}


def sauver_etat(etat):
    etat_path.write_text(json.dumps(etat, indent=2), encoding="utf-8")


def lancer(*arguments):
    """Exécuter le Python métier et conserver un diagnostic en cas d'erreur."""
    resultat = subprocess.run(
        [sys.executable, "-m", *arguments],
        capture_output=True,
        text=True,
        check=True,
    )
    if resultat.stderr:
        print(resultat.stderr, file=sys.stderr)
    return resultat.stdout.strip()


def executer(etape):
    if etape not in ETAPES:
        raise ValueError(f"Étape inconnue : {etape}")
    etat = lire_etat()
    print(
        f"STEP={etape} RUN={run_airflow} SCENARIO={scenario} ESSAI={tentative}",
        flush=True,
    )
    if etape == "verifier_les_sources":
        if scenario == "echec":
            raise RuntimeError("Incident pédagogique : source indisponible")
        url = os.environ["API_URL"].rstrip("/") + "/orders?page=1&limit=1&run=s9"
        with urlopen(url, timeout=5) as reponse:
            print("API HTTP", reponse.status)
        clients = list(read_sql())
        print("Clients SQL", len(clients))
        client().list_buckets()
        print("Stockage S3 disponible")
    elif etape == "collecter_donnees":
        if scenario == "retry" and tentative == 1:
            raise RuntimeError("Incident pédagogique : 1re tentative refusée")
        choix = "drift" if scenario == "drift" else "normal"
        sortie = lancer("novamarket.qualite.rapport", "--scenario", choix)
        rapport = Path(sortie.splitlines()[-1])
        if not rapport.is_file():
            raise FileNotFoundError(f"Rapport S7 absent : {rapport}")
        etat["rapport"] = str(rapport)
        sauver_etat(etat)
        print("Rapport qualité", rapport)
    elif etape == "controler_qualite":
        rapport = json.loads(Path(etat["rapport"]).read_text())
        bilan = {
            nom: details["volumes"]
            for nom, details in rapport["sources"].items()
        }
        etat["volumes"] = bilan
        sauver_etat(etat)
        print("Contrôles qualité", json.dumps(bilan, ensure_ascii=False))
        # Un rejet métier ne signifie pas un échec technique d'Airflow.
    elif etape == "auditer_integrite":
        rapport = json.loads(Path(etat["rapport"]).read_text())
        for nom, details in rapport["sources"].items():
            v = details["volumes"]
            print("AUDIT", nom, v, flush=True)
            if v["read"] != v["validated"] + v["rejected"]:
                raise ValueError(
                    f"Incohérence de volumes pour {nom} : "
                    f"read={v['read']} != validated={v['validated']} + rejected={v['rejected']}"
                )
        if scenario == "audit_ko":
            raise RuntimeError("Incident pédagogique : audit bloquant")
        print("Audit de cohérence terminé", flush=True)
    elif etape == "archiver_resultats":
        lancer("novamarket.qualite.stockage", "init")
        lancer("novamarket.qualite.stockage", "archive", etat["rapport"])
        rapport = json.loads(Path(etat["rapport"]).read_text())
        prefixe = "runs/" + rapport["run_id"] + "/"
        s3 = client()
        objets = s3.list_objects_v2(
            Bucket=os.environ["NOVA_S3_BUCKET"], Prefix=prefixe
        ).get("Contents", [])
        print("Objets S3 retrouvés", len(objets))
        etat["objets"] = len(objets)
        sauver_etat(etat)
        # La relance ne doit pas créer de nouvelles clés S3.
        marqueur = dossier / "incident_reprise_declenche"
        if scenario == "reprise" and not marqueur.exists():
            marqueur.write_text("1", encoding="utf-8")
            raise RuntimeError("Incident après archivage : relancer cette tâche")
    elif etape == "produire_bilan":
        print(
            json.dumps(
                {
                    "run_airflow": run_airflow,
                    "scenario": scenario,
                    "rapport": etat.get("rapport"),
                    "volumes": etat.get("volumes"),
                    "objets": etat.get("objets"),
                },
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage : python -m orchestration.novamarket ETAPE")
    executer(sys.argv[1])
