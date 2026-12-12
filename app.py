import itertools
import json
import math
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
import streamlit as st

# ================= CONFIG =================
# sigma = variance for each market. Edge = Prob - 0.5349
UPLOAD_DIR = Path("uploaded_screenshots")
PARTNER_PROJECTIONS_URL = "https://partner-api.prizepicks.com/projections"

MARKETS = {
    # NBA
    "NBA Points": {"sigma": 7.0, "components": ["PTS"]},
    "NBA Rebounds": {"sigma": 3.5, "components": ["REB"]},
    "NBA Assists": {"sigma": 3.0, "components": ["AST"]},
    "NBA Steals": {"sigma": 1.2, "components": ["STL"]},
    "NBA Blocks": {"sigma": 1.2, "components": ["BLK"]},
    "NBA 3PT Made": {"sigma": 1.5, "components": ["3PT"]},
    "NBA Turnovers": {"sigma": 1.5, "components": ["TO"]},
    "NBA PRA": {"sigma": 8.0, "components": ["PTS", "REB", "AST"]},
    "NBA Points+Rebounds": {"sigma": 7.0, "components": ["PTS", "REB"]},
    "NBA Points+Assists": {"sigma": 6.5, "components": ["PTS", "AST"]},
    "NBA Rebounds+Assists": {"sigma": 5.5, "components": ["REB", "AST"]},
    "NBA Fantasy Score": {"sigma": 9.0, "components": ["PTS", "REB", "AST", "STL", "BLK", "TO"]},
    # WNBA
    "WNBA Points": {"sigma": 6.0, "components": ["PTS"]},
    "WNBA Rebounds": {"sigma": 3.2, "components": ["REB"]},
    "WNBA Assists": {"sigma": 2.8, "components": ["AST"]},
    "WNBA Steals": {"sigma": 1.2, "components": ["STL"]},
    "WNBA Blocks": {"sigma": 1.1, "components": ["BLK"]},
    "WNBA 3PT Made": {"sigma": 1.4, "components": ["3PT"]},
    "WNBA PRA": {"sigma": 7.5, "components": ["PTS", "REB", "AST"]},
    "WNBA Fantasy Score": {"sigma": 8.5, "components": ["PTS", "REB", "AST", "STL", "BLK", "TO"]},
    # NFL
    "NFL Pass Yards": {"sigma": 55, "components": ["PassYds"]},
    "NFL Rush Yards": {"sigma": 28, "components": ["RushYds"]},
    "NFL Receiving Yards": {"sigma": 30, "components": ["RecYds"]},
    "NFL Receptions": {"sigma": 2.2, "components": ["Rec"]},
    "NFL Pass TDs": {"sigma": 1.0, "components": ["PassTD"]},
    "NFL Rush TDs": {"sigma": 0.8, "components": ["RushTD"]},
    "NFL Rec TDs": {"sigma": 0.8, "components": ["RecTD"]},
    "NFL Pass+Rush Yards": {"sigma": 60, "components": ["PassYds", "RushYds"]},
    "NFL Rush+Rec Yards": {"sigma": 35, "components": ["RushYds", "RecYds"]},
    "NFL Fantasy Score (QB)": {"sigma": 4.5, "components": ["PassYds", "PassTD", "INT", "RushYds", "RushTD", "RecYds", "RecTD", "Rec"]},
    "NFL Fantasy Score (Skill)": {"sigma": 5.5, "components": ["RushYds", "RecYds", "Rec", "RushTD", "RecTD"]},
    # MLB
    "MLB Hits": {"sigma": 1.2, "components": ["H"]},
    "MLB Runs": {"sigma": 1.0, "components": ["R"]},
    "MLB RBIs": {"sigma": 1.2, "components": ["RBI"]},
    "MLB Home Runs": {"sigma": 0.8, "components": ["HR"]},
    "MLB Total Bases": {"sigma": 1.5, "components": ["1B", "2B", "3B", "HR"]},
    "MLB Stolen Bases": {"sigma": 0.8, "components": ["SB"]},
    "MLB Walks": {"sigma": 1.0, "components": ["BB"]},
    "MLB Pitcher Strikeouts": {"sigma": 3.0, "components": ["K"]},
    "MLB Pitcher Outs": {"sigma": 4.0, "components": ["Outs"]},
    "MLB Fantasy Score (Hitter)": {"sigma": 8.0, "components": ["1B", "2B", "3B", "HR", "RBI", "R", "BB", "SB", "K"]},
    "MLB Fantasy Score (Pitcher)": {"sigma": 9.0, "components": ["IP", "K", "W", "ER"]},
    # NHL
    "NHL Points": {"sigma": 1.2, "components": ["G", "A"]},
    "NHL Goals": {"sigma": 0.9, "components": ["G"]},
    "NHL Assists": {"sigma": 1.0, "components": ["A"]},
    "NHL Shots on Goal": {"sigma": 1.8, "components": ["SOG"]},
    "NHL Blocks": {"sigma": 1.5, "components": ["BLK"]},
    "NHL Hits": {"sigma": 1.8, "components": ["HIT"]},
    "NHL Saves": {"sigma": 8.0, "components": ["Saves"]},
    "NHL Fantasy Score": {"sigma": 3.5, "components": ["G", "A", "SOG", "BLK", "HIT"]},
    # SOCCER
    "Soccer Goals": {"sigma": 0.9, "components": ["G"]},
    "Soccer Assists": {"sigma": 0.8, "components": ["A"]},
    "Soccer Shots": {"sigma": 1.8, "components": ["Shots"]},
    "Soccer Shots on Target": {"sigma": 1.2, "components": ["SOT"]},
    "Soccer Passes Attempted": {"sigma": 12.0, "components": ["PassAtt"]},
    "Soccer Tackles": {"sigma": 1.8, "components": ["Tackles"]},
    "Soccer Fouls": {"sigma": 1.2, "components": ["Fouls"]},
    "Soccer Fantasy Score": {"sigma": 6.0, "components": ["G", "A", "SOT", "Shots", "PassAtt", "Tackles", "INT", "Fouls"]},
    # ESPORTS
    "Esports Kills": {"sigma": 7.0, "components": ["Kills"]},
    "Esports Headshots": {"sigma": 5.0, "components": ["HS"]},
    "Esports Assists": {"sigma": 4.0, "components": ["Assists"]},
    "Esports Deaths": {"sigma": 4.0, "components": ["Deaths"]},
    "Esports ADR": {"sigma": 25, "components": ["ADR"]},
    "Esports KAST": {"sigma": 12, "components": ["KAST"]},
    "Esports Fantasy Score (CS2)": {"sigma": 7.0, "components": ["Kills", "Assists", "HS", "Deaths"]},
    "Esports Fantasy Score (VAL/LoL)": {"sigma": 7.0, "components": ["Kills", "Assists", "Deaths"]},
}

