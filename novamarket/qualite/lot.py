import great_expectations as gx
import pandas as pd


def controles(source, champ_id, candidats):
    contexte = gx.get_context(mode="ephemeral")
    lot_def = (
        contexte.data_sources.add_pandas(name="novamarket")
        .add_dataframe_asset(name=source)
        .add_batch_definition_whole_dataframe(name="lot")
    )
    tableau = pd.DataFrame(
        {champ_id: [ligne["data"][champ_id] for ligne in candidats]},
        dtype="object",
    )
    lot = lot_def.get_batch(batch_parameters={"dataframe": tableau})

    regles = [
        ("lot_non_vide", gx.expectations.ExpectTableRowCountToBeBetween(min_value=1)),
        ("identifiants_uniques", gx.expectations.ExpectColumnValuesToBeUnique(column=champ_id)),
    ]

    resultats = []
    for nom, expectation in regles:
        result = lot.validate(
            expectation, result_format={"result_format": "COMPLETE"}
        )
        exemples_bruts = result.result.get("partial_unexpected_list", [])
        exemples_distincts = list(dict.fromkeys(exemples_bruts))[:5]
        resultats.append(
            {
                "name": nom,
                "success": bool(result.success),
                "observed": result.result.get("observed_value"),
                "unexpected_count": result.result.get("unexpected_count"),
                "examples": exemples_distincts,
            }
        )
    return resultats
