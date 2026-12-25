#!/usr/bin/env python3
"""Quick intraday VWAP + EMA(9)/EMA(20) indicator check on 5m bars."""

import json
import sys
import urllib.parse
import urllib.request


def ema(vals, n):
    k = 2.0 / (n + 1)
    out = []
    prev = None
    for v in vals:
        prev = v if prev is None else v * k + prev * (1.0 - k)
        out.append(prev)
    return out


def check_symbol(sym: str) -> dict:
    sym = sym.upper().strip()
    qs = urllib.parse.urlencode({"range": "1d", "interval": "5m", "includePrePost": "false"})
    url = f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?{qs}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    payload = json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
    res = payload["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    bars = []
    for i in range(len(res.get("timestamp") or [])):
        o, h, l, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]
        if None not in (o, h, l, c):
            bars.append((h, l, c, v or 1))
    if not bars:
        return {"symbol": sym, "error": "no bars"}
    closes = [b[2] for b in bars]
    e9 = ema(closes, 9)[-1]
    e20 = ema(closes, 20)[-1]
    cum_pv, cum_v = 0.0, 0.0
    for h, l, c, v in bars:
        tp = (h + l + c) / 3.0
        cum_pv += tp * v
        cum_v += v
    vwap = cum_pv / cum_v
    last = closes[-1]
    above_vwap = last >= vwap
    e9_gt_e20 = e9 >= e20
    if above_vwap and e9_gt_e20:
        status = "BULLISH"
    elif above_vwap:
        status = "COOLING"
    else:
        status = "PULLBACK"
    return {
        "symbol": sym,
        "last": round(last, 4),
        "vwap": round(vwap, 4),
        "ema9": round(e9, 4),
        "ema20": round(e20, 4),
        "above_vwap": above_vwap,
        "ema9_gt_ema20": e9_gt_e20,
        "status": status,
    }


if __name__ == "__main__":
    syms = sys.argv[1:] or ["MU"]
    for s in syms:
        r = check_symbol(s)
        print(
            f"{r['symbol']}: {r.get('status')} | last=${r.get('last')} | VWAP=${r.get('vwap')} | "
            f"EMA9=${r.get('ema9')} | EMA20=${r.get('ema20')}"
        )