STAT_ALIASES = {
    "points": "NBA Points",
    "pts": "NBA Points",
    "rebounds": "NBA Rebounds",
    "rebs": "NBA Rebounds",
    "assists": "NBA Assists",
    "asts": "NBA Assists",
    "steals": "NBA Steals",
    "stls": "NBA Steals",
    "blocked shots": "NBA Blocks",
    "blocks": "NBA Blocks",
    "3-pt made": "NBA 3PT Made",
    "3pt made": "NBA 3PT Made",
    "turnovers": "NBA Turnovers",
    "pts+rebs+asts": "NBA PRA",
    "pra": "NBA PRA",
    "pts+rebs": "NBA Points+Rebounds",
    "pts+asts": "NBA Points+Assists",
    "rebs+asts": "NBA Rebounds+Assists",
    "fantasy score": "NBA Fantasy Score",
    "passing yards": "NFL Pass Yards",
    "pass yards": "NFL Pass Yards",
    "rushing yards": "NFL Rush Yards",
    "rush yards": "NFL Rush Yards",
    "receiving yards": "NFL Receiving Yards",
    "receptions": "NFL Receptions",
    "pass tds": "NFL Pass TDs",
    "rush tds": "NFL Rush TDs",
    "rec tds": "NFL Rec TDs",
    "hits": "MLB Hits",
    "runs": "MLB Runs",
    "rbis": "MLB RBIs",
    "home runs": "MLB Home Runs",
    "total bases": "MLB Total Bases",
    "stolen bases": "MLB Stolen Bases",
    "walks": "MLB Walks",
    "pitcher strikeouts": "MLB Pitcher Strikeouts",
    "strikeouts": "MLB Pitcher Strikeouts",
    "shots on goal": "NHL Shots on Goal",
    "sog": "NHL Shots on Goal",
    "saves": "NHL Saves",
    "goals": "Soccer Goals",
    "shots": "Soccer Shots",
    "shots on target": "Soccer Shots on Target",
    "tackles": "Soccer Tackles",
    "kills": "Esports Kills",
    "headshots": "Esports Headshots",
    "deaths": "Esports Deaths",
}

