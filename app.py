
import streamlit as st
import googleapiclient.discovery
import pandas as pd
from supabase import create_client
from datetime import datetime, timezone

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

            if not df.empty:
                df["recorded_at"] = pd.to_datetime(
                    df["recorded_at"], utc=True
                )

                df = df.set_index("recorded_at")
                st.subheader("Subscriber Growth")

                _, right = st.columns([3, 1])

                with right:
                    period = st.selectbox(
                        "",
                        ["Daily", "Weekly", "Monthly"],
                        label_visibility="collapsed"
                    )

                settings = {
                    "Daily": ("D", 7, "%d %b"),
                    "Weekly": ("W", 7, "Week of %d %b"),
                    "Monthly": ("ME", 12, "%b %Y")
                }

                frequency, limit, date_format = settings[period]

                chart = (
                    df["subscriber_count"]
                    
                    .resample(frequency)
                    .last()
                    .dropna()
                    .tail(limit)
                )

                chart.index = chart.index.strftime(date_format)
                chart.index.name = "Date"
                chart = chart.to_frame("Subscribers")

                st.line_chart(chart)

                if len(chart) < 2:
                    st.caption(
                        "More data will appear as subscriber records are collected."
                    )

        except Exception as e:
            st.error(f"Database error: {e}")

    else:
        st.info("This channel does not provide a public subscriber count.")
