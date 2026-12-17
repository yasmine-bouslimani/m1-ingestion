import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from pydantic import ValidationError

from novamarket.collecte_api import collect
from novamarket.sources import read_csv, read_sql
from novamarket.qualite.lot import controles
from novamarket.qualite.modeles import MODELES


def analyser_source(source, lignes):
    modele, champ_id = MODELES[source]
    brutes, candidates, rejetees = [], [], []
    for ligne in lignes:
        brute = {"origin": ligne["origin"], "data": ligne["data"]}
        brutes.append(brute)
        data = brute["data"]
        # Seul le CSV autorise la conversion explicite du prix.
        if source == "csv" and isinstance(data.get("price_cents"), str):
            try:
                data = {**data, "price_cents": int(data["price_cents"])}
            except ValueError:
                pass
        try:
            objet = modele.model_validate_json(json.dumps(data))
            valeurs = objet.model_dump(mode="json")
        except ValidationError as erreur:
            motifs = [
                {"field": ".".join(map(str, e["loc"])),
                 "code": e["type"], "message": e["msg"]}
                for e in erreur.errors()
            ]
            rejetees.append({**brute, "stage": "pydantic", "reasons": motifs})
            continue
        candidates.append({"origin": brute["origin"], "data": valeurs,
                           "extra_fields": sorted(set(data) - set(valeurs))})

    bilan_gx = controles(source, champ_id, candidates)
    valides = []
    vus = set()
    originales = {ligne["origin"]: ligne for ligne in brutes}
    for ligne in candidates:
        identifiant = ligne["data"][champ_id]
        if identifiant in vus:
            rejetees.append({**originales[ligne["origin"]],
                "stage": "gx", "reasons": [{
                    "field": champ_id, "code": "duplicate_id",
                    "message": f"{identifiant} déjà rencontré"}]})
            continue
        valides.append(ligne)
        vus.add(identifiant)
    return {
        "volumes": {"read": len(brutes), "validated": len(valides),
                    "rejected": len(rejetees)},
        "pydantic": {"passed": len(candidates),
                     "failed": len(brutes) - len(candidates)},
        "gx": bilan_gx,
        "raw": brutes, "validated": valides, "rejected": rejetees,
    }


def produire_rapport(scenario):
    produits = ("donnees/produits_anomalies.csv" if scenario == "drift"
                else "donnees/produits.csv")
    commandes = [{"source": "api", "origin": f"/orders#{n}",
                  "data": element}
                 for n, element in enumerate(
                     collect(os.environ["API_URL"], scenario=scenario), 1)]
    donnees = {"api": commandes,
               "csv": list(read_csv(produits)),
               "sql": list(read_sql())}
    sources = {nom: analyser_source(nom, lignes)
               for nom, lignes in donnees.items()}
    anomalie = any(
        bilan["volumes"]["rejected"] or
        any(not r["success"] for r in bilan["gx"])
        for bilan in sources.values()
    )
    execution = str(uuid4())
    rapport = {"run_id": execution,
               "created_at": datetime.now(timezone.utc).isoformat(),
               "scenario": scenario,
               "status": "quality_failed" if anomalie else "ok",
               "sources": sources}
    dossier = Path(".runtime/s78/runs") / execution
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / "qualite.json"
    chemin.write_text(json.dumps(rapport, indent=2, ensure_ascii=False)
                       + "\n", encoding="utf-8")
    return chemin


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--scenario", choices=["normal", "drift", "vide"],
                     default="normal")
    args = cli.parse_args()
    print(produire_rapport(args.scenario))