DEFAULT_CANDIDATES = [
    {"player": "Player A", "market": "NBA PRA", "line": 28.5, "last5": [33, 31, 29, 34, 30], "last10_avg": 30.5, "season_avg": 29.8, "adjustments": {"matchup": 1.5}, "components": {"PTS": 19, "REB": 6, "AST": 6}},
    {"player": "Player B", "market": "NBA Fantasy Score", "line": 34.0, "last5": [40, 37, 38, 36, 39], "last10_avg": 37.2, "season_avg": 36.0, "adjustments": {"minutes": 1.0}, "components": {"PTS": 20, "REB": 6, "AST": 5, "STL": 1.5, "BLK": 1.0, "TO": 1.5}},
    {"player": "Player C", "market": "NFL Pass Yards", "line": 245.5, "last5": [280, 265, 290, 255, 275], "last10_avg": 268.0, "season_avg": 262.0, "adjustments": {"matchup": 4.0}, "components": {"PassYds": 270}},
    {"player": "Player D", "market": "NHL Shots on Goal", "line": 2.5, "last5": [4, 3, 4, 3, 4], "last10_avg": 3.5, "season_avg": 3.3, "adjustments": {"pace": 0.2}, "components": {"SOG": 3.6}},
    {"player": "Player E", "market": "MLB Total Bases", "line": 1.5, "last5": [2, 3, 1, 2, 2], "last10_avg": 2.1, "season_avg": 1.9, "adjustments": {"matchup": 0.2}, "components": {"1B": 1.0, "2B": 0.5, "3B": 0.0, "HR": 0.2}},
    {"player": "Player F", "market": "Esports Kills", "line": 34.5, "last5": [40, 38, 42, 37, 39], "last10_avg": 38.8, "season_avg": 37.5, "adjustments": {"matchup": 1.5}, "components": {"Kills": 39.0}},
    {"player": "Player G", "market": "Soccer Shots on Target", "line": 1.5, "last5": [2, 2, 1, 2, 3], "last10_avg": 2.0, "season_avg": 1.9, "adjustments": {"matchup": 0.2}, "components": {"SOT": 2.1}},
]


