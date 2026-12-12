from pathlib import Path
import streamlit as st

from final_verdict_machine import (
    MARKETS,
    component_fantasy,
    direct_projection,
    last5_checker,
    run_verdict,
    trap_check,
    verdict_for,
)

UPLOAD_DIR = Path("uploaded_screenshots")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="Final Verdict Machine", layout="wide")
st.title("Final Verdict Machine")
st.caption("Multi-sport projection & verdict calculator + infinite screenshot uploader")

# ---------------- INFINITE SCREENSHOT UPLOADER ----------------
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

st.divider()

# ---------------- VERDICT CALCULATOR ----------------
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
            sigma = MARKETS[market]["sigma"]
            l5 = last5_checker(last5, line)
            direct, base = direct_projection(l5["avg"], last10_avg, season_avg, adjustments)
            comp = round(component_fantasy(market, {}), 2)
            d_v = verdict_for(direct, line, sigma)
            c_v = verdict_for(comp, line, sigma)
            traps = trap_check(market, {})

            st.subheader(f"Result: {d_v['side']} ({d_v['strength']})")
            st.write(
                f"**Last 5:** {l5['last5']} | **Avg:** {l5['avg']} | **Hits:** {l5['hits']} ({l5['hit_rate']}%)"
            )
            st.write(
                f"**Base (50/30/20):** {base} | **Direct Proj:** {direct} | **Prob:** {d_v['prob']}% | **Edge:** {d_v['edge']:+.1f}%"
            )
            if traps:
                st.warning("Traps: " + ", ".join(traps))

            # Also log to console/return dict via run_verdict
            run_verdict(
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
    except ValueError:
        st.error("Make sure Last 5 contains valid numbers separated by commas.")
