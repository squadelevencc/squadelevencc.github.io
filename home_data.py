"""Work out everything the home page shows from data/matches.json."""
import collections
import json
import sys


def balls(o):
    return int(o) * 6 + round((o - int(o)) * 10)


def home_data(matches):
    matches = sorted(matches, key=lambda m: m["date"], reverse=True)
    season = matches[0]["date"][:4] if matches else ""
    this = [m for m in matches if m["date"].startswith(season)]

    def record(ms):
        c = collections.Counter(m["result"] for m in ms)
        decided = c["W"] + c["L"]
        return {"p": len(ms), "w": c["W"], "l": c["L"], "nr": c["NR"] + c["T"],
                "pct": round(c["W"] / decided * 100) if decided else None}

    # Player totals for the season
    P = collections.defaultdict(lambda: {"runs": 0, "bf": 0, "inn": 0, "no": 0, "wk": 0, "bb": 0, "rc": 0, "ct": 0, "m": set()})
    best_inn, best_bowl = None, None
    for m in this:
        for b in m["batting"]:
            p = P[b["name"]]; p["runs"] += b["r"]; p["bf"] += b["b"]; p["inn"] += 1; p["no"] += not b["out"]; p["m"].add(m["id"])
            if best_inn is None or (b["r"], -b["b"]) > (best_inn["r"], -best_inn["b"]):
                best_inn = {**b, "opp": m["opponent"], "date": m["date"]}
        for b in m["bowling"]:
            p = P[b["name"]]; p["wk"] += b["w"]; p["bb"] += balls(b["o"]); p["rc"] += b["r"]; p["m"].add(m["id"])
            if best_bowl is None or (b["w"], -b["r"]) > (best_bowl["w"], -best_bowl["r"]):
                best_bowl = {**b, "opp": m["opponent"], "date": m["date"]}
        for f in m["fielding"]:
            P[f["name"]]["ct"] += f["ct"] + f["st"]; P[f["name"]]["m"].add(m["id"])

    def top(key, extra):
        rows = sorted(((n, p) for n, p in P.items() if p[key] > 0), key=lambda x: -x[1][key])
        if not rows:
            return None
        n, p = rows[0]
        return {"name": n, "value": p[key], "note": extra(p)}

    sr_rows = [(n, p["runs"] / p["bf"] * 100) for n, p in P.items() if p["runs"] >= 100 and p["bf"]]
    econ_rows = [(n, p["rc"] / p["bb"] * 6, p) for n, p in P.items() if p["bb"] >= 60]
    performers = [
        {"label": "Most runs", **top("runs", lambda p: f'{p["inn"]} innings · avg {p["runs"] / max(1, p["inn"] - p["no"]):.1f}')},
        {"label": "Most wickets", **top("wk", lambda p: f'{p["bb"] // 6} overs · econ {p["rc"] / p["bb"] * 6:.2f}' if p["bb"] else "")},
        {"label": "Most catches", **top("ct", lambda p: f'{len(p["m"])} matches')},
    ]
    if best_inn:
        performers.append({"label": "Highest score", "name": best_inn["name"],
                           "value": f'{best_inn["r"]}{"" if best_inn["out"] else "*"}',
                           "note": f'off {best_inn["b"]} balls v {best_inn["opp"]}'})
    if best_bowl:
        performers.append({"label": "Best bowling", "name": best_bowl["name"],
                           "value": f'{best_bowl["w"]}/{best_bowl["r"]}', "note": f'v {best_bowl["opp"]}'})
    if econ_rows:
        n, e, p = min(econ_rows, key=lambda x: x[1])
        performers.append({"label": "Best economy", "name": n, "value": f"{e:.2f}", "note": f'{p["bb"] // 6} overs · {p["wk"]} wkts'})

    def card(m):
        top_bat = max(m["batting"], key=lambda b: (b["r"], -b["b"]), default=None)
        top_bowl = max(m["bowling"], key=lambda b: (b["w"], -b["r"]), default=None)
        return {"date": m["date"], "opponent": m["opponent"], "series": m["series"] or m["league"], "league": m["league"],
                "result": m["result"], "margin": m["margin"], "us": m["us"], "them": m["them"], "url": m["url"],
                "batted_first": m["batted_first"],
                "top_bat": top_bat and {"name": top_bat["name"], "r": top_bat["r"], "b": top_bat["b"], "out": top_bat["out"]},
                "top_bowl": top_bowl and top_bowl["w"] and {"name": top_bowl["name"], "w": top_bowl["w"], "r": top_bowl["r"]}}

    players = {n for m in matches for n in [b["name"] for b in m["batting"] + m["bowling"]] + m.get("dnb", [])}
    series_this = list(dict.fromkeys(m["series"] or m["league"] for m in sorted(this, key=lambda m: m["date"])))
    return {
        "season": season,
        "record": record(this),
        "all_time": {**record(matches), "players": len(players), "since": matches[-1]["date"][:4] if matches else ""},
        "form": [m["result"] for m in this[:10]][::-1],
        "latest": card(matches[0]) if matches else None,
        "recent": [card(m) for m in matches[1:6]],
        "performers": [p for p in performers if p.get("name")],
        "competitions": series_this,
        "leagues": sorted({m["league"] for m in matches}),
    }


if __name__ == "__main__":
    data = home_data(json.load(open(sys.argv[1])))
    print(json.dumps(data, indent=1))