# ================= FORMULAS =================
def component_fantasy(market, c):
    if market in ["NBA Fantasy Score", "WNBA Fantasy Score"]:
        return c.get("PTS", 0) * 1 + c.get("REB", 0) * 1.2 + c.get("AST", 0) * 1.5 + c.get("STL", 0) * 3 + c.get("BLK", 0) * 3 - c.get("TO", 0) * 1
    if market in ["NBA PRA", "WNBA PRA"]:
        return c.get("PTS", 0) + c.get("REB", 0) + c.get("AST", 0)
    if market == "NBA Points+Rebounds":
        return c.get("PTS", 0) + c.get("REB", 0)
    if market == "NBA Points+Assists":
        return c.get("PTS", 0) + c.get("AST", 0)
    if market == "NBA Rebounds+Assists":
        return c.get("REB", 0) + c.get("AST", 0)
    if market == "NFL Pass+Rush Yards":
        return c.get("PassYds", 0) + c.get("RushYds", 0)
    if market == "NFL Rush+Rec Yards":
        return c.get("RushYds", 0) + c.get("RecYds", 0)
    if market == "NFL Fantasy Score (QB)":
        return c.get("PassYds", 0) / 25 + c.get("PassTD", 0) * 4 - c.get("INT", 0) * 2 + c.get("RushYds", 0) / 10 + c.get("RushTD", 0) * 6 + c.get("RecYds", 0) / 10 + c.get("RecTD", 0) * 6 + c.get("Rec", 0) * 1
    if market == "NFL Fantasy Score (Skill)":
        return c.get("RushYds", 0) / 10 + c.get("RecYds", 0) / 10 + c.get("Rec", 0) * 1 + c.get("RushTD", 0) * 6 + c.get("RecTD", 0) * 6
    if market == "MLB Total Bases":
        return c.get("1B", 0) + c.get("2B", 0) * 2 + c.get("3B", 0) * 3 + c.get("HR", 0) * 4
    if market == "MLB Fantasy Score (Hitter)":
        return c.get("1B", 0) * 3 + c.get("2B", 0) * 5 + c.get("3B", 0) * 8 + c.get("HR", 0) * 10 + c.get("RBI", 0) * 2 + c.get("R", 0) * 2 + c.get("BB", 0) * 2 + c.get("SB", 0) * 5 - c.get("K", 0) * 1
    if market == "MLB Fantasy Score (Pitcher)":
        return c.get("IP", 0) * 3 + c.get("K", 0) * 3 + c.get("W", 0) * 6 - c.get("ER", 0) * 3
    if market == "NHL Points":
        return c.get("G", 0) + c.get("A", 0)
    if market == "NHL Fantasy Score":
        return c.get("G", 0) * 3 + c.get("A", 0) * 2 + c.get("SOG", 0) * 0.5 + c.get("BLK", 0) * 0.5 + c.get("HIT", 0) * 0.5
    if market == "Soccer Fantasy Score":
        return c.get("G", 0) * 7 + c.get("A", 0) * 5 + c.get("SOT", 0) * 2 + c.get("Shots", 0) * 0.5 + c.get("PassAtt", 0) * 0.1 + c.get("Tackles", 0) * 1 + c.get("INT", 0) * 1 - c.get("Fouls", 0) * 0.5
    if market == "Esports Fantasy Score (CS2)":
        return c.get("Kills", 0) * 1 + c.get("Assists", 0) * 0.5 + c.get("HS", 0) * 0.5 - c.get("Deaths", 0) * 0.5
    if market == "Esports Fantasy Score (VAL/LoL)":
        return c.get("Kills", 0) * 2 + c.get("Assists", 0) * 1 - c.get("Deaths", 0) * 1
    comps = MARKETS.get(market, {}).get("components", [])
    if len(comps) == 1:
        return c.get(comps[0], 0)
    return sum(c.get(k, 0) for k in comps)


# ================= CORE MATH =================
def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def over_prob(projection, line, sigma):
    return 1 - norm_cdf((line - projection) / sigma)


def last5_checker(last5, line):
    clean_l5 = [float(x) for x in last5 if x is not None] or [float(line)]
    avg = sum(clean_l5) / len(clean_l5)
    hits = sum(1 for v in clean_l5 if v > line)
    return {
        "avg": round(avg, 2),
        "hits": f"{hits}/{len(clean_l5)} OVER",
        "hit_rate": round(hits / len(clean_l5) * 100, 1),
        "last5": clean_l5,
    }


def direct_projection(last5_avg, last10_avg, season_avg, adjustments):
    adj_vals = [float(v) for v in (adjustments or {}).values() if isinstance(v, (int, float))]
    base = 0.5 * last5_avg + 0.3 * last10_avg + 0.2 * season_avg
    total_adj = sum(adj_vals)
    return round(base + total_adj, 2), round(base, 2)


def verdict_for(projection, line, sigma):
    op = over_prob(projection, line, sigma)
    up = 1 - op
    if op >= up:
        side, prob = "MORE", op
    else:
        side, prob = "LESS", up
    edge = (prob - 0.5349) * 100
    if edge >= 15:
        strength = "STRONG"
    elif edge >= 8:
        strength = "LEAN"
    elif edge >= 0:
        strength = "SLIGHT"
    else:
        strength = "NO PLAY"
    if edge < 0:
        side = "NO PLAY"
    return {"side": side, "prob": round(prob * 100, 1), "edge": round(edge, 1), "strength": strength}


