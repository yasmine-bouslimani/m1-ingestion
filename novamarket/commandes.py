from urllib.parse import parse_qs

SCENARIOS = {"normal", "vide", "429", "503", "lent", "permanent", "401", "drift", "boucle"}

def page(query, attempts, lock):
    params = parse_qs(query, keep_blank_values=True)
    try:
        index = int(params.get("page", ["1"])[0])
        limit = int(params.get("limit", ["2"])[0])
    except ValueError:
        return 400, {"error": "page et limit doivent être des entiers"}, {}, 0
    scenario = params.get("scenario", ["normal"])[0]
    run = params.get("run", [""])[0]
    if not (1 <= index <= 100 and 1 <= limit <= 5 and scenario in SCENARIOS and run):
        return 400, {"error": "paramètres invalides"}, {}, 0
    if scenario in {"permanent", "401"}:
        return (404 if scenario == "permanent" else 401), {"error": scenario}, {}, 0
    delay = 0
    if index == 2 and scenario in {"429", "503", "lent"}:
        key = (scenario, run)
        with lock:
            first = key not in attempts
            if first:
                attempts.add(key)
        if first and scenario == "429":
            return 429, {"error": "limite simulée"}, {"Retry-After": "1"}, 0
        if first and scenario == "503":
            return 503, {"error": "indisponibilité simulée"}, {}, 0
        if first:
            delay = 1.5
    orders = [
        {"order_id": f"ORD-{i}", "customer_id": f"CLI-{(i - 1) % 4 + 1}",
         "product_id": f"PRO-{(i - 1) % 3 + 1}", "ordered_on": f"2026-12-{i:02d}",
         "total_cents": 1000 + 100 * i, "currency": "EUR"}
        for i in range(1, 7)
    ]
    if scenario == "vide":
        orders = []
    if scenario == "drift":
        orders[0]["channel"] = "web"
        del orders[1]["customer_id"]
        orders[2]["total_cents"] = "inconnu"
        orders.append(orders[0].copy())
    start = (index - 1) * limit
    items = orders[start:start + limit]
    next_page = index + 1 if start + limit < len(orders) else None
    if scenario == "boucle":
        next_page = index
    return 200, {"items": items, "next_page": next_page}, {}, delay
