"""Work out everything the home page shows from data/matches.json."""
import collections
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone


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


MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
DATE_PATTERNS = [
    (re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b"), lambda m: date(int(m[3]), int(m[1]), int(m[2]))),
    (re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})\b", re.I),
     lambda m: date(int(m[3]), MONTHS[m[1].lower()], int(m[2]))),
    (re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+(\d{4})\b", re.I),
     lambda m: date(int(m[3]), MONTHS[m[2].lower()], int(m[1]))),
]
TIME_RX = re.compile(r"\b(\d{1,2}):(\d{2})\s*([ap]\.?m\.?)?", re.I)
VS_RX = re.compile(r"\s+(?:v|vs)\.?\s+", re.I)
GROUND_RX = re.compile(r"ground|field|park|oval|stadium|school|complex|cent(?:er|re)|venue|toca|academy|sports|arena|turf|college|university", re.I)
SERIES_RX = re.compile(r"trophy|cup|league|series|t20|t30|f40|quik|glt|division|hundred|bash|premier|championship|tournament", re.I)
DONE_RX = re.compile(r"won by|abandon|no result|\btied\b|super over|cancel|forfeit|walkover|conceded", re.I)
LABEL_RX = re.compile(r"^(?:v|vs|vs\.|venue|ground|time|date|match|league|fixture|umpires?|scorer)\s*:?$", re.I)


def _date(text):
    for rx, make in DATE_PATTERNS:
        m = rx.search(text)
        if m:
            try:
                return make(m)
            except ValueError:
                pass
    return None


def upcoming_fixtures(items, team_re, today=None):
    """Every upcoming Squad Eleven fixture, earliest first, from the blocks the update button collected."""
    today = today or (datetime.now(timezone.utc) - timedelta(hours=5)).date()  # Michigan time
    found = []
    for it in items or []:
        text, lines = it.get("text", ""), [l for l in it.get("lines", []) if l.strip()]
        if DONE_RX.search(text):
            continue
        d = _date(text)
        if not d or d < today:
            continue
        t = TIME_RX.search(text)
        time_txt = ""
        if t:
            ampm = (t[3] or "").replace(".", "").upper()
            time_txt = f"{int(t[1])}:{t[2]}" + (f" {ampm}" if ampm else "")
        # opponent: a "A v B" line, or the team name next to ours
        opponent = ""
        for l in lines:
            if VS_RX.search(l) and team_re.search(l):
                sides = [x.strip() for x in VS_RX.split(l, maxsplit=1)]
                opponent = next((x for x in sides if not team_re.search(x)), "")
                break
        if not opponent:
            idx = next((i for i, l in enumerate(lines) if team_re.search(l)), None)
            def ok(l):
                return (l and not team_re.search(l) and not LABEL_RX.match(l) and not _date(l) and not TIME_RX.fullmatch(l.strip())
                        and not re.fullmatch(r"[\d\s:/.,-]+", l) and not GROUND_RX.search(l) and not SERIES_RX.search(l) and len(l) <= 60)
            if idx is not None:
                for j in (idx + 1, idx + 2, idx - 1, idx - 2):
                    if 0 <= j < len(lines) and ok(lines[j]):
                        opponent = lines[j]
                        break
        opponent = re.sub(r"^(?:v|vs)\.?\s+", "", opponent, flags=re.I).strip(" -|·")
        if not opponent:
            continue
        ground = next((l.split("@", 1)[1].strip() for l in lines if "@" in l and not team_re.search(l)), "") or \
            next((re.sub(r"^(?:venue|ground)\s*:?\s*", "", l, flags=re.I) for l in lines
                  if GROUND_RX.search(l) and not team_re.search(l) and opponent not in l and not SERIES_RX.search(l)), "")
        ground = re.split(r"\s+(?:umpires?|scorers?|referee|toss|weather)\b", ground, maxsplit=1, flags=re.I)[0].strip(" :-|·,")
        series = next((l for l in lines if SERIES_RX.search(l) and not team_re.search(l) and opponent not in l
                       and "@" not in l and ground not in l and not _date(l)), "")
        mins = (int(t[1]) % 12 + (12 if (t[3] or "").lower().startswith("p") else 0)) * 60 + int(t[2]) if t else 24 * 60
        when = d.strftime("%a, %b ") + str(d.day) + (f" · {time_txt}" if time_txt else "")
        found.append(((d, mins), {"date": d.isoformat(), "day": d.strftime("%a, %b ") + str(d.day), "time": time_txt, "when": when,
                                  "opponent": opponent, "ground": ground[:80], "series": series[:80] or it.get("league", ""),
                                  "url": it.get("url", "")}))
    seen, out = set(), []
    for _, f in sorted(found, key=lambda x: x[0]):
        k = (f["date"], f["opponent"].lower())
        if k not in seen:
            seen.add(k); out.append(f)
    return out


def next_fixture(items, team_re, today=None):
    """The earliest upcoming Squad Eleven fixture, or None."""
    up = upcoming_fixtures(items, team_re, today)
    return up[0] if up else None


if __name__ == "__main__":
    data = home_data(json.load(open(sys.argv[1])))
    print(json.dumps(data, indent=1))