def trap_check(market, info):
    info = info or {}
    traps = []
    if "Fantasy" in market and info.get("turnovers", 0) >= 3:
        traps.append("TURNOVER DRAG: 3+ TO kills Fantasy, not in PRA")
    if "Fantasy" in market and info.get("steals", 0) >= 1.5:
        traps.append("STEAL VARIANCE: 0 vs 3 STL = 9-pt swing")
    if info.get("is_star") and info.get("spread", 0) >= 8:
        traps.append("BLOWOUT RISK: Star sits 4th if favorite by 8+")
    if info.get("is_guard") and info.get("opp_top5_def"):
        traps.append("ELITE DEFENSE vs GUARD: AST/STL crushed")
    if info.get("is_back_to_back"):
        traps.append("BACK-TO-BACK: Minutes / volume down")
    if market.startswith("NFL") and info.get("weather_wind", 0) >= 15:
        traps.append("WIND 15+ mph: Pass Yards down, Rush up")
    if market.startswith("NHL") and info.get("goalie_backup"):
        traps.append("BACKUP GOALIE: Every Points line jumps")
    if market.startswith("Soccer") and info.get("fouls", 0) >= 3:
        traps.append("FOUL / CARD RISK: Sub risk")
    if market.startswith("Esports") and info.get("blowout"):
        traps.append("BLOWOUT CAP: Maps 1-2 volume capped")
    return traps


def evaluate_verdict(market, player, line, last5, last10_avg, season_avg, adjustments, components, info=None):
    info = info or {}
    sigma = MARKETS[market]["sigma"]
    l5 = last5_checker(last5, line)
    direct, base = direct_projection(l5["avg"], last10_avg, season_avg, adjustments)
    comp = round(component_fantasy(market, components or {}), 2)
    d_v = verdict_for(direct, line, sigma)
    c_v = verdict_for(comp, line, sigma)
    if d_v["side"] == c_v["side"] and d_v["side"] != "NO PLAY":
        final_side = d_v["side"]
        final_strength = "STRONG - Both agree"
    elif "Fantasy" in market or "+" in market or market in ["NBA PRA", "NHL Points", "MLB Total Bases"]:
        final_side = c_v["side"]
        final_strength = "LEAN COMPONENT - Direct hides pieces"
    else:
        final_side = d_v["side"]
        final_strength = "LEAN DIRECT"
    traps = trap_check(market, info)
    return {
        "market": market,
        "player": player,
        "line": line,
        "l5": l5,
        "base": base,
        "direct": direct,
        "component": comp,
        "d_v": d_v,
        "c_v": c_v,
        "final": final_side,
        "final_strength": final_strength,
        "traps": traps,
    }


def resolve_market_name(raw_market):
    if not isinstance(raw_market, str):
        return None
    if raw_market in MARKETS:
        return raw_market
    cleaned = raw_market.strip().lower()
    if cleaned in STAT_ALIASES:
        return STAT_ALIASES[cleaned]
    for m_name in MARKETS:
        if m_name.lower() == cleaned:
            return m_name
    return None


def score_candidate_pick(pick):
    if not isinstance(pick, dict):
        return None
    market = resolve_market_name(pick.get("market", ""))
    if not market:
        return None
    try:
        line = float(pick.get("line", 0.0))
    except (TypeError, ValueError):
        return None
    last5 = pick.get("last5") or [line]
    last10_avg = float(pick.get("last10_avg", sum(last5) / len(last5)))
    season_avg = float(pick.get("season_avg", last10_avg))
    adjustments = pick.get("adjustments") if isinstance(pick.get("adjustments"), dict) else {}
    components = dict(pick["components"]) if isinstance(pick.get("components"), dict) else {}
    info = pick.get("info") if isinstance(pick.get("info"), dict) else {}

    sigma = MARKETS[market]["sigma"]
    l5 = last5_checker(last5, line)
    direct, _ = direct_projection(l5["avg"], last10_avg, season_avg, adjustments)

    comps_list = MARKETS[market]["components"]
    if not components and len(comps_list) == 1:
        components = {comps_list[0]: direct}

    comp = round(component_fantasy(market, components), 2)
    d_v = verdict_for(direct, line, sigma)
    c_v = verdict_for(comp, line, sigma)
    traps = trap_check(market, info)

    agreed = (
        d_v["side"] == c_v["side"]
        and d_v["side"] in ("MORE", "LESS")
        and d_v["edge"] > 0
        and c_v["edge"] > 0
        and len(traps) == 0
    )
    if not agreed:
        return None

    avg_edge = round((d_v["edge"] + c_v["edge"]) / 2.0, 2)
    return {
        "player": pick.get("player", "Unknown"),
        "market": market,
        "line": line,
        "side": d_v["side"],
        "direct_proj": direct,
        "comp_proj": comp,
        "avg_edge": avg_edge,
        "prob": d_v["prob"],
    }


