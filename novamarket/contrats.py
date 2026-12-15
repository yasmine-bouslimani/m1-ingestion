from datetime import date, datetime

FIELDS = {
    "api": ("order_id", "customer_id", "product_id", "ordered_on", "total_cents", "currency"),
    "csv": ("product_id", "label", "price_cents", "currency"),
    "sql": ("customer_id", "name", "updated_at"),
}
TABLES = {"api": "commandes", "csv": "produits", "sql": "clients"}

class InvalidRecord(ValueError):
    pass

def normalize(record):
    fields = FIELDS[record["source"]]
    if not isinstance(record["data"], dict):
        raise InvalidRecord("structure_invalide")
    normalized = {}
    for field in fields:
        value = record["data"].get(field)
        if value is None or value == "":
            raise InvalidRecord(f"champ_manquant:{field}")
        try:
            if field.endswith("_cents"):
                if record["source"] == "csv":
                    value = int(value)
                if type(value) is not int or not 0 < value <= 2147483647:
                    raise ValueError
            else:
                if not isinstance(value, str) or not value.strip() or "\0" in value:
                    raise ValueError
                value = value.strip()
                if field == "currency" and value != "EUR":
                    raise ValueError
                if field == "ordered_on":
                    value = date.fromisoformat(value).isoformat()
                if field == "updated_at":
                    stamp = datetime.fromisoformat(value)
                    if stamp.utcoffset() is None:
                        raise ValueError
                    value = stamp.isoformat()
        except (ValueError, TypeError):
            raise InvalidRecord(f"valeur_invalide:{field}") from None
        normalized[field] = value
    return normalized, sorted(record["data"].keys() - set(fields))
