import argparse
import json
import logging
import os
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from uuid import uuid4

LOG = logging.getLogger(__name__)

def fetch(url, timeout, retries):
    for attempt in range(retries + 1):
        retry_after = 0
        try:
            with urlopen(url, timeout=timeout) as response:
                return json.load(response)
        except HTTPError as error:
            status = error.code
            retryable = status in {429, 500, 502, 503, 504}
            reason = f"HTTP {status}"
            header = error.headers.get("Retry-After", "")
            if status == 429 and header.isascii() and header.isdecimal():
                retry_after = int(header)
            error.close()
        except (TimeoutError, URLError) as error:
            retryable = isinstance(error, TimeoutError) or isinstance(error.reason, TimeoutError)
            reason = "timeout" if retryable else str(error)
        if not retryable or attempt == retries or retry_after > 5:
            raise RuntimeError(f"{reason}, tentative {attempt + 1}/{retries + 1}")
        delay = max(retry_after, 0.1 * 2 ** attempt)
        LOG.warning("%s tentative=%d nouvel essai dans %.1f s", reason, attempt + 1, delay)
        time.sleep(delay)

def collect(base_url, scenario="normal", limit=2, timeout=0.4, retries=2, max_pages=20, run=None):
    if not 0 <= retries <= 5 or timeout <= 0 or max_pages < 1:
        raise ValueError("timeout et max_pages positifs, retries compris entre 0 et 5")
    run = run or uuid4().hex
    current = 1
    visited = set()
    records = []
    while current is not None:
        if type(current) is not int or current < 1 or current in visited or len(visited) == max_pages:
            raise ValueError(f"Pagination invalide ou plafond atteint, page={current}")
        visited.add(current)
        query = urlencode({"page": current, "limit": limit, "scenario": scenario, "run": run})
        payload = fetch(f"{base_url}/orders?{query}", timeout, retries)
        if not isinstance(payload, dict) or not isinstance(payload.get("items"), list) or "next_page" not in payload:
            raise ValueError("Format de page invalide")
        LOG.info("page=%s lus=%d", current, len(payload["items"]))
        records.extend(payload["items"])
        current = payload["next_page"]
    return records

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", default="normal")
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=0.4)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--max-pages", type=int, default=20)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        print(json.dumps(collect(os.environ["API_URL"], args.scenario, args.limit,
                                 args.timeout, args.retries, args.max_pages), ensure_ascii=False))
    except (RuntimeError, ValueError) as error:
        parser.exit(1, f"Collecte interrompue : {error}\n")