def build_ranked_slips(agreed_picks, leg_size):
    ranked = sorted(agreed_picks, key=lambda x: x["avg_edge"], reverse=True)
    slips = []
    for combo in itertools.combinations(ranked, leg_size):
        players_in_slip = [p["player"] for p in combo]
        if len(set(players_in_slip)) < leg_size:
            continue
        total_edge = round(sum(p["avg_edge"] for p in combo), 2)
        slips.append(
            {
                "rank": 0,
                "legs": leg_size,
                "total_edge": total_edge,
                "picks": [
                    f"{p['player']} — {p['market']} {p['side']} {p['line']} (+{p['avg_edge']}%)"
                    for p in combo
                ],
            }
        )
    slips.sort(key=lambda s: s["total_edge"], reverse=True)
    for i, s in enumerate(slips, start=1):
        s["rank"] = i
    return slips


def parse_partner_payload(payload):
    if not isinstance(payload, dict):
        return []
    players = {}
    for item in payload.get("included", []) or []:
        if isinstance(item, dict) and item.get("type") == "new_player":
            attrs = item.get("attributes", {}) or {}
            players[item.get("id")] = attrs.get("name", "Unknown")

    rows = []
    for proj in payload.get("data", []) or []:
        if not isinstance(proj, dict):
            continue
        attrs = proj.get("attributes", {}) or {}
        rels = proj.get("relationships", {}) or {}
        player_id = (rels.get("new_player") or {}).get("data", {}).get("id")
        player_name = players.get(player_id) or attrs.get("description") or "Unknown"
        tier = attrs.get("projection_type") or attrs.get("odds_type") or "standard"
        rows.append(
            {
                "Player": player_name,
                "Market": attrs.get("stat_type", ""),
                "Line": attrs.get("line_score"),
                "Tier": tier,
                "Start Time": attrs.get("start_time", ""),
            }
        )
    return rows


def fetch_partner_board(league_id="", per_page=100):
    params = {"per_page": str(per_page), "single_stat": "true"}
    if str(league_id).strip():
        params["league_id"] = str(league_id).strip()

    url = f"{PARTNER_PROJECTIONS_URL}?{urllib.parse.urlencode(params)}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
        ),
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://app.prizepicks.com/",
        "Origin": "https://app.prizepicks.com",
    }

    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=12) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return parse_partner_payload(payload)


# ================= STREAMLIT UI =================
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
st.set_page_config(page_title="Final Verdict Machine", layout="wide")
st.title("Final Verdict Machine")

tab1, tab2, tab3, tab4 = st.tabs([
    "Tab 1 - 🔴 LIVE BOARD",
    "Infinite Screenshot Uploader",
    "Verdict Calculator",
    "♾️ SLIP BUILDER (5 & 6 LEG)",
])

