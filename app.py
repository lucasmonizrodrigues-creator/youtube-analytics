import streamlit as st
import googleapiclient.discovery
import pandas as pd
import altair as alt
from supabase import create_client
from datetime import datetime, timezone, timedelta

st.set_page_config(
    page_title="YouTube Analytics",
    page_icon="▶️",
    layout="wide"
)

st.title("▶ YouTube Analytics")
st.write("Analyse any YouTube channel.")

if st.button("🔗 Share"):
    st.code("https://youtube-analytics-lqr8pkogceybwqrvbasmhv.streamlit.app/")

API_KEY = st.secrets["YOUTUBE_API_KEY"]
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

youtube = googleapiclient.discovery.build(
    "youtube",
    "v3",
    developerKey=API_KEY
)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

if "analysis" not in st.session_state:
    st.session_state.analysis = None

channel = st.text_input(
    "Enter a YouTube channel handle (e.g. @YouTube)"
)

if st.button("Analyse Channel"):
    st.session_state.analysis = None

    if channel.strip():
        try:
            result = youtube.channels().list(
                part="snippet,statistics",
                forHandle=channel.strip()
            ).execute()

            if result.get("items"):
                data = result["items"][0]
                stats = data["statistics"]

                st.session_state.analysis = {
                    "id": data["id"],
                    "name": data["snippet"]["title"],
                    "views": int(stats.get("viewCount", 0)),
                    "videos": int(stats.get("videoCount", 0)),
                    "subscribers": int(stats["subscriberCount"])
                    if "subscriberCount" in stats else None
                }

                # Add channel to the daily tracker
                supabase.table("tracked_channels").upsert({
                    "channel_id": data["id"],
                    "channel_name": data["snippet"]["title"]
                }).execute()

            else:
                st.error("Channel not found.")

        except Exception as e:
            st.error(f"Error: {e}")
    else:
        st.warning("Enter a channel handle.")

if st.session_state.analysis:
    data = st.session_state.analysis

    st.subheader(data["name"])

    col1, col2, col3 = st.columns(3)

    col1.metric("Views", f'{data["views"]:,}')
    col2.metric("Videos", f'{data["videos"]:,}')

    if data["subscribers"] is not None:
        col3.metric("Subscribers", f'{data["subscribers"]:,}')

        try:
            today = datetime.now(timezone.utc).date()

            previous = (
                supabase.table("subscriber_history")
                .select("recorded_at")
                .eq("channel_id", data["id"])
                .order("recorded_at", desc=True)
                .limit(1)
                .execute()
            )

            if not previous.data or pd.to_datetime(
                previous.data[0]["recorded_at"], utc=True
            ).date() != today:

                supabase.table("subscriber_history").insert({
                    "channel_id": data["id"],
                    "channel_name": data["name"],
                    "subscriber_count": data["subscribers"]
                }).execute()

            history = (
                supabase.table("subscriber_history")
                .select("recorded_at,subscriber_count")
                .eq("channel_id", data["id"])
                .order("recorded_at")
                .execute()
            )

            df = pd.DataFrame(history.data)

            st.subheader("Subscriber Growth")

            if not df.empty:
                df["recorded_at"] = pd.to_datetime(
                    df["recorded_at"], utc=True
                )

                df["subscriber_count"] = pd.to_numeric(
                    df["subscriber_count"], errors="coerce"
                )

                df = df.dropna(subset=[
                    "recorded_at",
                    "subscriber_count"
                ])

                days = st.select_slider(
                    "Time range",
                    options=[7, 30, 90, 180, 365],
                    value=30,
                    format_func=lambda x: {
                        7: "7 days",
                        30: "30 days",
                        90: "90 days",
                        180: "6 months",
                        365: "1 year"
                    }[x]
                )

                cutoff = datetime.now(
                    timezone.utc
                ) - timedelta(days=days)

                chart_df = df[
                    df["recorded_at"] >= cutoff
                ].copy()

                if not chart_df.empty:
                    first_date = df["recorded_at"].min().strftime(
                        "%d %b %Y"
                    )

                    st.caption(
                        f"Tracking started: {first_date}"
                    )

                    chart_df["Subscribers"] = chart_df[
                        "subscriber_count"
                    ].astype(int)

                    chart = alt.Chart(chart_df).encode(
                        x=alt.X(
                            "recorded_at:T",
                            title="Date",
                            axis=alt.Axis(
                                format="%d %b",
                                labelAngle=0
                            )
                        ),
                        y=alt.Y(
                            "Subscribers:Q",
                            title="Subscribers",
                            axis=alt.Axis(format=",.0f"),
                            scale=alt.Scale(zero=False, nice=True)
                        ),
                        tooltip=[
                            alt.Tooltip(
                                "recorded_at:T",
                                title="Date",
                                format="%d %b %Y"
                            ),
                            alt.Tooltip(
                                "Subscribers:Q",
                                title="Subscribers",
                                format=",.0f"
                            )
                        ]
                    )

                    if len(chart_df) == 1:
                        chart = chart.mark_circle(size=120)
                    else:
                        chart = chart.mark_line(
                            point=alt.OverlayMarkDef(size=70)
                        )

                    st.altair_chart(
                        chart.properties(height=350),
                        use_container_width=True
                    )

                    if len(chart_df) < 2:
                        st.info(
                            "Only one recorded day so far. "
                            "The growth line will appear when more "
                            "daily records have been collected."
                        )

                else:
                    st.info(
                        "No subscriber history in this time range yet."
                    )

        except Exception as e:
            st.error(f"Database error: {e}")

    else:
        st.info(
            "This channel does not provide a public subscriber count."
        )