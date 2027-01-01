
import streamlit as st
import googleapiclient.discovery
import pandas as pd
from supabase import create_client

st.set_page_config(page_title="YouTube Analytics", page_icon="▶️")

st.title("▶ YouTube Analytics")
st.write("Analyse any YouTube channel.")

if st.button("🔗 Share"):
    st.code("https://youtube-analytics-lqr8pkogceybwqrvbasmhv.streamlit.app/")

# Connect to databases
API_KEY = st.secrets["YOUTUBE_API_KEY"]
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

youtube = googleapiclient.discovery.build(
    "youtube", "v3", developerKey=API_KEY
)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

channel = st.text_input("Enter a YouTube channel handle (e.g. @YouTube)")

if st.button("Analyse Channel"):
    if channel:
        try:
            result = youtube.channels().list(
                part="snippet,statistics",
                forHandle=channel.strip()
            ).execute()

            if result.get("items"):
                data = result["items"][0]
                stats = data["statistics"]

                channel_id = data["id"]
                channel_name = data["snippet"]["title"]

                st.subheader(channel_name)

                views = int(stats.get("viewCount", 0))
                videos = int(stats.get("videoCount", 0))

                st.metric("Views", f"{views:,}")
                st.metric("Videos", f"{videos:,}")

                if "subscriberCount" in stats:
                    subscribers = int(stats["subscriberCount"])
                    st.metric("Subscribers", f"{subscribers:,}")

                    # Save new subscriber count if it has changed
                    previous = supabase.table("subscriber_history") \
                        .select("subscriber_count") \
                        .eq("channel_id", channel_id) \
                        .order("recorded_at", desc=True) \
                        .limit(1).execute()

                    if (
                        not previous.data
                        or int(previous.data[0]["subscriber_count"]) != subscribers
                    ):
                        supabase.table("subscriber_history").insert({
                            "channel_id": channel_id,
                            "channel_name": channel_name,
                            "subscriber_count": subscribers
                        }).execute()

                    # Get saved subscriber history
                    history = supabase.table("subscriber_history") \
                        .select("recorded_at,subscriber_count") \
                        .eq("channel_id", channel_id) \
                        .order("recorded_at") \
                        .execute()

                    df = pd.DataFrame(history.data)

                    if not df.empty:
                        df["recorded_at"] = pd.to_datetime(
                            df["recorded_at"], utc=True
                        )

                        df = df.set_index("recorded_at")

                        st.subheader("Subscriber Growth")

                        # Time period selector on the right
                        left, right = st.columns([3, 1])

                        with right:
                            period = st.selectbox(
                                "Time period",
                                ["Daily", "Weekly", "Monthly"]
                            )

                        frequencies = {
                            "Daily": "D",
                            "Weekly": "W",
                            "Monthly": "ME"
                        }

                        chart = (
                            df["subscriber_count"]
                            .resample(frequencies[period])
                            .last()
                            .dropna()
                            .to_frame("Subscribers")
                        )

                        st.line_chart(chart)

                        if len(chart) < 2:
                            st.caption(
                                "Your graph will show growth once more "
                                "subscriber records have been collected."
                            )

                else:
                    st.info("This channel does not provide a public subscriber count.")

            else:
                st.error("Channel not found.")

        except Exception as e:
            st.error(f"Error: {e}")

    else:
        st.warning("Enter a channel handle.")