with tab1:
    st.header("Tab 1 - 🔴 LIVE BOARD")
    st.caption(f"Endpoint: {PARTNER_PROJECTIONS_URL} • Auto-refreshes every 3 min")

    b_col1, b_col2, b_col3 = st.columns([2, 1, 1])
    with b_col1:
        league_id_input = st.text_input("League ID (optional)", value="")
    with b_col2:
        per_page_input = st.number_input("Max Rows", min_value=10, max_value=250, value=100, step=10)
    with b_col3:
        st.write("")
        st.write("")
        pull_now = st.button("Pull Now")

    if "live_board_rows" not in st.session_state:
        st.session_state.live_board_rows = []
    if "live_board_error" not in st.session_state:
        st.session_state.live_board_error = ""
    if "auto_refresh_enabled" not in st.session_state:
        st.session_state.auto_refresh_enabled = False

    st.session_state.auto_refresh_enabled = st.toggle(
        "Enable 3-minute auto-refresh polling",
        value=st.session_state.auto_refresh_enabled,
    )

    def refresh_board():
        try:
            st.session_state.live_board_rows = fetch_partner_board(
                league_id=league_id_input,
                per_page=int(per_page_input),
            )
            st.session_state.live_board_error = ""
        except urllib.error.HTTPError as e:
            st.session_state.live_board_error = (
                f"HTTP {e.code} from {PARTNER_PROJECTIONS_URL} (cloud/datacenter IPs or WAF often get 403)."
            )
        except Exception as e:
            st.session_state.live_board_error = f"Could not reach endpoint: {e}"

    if pull_now:
        refresh_board()

    def render_board_panel():
        if st.session_state.live_board_error:
            st.warning(st.session_state.live_board_error)
        if st.session_state.live_board_rows:
            st.dataframe(st.session_state.live_board_rows, width="stretch")
        else:
            st.info("Click 'Pull Now', paste JSON below, or use the Infinite Screenshot Uploader tab.")

    if st.session_state.auto_refresh_enabled:
        @st.fragment(run_every=180)
        def polled_board_panel():
            refresh_board()
            render_board_panel()

        polled_board_panel()
    else:
        render_board_panel()

    with st.expander("Fallback: Paste Raw JSON Response from partner-api.prizepicks.com/projections"):
        raw_json_text = st.text_area("Paste JSON payload here", value="", height=120)
        if st.button("Load Pasted JSON"):
            try:
                parsed = json.loads(raw_json_text)
                st.session_state.live_board_rows = parse_partner_payload(parsed)
                st.session_state.live_board_error = ""
                st.success(f"Loaded {len(st.session_state.live_board_rows)} rows.")
            except Exception as e:
                st.error(f"Invalid JSON: {e}")

with tab2:
    st.header("Infinite Screenshot Uploader")
    uploaded_files = st.file_uploader(
        "Upload any number of screenshots (select multiple or upload repeatedly)",
        type=["png", "jpg", "jpeg", "webp", "bmp", "gif"],
        accept_multiple_files=True,
    )

    if "saved_screenshots" not in st.session_state:
        st.session_state.saved_screenshots = []

    if uploaded_files:
        existing_names = {Path(p).name for p in st.session_state.saved_screenshots}
        for f in uploaded_files:
            safe_name = Path(f.name).name
            dest = UPLOAD_DIR / safe_name
            if safe_name not in existing_names:
                dest.write_bytes(f.getbuffer())
                st.session_state.saved_screenshots.append(str(dest))
                existing_names.add(safe_name)

    st.write(f"**Total uploaded this session:** {len(st.session_state.saved_screenshots)}")
    if st.session_state.saved_screenshots:
        st.write("Recent files:", st.session_state.saved_screenshots[-10:])

with tab3:
    st.header("Verdict Calculator")
    col1, col2, col3 = st.columns(3)

    with col1:
        market = st.selectbox("Market", list(MARKETS.keys()))
        player = st.text_input("Player", value="Example Player")
        line = st.number_input("Line", value=25.5, step=0.5)

    with col2:
        last5_raw = st.text_input("Last 5 (comma-separated)", value="28, 24, 31, 22, 27")
        last10_avg = st.number_input("Last 10 Avg", value=26.5, step=0.5)
        season_avg = st.number_input("Season Avg", value=25.8, step=0.5)

    with col3:
        adj_minutes = st.number_input("Adj: Minutes", value=0.0, step=0.5)
        adj_matchup = st.number_input("Adj: Matchup", value=0.0, step=0.5)
        adj_other = st.number_input("Adj: Other Total", value=0.0, step=0.5)

    if st.button("Run Verdict", type="primary"):
        try:
            last5 = [float(x.strip()) for x in last5_raw.split(",") if x.strip()]
            if not last5:
                st.error("Enter at least one number in Last 5.")
            else:
                adjustments = {
                    "minutes": adj_minutes,
                    "usage": 0.0,
                    "matchup": adj_matchup,
                    "pace": 0.0,
                    "home": 0.0,
                    "rest": 0.0,
                    "blowout": adj_other,
                }
                res = evaluate_verdict(
                    market=market,
                    player=player,
                    line=line,
                    last5=last5,
                    last10_avg=last10_avg,
                    season_avg=season_avg,
                    adjustments=adjustments,
                    components={},
                    info={},
                )
                st.subheader(f"Final: {res['final']} — {res['final_strength']}")
                st.write(
                    f"**Last 5:** {res['l5']['last5']} | **Avg:** {res['l5']['avg']} | "
                    f"**Hits:** {res['l5']['hits']} ({res['l5']['hit_rate']}%)"
                )
                st.write(
                    f"**Base (50/30/20):** {res['base']} | **Direct Proj:** {res['direct']} | "
                    f"**Direct:** {res['d_v']['side']} {res['d_v']['prob']}% (Edge {res['d_v']['edge']:+.1f}%, {res['d_v']['strength']})"
                )
                if res["traps"]:
                    st.warning("Traps: " + ", ".join(res["traps"]))
        except ValueError:
            st.error("Make sure Last 5 contains valid numbers separated by commas.")

