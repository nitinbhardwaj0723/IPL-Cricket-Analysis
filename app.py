import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st

# -----------------------------
# Page Config
# -----------------------------
st.set_page_config(
    page_title="IPL Cricket Data Analysis",
    page_icon="🏏",
    layout="wide"
)

sns.set(style="whitegrid")

MATCHES_FILE = "data/matches.csv"
DELIVERIES_FILE = "data/deliveries.csv"

# -----------------------------
# Helper Functions
# -----------------------------
@st.cache_data
def load_data():
    matches = pd.read_csv(MATCHES_FILE)
    deliveries = pd.read_csv(DELIVERIES_FILE)

    # Normalize column names
    matches.columns = matches.columns.str.strip().str.lower().str.replace(" ", "_")
    deliveries.columns = deliveries.columns.str.strip().str.lower().str.replace(" ", "_")

    matches.dropna(how="all", inplace=True)
    deliveries.dropna(how="all", inplace=True)

    if "winner" in matches.columns:
        matches["winner"] = matches["winner"].fillna("No Result")

    return matches, deliveries

def get_cols(deliveries):
    batsman_col = "batsman" if "batsman" in deliveries.columns else "batter"
    bowler_col = "bowler"
    runs_col = "batsman_runs" if "batsman_runs" in deliveries.columns else "runs_off_bat"
    dismissal_kind_col = "dismissal_kind" if "dismissal_kind" in deliveries.columns else None
    return batsman_col, bowler_col, runs_col, dismissal_kind_col

def bar_chart(series, title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(x=series.values, y=series.index, ax=ax)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    st.pyplot(fig)

# -----------------------------
# App Header
# -----------------------------
st.title("🏏 IPL Cricket Data Analysis Dashboard")
st.caption("Analyze runs, wickets, teams, toss, venues, strike rate and more.")

# -----------------------------
# File Check
# -----------------------------
if not os.path.exists(MATCHES_FILE) or not os.path.exists(DELIVERIES_FILE):
    st.error("❌ Dataset files not found!")
    st.info("Please place `matches.csv` and `deliveries.csv` inside the `data/` folder.")
    st.stop()

# -----------------------------
# Load Data
# -----------------------------
matches, deliveries = load_data()
batsman_col, bowler_col, runs_col, dismissal_kind_col = get_cols(deliveries)

# -----------------------------
# Sidebar Filters
# -----------------------------
st.sidebar.header("🔎 Filters")

if "season" in matches.columns:
    seasons = sorted(matches["season"].dropna().unique().tolist())
    selected_seasons = st.sidebar.multiselect("Select Season(s)", seasons, default=seasons)
    matches_filtered = matches[matches["season"].isin(selected_seasons)]
else:
    matches_filtered = matches.copy()

# Filter deliveries by selected matches
if "id" in matches_filtered.columns and "match_id" in deliveries.columns:
    deliveries_filtered = deliveries[deliveries["match_id"].isin(matches_filtered["id"])]
else:
    deliveries_filtered = deliveries.copy()

# Team filter
team_options = []
if "winner" in matches_filtered.columns:
    team_options = sorted([t for t in matches_filtered["winner"].dropna().unique().tolist() if t != "No Result"])

selected_team = st.sidebar.selectbox("Select Team (optional)", ["All Teams"] + team_options)

if selected_team != "All Teams":
    if "team1" in matches_filtered.columns and "team2" in matches_filtered.columns:
        match_ids = matches_filtered[
            (matches_filtered["team1"] == selected_team) | (matches_filtered["team2"] == selected_team)
        ]["id"].tolist() if "id" in matches_filtered.columns else []
        if "match_id" in deliveries_filtered.columns and match_ids:
            deliveries_filtered = deliveries_filtered[deliveries_filtered["match_id"].isin(match_ids)]
        matches_filtered = matches_filtered[
            (matches_filtered["team1"] == selected_team) | (matches_filtered["team2"] == selected_team)
        ]

# -----------------------------
# KPIs
# -----------------------------
st.subheader("📌 Overview")

col1, col2, col3, col4 = st.columns(4)

total_matches = len(matches_filtered)
total_teams = len(pd.unique(pd.concat([
    matches_filtered["team1"] if "team1" in matches_filtered.columns else pd.Series(dtype=str),
    matches_filtered["team2"] if "team2" in matches_filtered.columns else pd.Series(dtype=str)
]).dropna()))
total_players = deliveries_filtered[batsman_col].nunique() if batsman_col in deliveries_filtered.columns else 0
total_runs = int(deliveries_filtered[runs_col].sum()) if runs_col in deliveries_filtered.columns else 0

col1.metric("Matches", total_matches)
col2.metric("Teams", total_teams)
col3.metric("Players", total_players)
col4.metric("Runs", total_runs)

st.divider()

# -----------------------------
# Tabs
# -----------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏏 Batting",
    "🎯 Bowling",
    "🏆 Teams",
    "🪙 Toss & Venues",
    "📋 Data Preview"
])

