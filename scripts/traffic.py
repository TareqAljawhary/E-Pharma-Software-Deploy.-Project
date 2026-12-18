"""Generate traffic for the E-Pharma API, so metrics, logs and alerts show up in Grafana.

Run it while `docker compose up` is running (only needs Python, no extra packages):
    python scripts/traffic.py                 # about 1 minute of mixed traffic
    python scripts/traffic.py --rounds 100    # longer
    python scripts/traffic.py --errors-only   # only failing requests (to fire the error-rate alert)

Each round does normal requests (browse medicines, log in, place an order) and a few that
fail on purpose: a wrong password (401), a missing page (404), an invalid order (422),
a deliberately slow request (/demo/slow) and a server error (/demo/error, 500).
"""
import argparse
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request

CUSTOMER = ("customer@epharma.test", "Customer12345")  # demo account made by seed.py


def call(base, method, path, body=None, form=None, token=None):
    """Send one request and return (status, parsed JSON or None)."""
    headers = {}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw[:1] in (b"{", b"[") else None
    except urllib.error.HTTPError as e:
        return e.code, None
    except urllib.error.URLError as e:
        print(f"  cannot reach {base}{path}: {e.reason}. Is `docker compose up` running?")
        return 0, None


def log(status, method, path):
    mark = "ok " if 200 <= status < 400 else "ERR"
    print(f"  {mark} {status} {method} {path}")


def round_normal(base, token, products):
    for path in ("/products", "/categories", "/pharmacies", "/delivery/fee", "/health"):
        s, _ = call(base, "GET", path)
        log(s, "GET", path)
    if products:
        p = random.choice(products)
        s, _ = call(base, "GET", f"/products/{p['id']}")
        log(s, "GET", f"/products/{p['id']}")
        city = random.choice(["İstanbul", "Ankara", "İzmir", "Antalya", "Van"])
        path = "/delivery/estimate?" + urllib.parse.urlencode({"city": city})
        s, _ = call(base, "GET", path)
        log(s, "GET", path)
        # place an order for a non-prescription medicine (shows up as ORDER_CREATED events)
        otc = [x for x in products if not x.get("is_controlled") and x.get("stock_quantity", 0) > 5]
        if token and otc and random.random() < 0.5:
            item = random.choice(otc)
            s, _ = call(base, "POST", "/orders/checkout-split", token=token,
                        body={"items": [{"product_id": item["id"], "quantity": 1}]})
            log(s, "POST", "/orders/checkout-split")
        if token:
            s, _ = call(base, "GET", "/orders", token=token)
            log(s, "GET", "/orders")


def round_errors(base, token, slow=True):
    s, _ = call(base, "POST", "/auth/login", form={"username": CUSTOMER[0], "password": "wrong-password"})
    log(s, "POST", "/auth/login (wrong password)")
    s, _ = call(base, "GET", "/no-such-page")
    log(s, "GET", "/no-such-page")
    s, _ = call(base, "GET", "/orders")  # no token -> 401
    log(s, "GET", "/orders (not logged in)")
    if token:
        s, _ = call(base, "POST", "/orders/checkout-split", token=token, body={"items": []})
        log(s, "POST", "/orders/checkout-split (empty cart)")
    s, _ = call(base, "GET", "/demo/error")
    log(s, "GET", "/demo/error")
    if slow:
        secs = round(random.uniform(1.0, 2.5), 1)
        s, _ = call(base, "GET", f"/demo/slow?seconds={secs}")
        log(s, "GET", f"/demo/slow?seconds={secs}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="http://localhost:8000", help="API address")
    ap.add_argument("--rounds", type=int, default=20)
    ap.add_argument("--pause", type=float, default=1.0, help="seconds between rounds")
    ap.add_argument("--errors-only", action="store_true")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    status, _ = call(base, "GET", "/health")
    if status != 200:
        raise SystemExit(f"The API at {base} is not healthy (status {status}).")
    _, login = call(base, "POST", "/auth/login", form={"username": CUSTOMER[0], "password": CUSTOMER[1]})
    token = (login or {}).get("access_token")
    _, products = call(base, "GET", "/products")
    products = products or []
    print(f"API is up, {len(products)} products, customer login {'ok' if token else 'FAILED'}.")

    for i in range(1, args.rounds + 1):
        print(f"Round {i}/{args.rounds}")
        if args.errors_only:
            round_errors(base, token, slow=False)
        else:
            round_normal(base, token, products)
            if i % 3 == 0:  # about one round in three also has errors and a slow request
                round_errors(base, token)
        time.sleep(args.pause)
    print("Done. Open Grafana at http://localhost:3000 to see the results.")


if __name__ == "__main__":
    main()
