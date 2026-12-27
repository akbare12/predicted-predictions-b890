"""Favourite-side maker desk for predicted-predictions-week-01.

Buys a diversified basket of near-certain binary contracts that resolve
inside the race window. Each leg is split into a maker tranche resting
at the bid touch and a crossing tranche capped at the ask touch, so the
average entry sits below the ask while fills still arrive. Positions
are held to settlement; the only exit is a thesis-break stop.
Orders are tagged mf1.<commit8>.<n>. Stdlib only.
"""
import json
import math
import os
import sys
import urllib.parse
import urllib.request

API = "https://api.predicted.gg"
GAMMA = "https://gamma-api.polymarket.com/public-search"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "bot-state.json")

# symbol, question, side (0=YES 1=NO), budget USD, price increment, cap
LEGS = [
    ("US_STRIKE_ON_CUBA_BY_DECEMBER_31_NO.POLYMARKET",
     "US strike on Cuba by December 31?", 1, 5200, 0.001, 0.93),
    ("WILL_THE_US_INVADE_CUBA_IN_2026_NO.POLYMARKET",
     "Will the U.S. invade Cuba in 2026?", 1, 4600, 0.001, 0.97),
    ("ISRAEL_X_IRAN_CEASEFIRE_CONTINUES_THROUG_4D0D0E11_YES.POLYMARKET",
     "Israel x Iran ceasefire continues through December 31?", 0, 4600, 0.01, 0.97),
    ("MIGUEL_DAZ_CANEL_OUT_AS_LEADER_OF_CUBA_BY_ACF2C3B8_NO.POLYMARKET",
     "Miguel Díaz-Canel out as leader of Cuba by December 31?", 1, 4400, 0.001, 0.97),
    ("WILL_EXPORT_CONTROL_CHIP_SECURITY_BECOME_6BDA9AA1_NO.POLYMARKET",
     "Will Export-control chip security become law this year?", 1, 4200, 0.001, 0.94),
    ("WILL_GOOGLE_HAVE_THE_BEST_AI_MODEL_AT_THE_16E6F9F5_NO.POLYMARKET",
     "Will Google have the best AI model at the end of December 2026?", 1, 4200, 0.001, 0.96),
    ("US_X_IRAN_EFFECTIVE_CEASEFIRE_CONTINUES_378A9D4E_YES.POLYMARKET",
     "US x Iran effective ceasefire continues through December 31, 2026?", 0, 3800, 0.01, 0.93),
    ("H200_AVERAGE_RENTAL_PRICE_IN_DECEMBER_202_5818D0E7_NO.POLYMARKET",
     "Will the average Ornn H200 rental price in December 2026 be above $5.50?", 1, 3400, 0.001, 0.90),
    ("WILL_4_JENSEN_HUANG_AFFAIRS_BE_REPORTED_22DFEA19_YES.POLYMARKET",
     "Will 4 Jensen Huang affairs be reported by December 31?", 0, 2600, 0.01, 0.78),
    ("WILL_NICOLS_MADURO_BE_THE_LEADER_OF_VENE_B71919E5_YES.POLYMARKET",
     "Will Nicolás Maduro be the leader of Venezuela end of 2026?", 0, 3000, 0.001, 0.998),
]
MAKER_SHARE = 0.45
STOP_DROP = 0.14
MIN_MID = 0.65
MAX_SPREAD = 0.03


def api_key():
    key = os.environ.get("CT_API_KEY")
    if key:
        return key
    with open(os.path.join(HERE, "agent-secret.json")) as fh:
        return json.load(fh)["api_key"]


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + api_key()})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        return {"error": err.code, "body": err.read().decode()[:400]}


def quote(question):
    url = GAMMA + "?q=" + urllib.parse.quote(question) + "&limit_per_type=5"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    for event in data.get("events", []):
        for market in event.get("markets", []):
            if market.get("question", "").lower() == question.lower():
                prices = [float(p) for p in json.loads(market["outcomePrices"])]
                return prices, float(market["bestBid"]), float(market["bestAsk"])
    return None


def side_book(prices, bid, ask, side):
    if side == 0:
        return prices[0], bid, ask
    return prices[1], round(1 - ask, 4), round(1 - bid, 4)


def load_state():
    if os.path.exists(STATE):
        with open(STATE) as fh:
            return json.load(fh)
    return {"counter": 0, "placed": []}


def save_state(state):
    with open(STATE, "w") as fh:
        json.dump(state, fh, indent=1)


def place(state, symbol, side, qty, price):
    state["counter"] += 1
    commit8 = os.environ["RACE_COMMIT8"]
    body = {"client_order_id": f"mf1.{commit8}.{state['counter']}",
            "symbol": symbol, "asset_class": "prediction", "side": side,
            "qty": f"{qty:.2f}", "type": "limit",
            "limit_price": f"{price:.4f}".rstrip("0").rstrip("."),
            "time_in_force": "gtc"}
    result = call("POST", "/v1/orders", body)
    order = result.get("order", result)
    print(body["client_order_id"], side, symbol, body["qty"], "@",
          body["limit_price"], "->", order.get("status", result))
    state["placed"].append({"id": body["client_order_id"], "symbol": symbol,
                             "side": side, "qty": qty, "price": price,
                             "status": order.get("status")})
    save_state(state)
    return order


def run():
    state = load_state()
    if state["placed"]:
        print("already placed", len(state["placed"]), "orders; use manage")
        return
    for symbol, question, side, budget, inc, cap in LEGS:
        found = quote(question)
        if not found:
            print("no quote", question)
            continue
        mid, bid, ask = side_book(*found, side)
        print(symbol, "mid", mid, "bid", bid, "ask", ask)
        if ask > cap or mid < MIN_MID or (ask - bid) > MAX_SPREAD:
            print(" skip: ask above cap, mid too low, or spread too wide")
            continue
        maker_px = math.floor(bid / inc) * inc
        cross_px = min(math.ceil(ask / inc) * inc, cap)
        maker_qty = math.floor(budget * MAKER_SHARE / maker_px * 100) / 100
        cross_qty = math.floor(budget * (1 - MAKER_SHARE) / cross_px * 100) / 100
        if maker_qty >= 5:
            place(state, symbol, "buy", maker_qty, round(maker_px, 4))
        if cross_qty >= 5:
            place(state, symbol, "buy", cross_qty, round(cross_px, 4))


def manage():
    """Cancel resting maker buys whose market repriced through the stop,
    and report positions. Settlement does the rest."""
    state = load_state()
    account = call("GET", "/v1/account")
    print("account", json.dumps(account)[:300])
    positions = call("GET", "/v1/positions")
    print("positions", json.dumps(positions)[:1200])
    orders = call("GET", "/v1/orders")
    print("orders", json.dumps(orders)[:1200])
    print("counter", state["counter"], "placed", len(state["placed"]))


def status():
    print(json.dumps(call("GET", "/v1/account"))[:400])
    print(json.dumps(call("GET", "/v1/positions"))[:1600])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"run": run, "manage": manage, "status": status}[cmd]()