# =====================================================
# TAB 1: Batting
# =====================================================
with tab1:
    st.subheader("Top Run Scorers")

    top_runs = deliveries_filtered.groupby(batsman_col)[runs_col].sum().sort_values(ascending=False).head(10)
    st.dataframe(top_runs.reset_index().rename(columns={batsman_col: "Player", runs_col: "Runs"}), use_container_width=True)
    bar_chart(top_runs, "Top 10 Run Scorers", "Runs", "Player")

    st.subheader("Top Players with Most Sixes")
    most_sixes = deliveries_filtered[deliveries_filtered[runs_col] == 6][batsman_col].value_counts().head(10)
    st.dataframe(most_sixes.reset_index().rename(columns={"index": "Player", batsman_col: "Sixes"}), use_container_width=True)
    bar_chart(most_sixes, "Top 10 Players with Most Sixes", "Sixes", "Player")

    st.subheader("Top Players with Most Fours")
    most_fours = deliveries_filtered[deliveries_filtered[runs_col] == 4][batsman_col].value_counts().head(10)
    st.dataframe(most_fours.reset_index().rename(columns={"index": "Player", batsman_col: "Fours"}), use_container_width=True)
    bar_chart(most_fours, "Top 10 Players with Most Fours", "Fours", "Player")

    st.subheader("Best Strike Rate Players")
    if "wide_runs" in deliveries_filtered.columns:
        balls_faced = deliveries_filtered[deliveries_filtered["wide_runs"] == 0].groupby(batsman_col).size()
    else:
        balls_faced = deliveries_filtered.groupby(batsman_col).size()

    runs_scored = deliveries_filtered.groupby(batsman_col)[runs_col].sum()
    strike_rate = ((runs_scored / balls_faced) * 100).sort_values(ascending=False)
    strike_rate = strike_rate[balls_faced >= 100].head(10)

    st.dataframe(strike_rate.reset_index().rename(columns={batsman_col: "Player", 0: "Strike Rate"}), use_container_width=True)
    bar_chart(strike_rate, "Top Strike Rate Players (Min 100 Balls)", "Strike Rate", "Player")

# =====================================================
# TAB 2: Bowling
# =====================================================
with tab2:
    st.subheader("Top Wicket Takers")

    if dismissal_kind_col and dismissal_kind_col in deliveries_filtered.columns:
        wickets_data = deliveries_filtered[
            deliveries_filtered[dismissal_kind_col].notna() &
            (deliveries_filtered[dismissal_kind_col] != "run out")
        ]
    else:
        wickets_data = deliveries_filtered.copy()

    top_wickets = wickets_data[bowler_col].value_counts().head(10)
    st.dataframe(top_wickets.reset_index().rename(columns={"index": "Bowler", bowler_col: "Wickets"}), use_container_width=True)
    bar_chart(top_wickets, "Top 10 Wicket Takers", "Wickets", "Bowler")

    st.subheader("Best Economy Bowlers")
    if "total_runs" in deliveries_filtered.columns:
        runs_given = deliveries_filtered.groupby(bowler_col)["total_runs"].sum()
    else:
        runs_given = deliveries_filtered.groupby(bowler_col)[runs_col].sum()

    if "wide_runs" in deliveries_filtered.columns:
        balls_bowled = deliveries_filtered[deliveries_filtered["wide_runs"] == 0].groupby(bowler_col).size()
    else:
        balls_bowled = deliveries_filtered.groupby(bowler_col).size()

    economy = (runs_given / (balls_bowled / 6)).sort_values()
    economy = economy[balls_bowled >= 120].head(10)

    st.dataframe(economy.reset_index().rename(columns={bowler_col: "Bowler", 0: "Economy"}), use_container_width=True)
    bar_chart(economy, "Top Economy Bowlers (Min 20 Overs)", "Economy", "Bowler")

# =====================================================
# TAB 3: Teams
# =====================================================
with tab3:
    st.subheader("Team-wise Match Wins")

    team_wins = matches_filtered["winner"].value_counts().drop(labels=["No Result"], errors="ignore").head(10)
    st.dataframe(team_wins.reset_index().rename(columns={"index": "Team", "winner": "Wins"}), use_container_width=True)
    bar_chart(team_wins, "Team-wise Match Wins", "Wins", "Team")

    if "season" in matches_filtered.columns:
        st.subheader("Season-wise Winners")
        season_winners = matches_filtered.groupby("season")["winner"].last()
        st.dataframe(season_winners.reset_index().rename(columns={"winner": "Season Winner"}), use_container_width=True)

# =====================================================
# TAB 4: Toss & Venues
# =====================================================
with tab4:
    st.subheader("Toss Winner vs Match Winner")

    if "toss_winner" in matches_filtered.columns and "winner" in matches_filtered.columns and len(matches_filtered) > 0:
        toss_match_win = matches_filtered[matches_filtered["toss_winner"] == matches_filtered["winner"]]
        percentage = (len(toss_match_win) / len(matches_filtered)) * 100

        st.metric("Toss winner also won", f"{percentage:.2f}%")

        fig, ax = plt.subplots(figsize=(6, 6))
        ax.pie(
            [len(toss_match_win), len(matches_filtered) - len(toss_match_win)],
            labels=["Toss Winner Won", "Toss Winner Lost"],
            autopct="%1.1f%%",
            startangle=90
        )
        ax.set_title("Toss Winner vs Match Winner")
        st.pyplot(fig)

    if "venue" in matches_filtered.columns:
        st.subheader("Top Venues by Number of Matches")
        top_venues = matches_filtered["venue"].value_counts().head(10)
        st.dataframe(top_venues.reset_index().rename(columns={"index": "Venue", "venue": "Matches"}), use_container_width=True)
        bar_chart(top_venues, "Top 10 Venues by Matches Hosted", "Matches", "Venue")

# =====================================================
# TAB 5: Data Preview
# =====================================================
with tab5:
    st.subheader("Matches Data")
    st.dataframe(matches_filtered.head(20), use_container_width=True)

    st.subheader("Deliveries Data")
    st.dataframe(deliveries_filtered.head(20), use_container_width=True)

st.success("✅ Dashboard loaded successfully!")