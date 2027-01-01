
import streamlit as st
import googleapiclient.discovery

st.set_page_config(page_title="YouTube Analytics", page_icon="▶️")

st.title("▶ YouTube Analytics")
st.write("Analyse any YouTube channel.")

if st.button("🔗 Share"):
    st.code("https://youtube-analytics-lqr8pkogceybwqrvbasmhv.streamlit.app/")

API_KEY = st.secrets["YOUTUBE_API_KEY"]

youtube = googleapiclient.discovery.build(
    "youtube", "v3", developerKey=API_KEY
)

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

                st.subheader(data["snippet"]["title"])

                subscribers = int(stats.get("subscriberCount", 0))
                views = int(stats.get("viewCount", 0))
                videos = int(stats.get("videoCount", 0))

                st.metric("Subscribers", f"{subscribers:,}")

                st.subheader("Subscriber Count Graph")
                st.line_chart({"Subscribers": [subscribers]})

                st.metric("Views", f"{views:,}")
                st.metric("Videos", f"{videos:,}")

            else:
                st.error("Channel not found.")

        except Exception as e:
            st.error(f"Error: {e}")
    else:
        st.warning("Enter a channel handle.")

