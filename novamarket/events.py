def validate(event):
    if not isinstance(event, dict) or event.get("type") != "order.created":
        raise ValueError("Événement order.created attendu")
    for field in ("event_id", "order_id"):
        if not isinstance(event.get(field), str) or not event[field].strip():
            raise ValueError(f"{field} doit être une chaîne non vide")
    cents = event.get("total_cents")
    if type(cents) is not int or not 0 < cents <= 2147483647:
        raise ValueError("total_cents doit être un entier positif")
    if event.get("currency") != "EUR":
        raise ValueError("Devise EUR attendue")
    return event