with tab4:
    st.header("♾️ SLIP BUILDER (5 & 6 LEG)")
    st.caption("Builds Top 6 primary slip + endless ranked 5-leg & 6-leg slips using MARKETS scoring & agreement rules.")

    if "candidate_picks" not in st.session_state:
        st.session_state.candidate_picks = list(DEFAULT_CANDIDATES)

    if st.session_state.get("live_board_rows"):
        if st.button("Import Live Board Rows into Slip Candidates"):
            imported = []
            for r in st.session_state.live_board_rows:
                m_resolved = resolve_market_name(r.get("Market", ""))
                if m_resolved and r.get("Line") is not None:
                    try:
                        line_val = float(r["Line"])
                    except (TypeError, ValueError):
                        continue
                    imported.append(
                        {
                            "player": r.get("Player", "Unknown"),
                            "market": m_resolved,
                            "line": line_val,
                            "last5": [line_val + 1.5] * 5,
                            "last10_avg": line_val + 1.2,
                            "season_avg": line_val + 1.0,
                            "adjustments": {},
                            "components": {},
                        }
                    )
            if imported:
                st.session_state.candidate_picks = imported
                st.success(f"Imported {len(imported)} matched market picks.")

    with st.expander("Add / Edit Candidate Picks (JSON list)"):
        picks_json = st.text_area(
            "Candidate picks JSON",
            value=json.dumps(st.session_state.candidate_picks, indent=2),
            height=180,
        )
        if st.button("Save Candidate Picks"):
            try:
                parsed_picks = json.loads(picks_json)
                if isinstance(parsed_picks, list):
                    st.session_state.candidate_picks = parsed_picks
                    st.success("Candidate picks updated.")
                else:
                    st.error("JSON must be a list of pick objects.")
            except Exception as e:
                st.error(f"Invalid JSON: {e}")

    agreed_picks = []
    for p in st.session_state.candidate_picks:
        scored = score_candidate_pick(p)
        if scored:
            agreed_picks.append(scored)
    agreed_picks.sort(key=lambda x: x["avg_edge"], reverse=True)

    st.subheader(f"System-Agreed Picks ({len(agreed_picks)})")
    if len(agreed_picks) < 5:
        st.info("Need at least 5 system-agreed picks with positive edge and no traps to build 5-leg/6-leg slips.")
    else:
        top6 = agreed_picks[:6]
        st.markdown("### Primary Top 6 Picks")
        st.dataframe(top6, width="stretch")

        slips_5 = build_ranked_slips(agreed_picks, 5)
        slips_6 = build_ranked_slips(agreed_picks, 6) if len(agreed_picks) >= 6 else []

        if "slip_batch_size" not in st.session_state:
            st.session_state.slip_batch_size = 20

        st.markdown("### Endless Ranked 5-Leg Slips")
        st.write(f"Total ranked 5-leg combinations: **{len(slips_5)}** (showing top {min(st.session_state.slip_batch_size, len(slips_5))})")
        for s in slips_5[: st.session_state.slip_batch_size]:
            st.write(f"**#5-Leg Rank {s['rank']}** (Total Edge +{s['total_edge']}%): " + " | ".join(s["picks"]))

        if slips_6:
            st.markdown("### Endless Ranked 6-Leg Slips")
            st.write(f"Total ranked 6-leg combinations: **{len(slips_6)}** (showing top {min(st.session_state.slip_batch_size, len(slips_6))})")
            for s in slips_6[: st.session_state.slip_batch_size]:
                st.write(f"**#6-Leg Rank {s['rank']}** (Total Edge +{s['total_edge']}%): " + " | ".join(s["picks"]))

        if st.button("Show Next 20 Ranked Slips"):
            st.session_state.slip_batch_size += 20
            st.rerun()