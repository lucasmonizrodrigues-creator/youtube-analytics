```python
import streamlit as st
import googleapiclient.discovery
import pandas as pd
from supabase import create_client
from datetime import datetime, timezone, timedelta
from tubecensus import TubeCensus

st.set_page_config(page_title="YouTube Analytics", page_icon="▶️")

st.title("▶ YouTube Analytics")
st.write("Analyse any YouTube channel.")

if st.button("🔗 Share"):
    st.code("https://youtube-analytics-lqr8pkogceybwqrvbasmhv.streamlit.app/")

API_KEY = st.secrets["YOUTUBE_API_KEY"]
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

youtube = googleapiclient.discovery.build(
    "youtube", "v3", developerKey=API_KEY
)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

@st.cache_resource
def get_tubecensus():
    return TubeCensus(data_dir="TubeCensus")

if "analysis" not in st.session_state:
    st.session_state.analysis = None

channel = st.text_input("Enter a YouTube channel handle (e.g. @YouTube)")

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
                    "handle": data["snippet"].get("customUrl", ""),
                    "views": int(stats.get("viewCount", 0)),
                    "videos": int(stats.get("videoCount", 0)),
                    "subscribers": int(stats["subscriberCount"])
                    if "subscriberCount" in stats else None
                }
            else:
                st.error("Channel not found.")

        except Exception as e:
            st.error(f"Error: {e}")
    else:
        st.warning("Enter a channel handle.")

if st.session_state.analysis:
    data = st.session_state.analysis

    st.subheader(data["name"])

    st.metric("Views", f'{data["views"]:,}')
    st.metric("Videos", f'{data["videos"]:,}')

    if data["subscribers"] is not None:
        subscribers = data["subscribers"]
        st.metric("Subscribers", f"{subscribers:,}")

        try:
            today = datetime.now(timezone.utc).date()

            previous = supabase.table("subscriber_history") \
                .select("recorded_at") \
                .eq("channel_id", data["id"]) \
                .order("recorded_at", desc=True) \
                .limit(1).execute()

            if not previous.data or pd.to_datetime(
                previous.data[0]["recorded_at"], utc=True
            ).date() != today:

                supabase.table("subscriber_history").insert({
                    "channel_id": data["id"],
                    "channel_name": data["name"],
                    "subscriber_count": subscribers
                }).execute()

            history = supabase.table("subscriber_history") \
                .select("recorded_at,subscriber_count") \
                .eq("channel_id", data["id"]) \
                .order("recorded_at") \
                .execute()

            df = pd.DataFrame(history.data)

            # Try to retrieve archived subscriber history
            try:
                tc = get_tubecensus()
                archived = tc.fetch(
                    [data["id"]],
                    by="ids",
                    from_ts="20050101000000",
                    to_ts=datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
                )

                if not archived.empty and "subs" in archived.columns:
                    st.info(
                        "TubeCensus found archived data. "
                        "It will be shown when available."
                    )

            except Exception:
                pass

            if not df.empty:
                df["recorded_at"] = pd.to_datetime(
                    df["recorded_at"], utc=True
                )

                st.subheader("Subscriber Growth")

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

                cutoff = datetime.now(timezone.utc) - timedelta(days=days)
                chart = df[df["recorded_at"] >= cutoff].copy()

                if not chart.empty:
                    first_date = df["recorded_at"].min().strftime("%d %b %Y")
                    st.caption(f"Tracking started: {first_date}")

                    chart = chart.set_index("recorded_at")
                    chart.index = chart.index.strftime("%d %b %Y")
                    chart.index.name = "Date"

                    st.line_chart(
                        chart["subscriber_count"].rename("Subscribers")
                    )

                    if len(chart) < 2:
                        st.caption(
                            "More points will appear as daily records are collected."
                        )
                else:
                    st.info("No subscriber history in this time range yet.")

        except Exception as e:
            st.error(f"Database error: {e}")

    else:
        st.info("This channel does not provide a public subscriber count.")
```
