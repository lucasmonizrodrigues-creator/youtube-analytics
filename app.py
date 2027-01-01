import streamlit as st
import googleapiclient.discovery

st.set_page_config(page_title="YouTube Analytics", page_icon="▶️")
if st.button("🔗 Share"):
    st.code("https://youtube-analytics-lqr8pkogceybwqrvbasmhv.streamlit.app/")
st.title("▶ YouTube Analytics")
st.write("Analyse any YouTube channel.")

API_KEY = st.secrets["YOUTUBE_API_KEY"]

youtube = googleapiclient.discovery.build(
    "youtube", "v3", developerKey=API_KEY
)

channel = st.text_input("Enter a channel handle (e.g. @YouTube)")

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



st.subheader("Subscriber Count")
st.line_chart({"Subscribers": [subscribers]})
                st.metric("Views", f'{int(stats.get("viewCount", 0)):,}')
                st.metric("Videos", f'{int(stats.get("videoCount", 0)):,}')
            else:
                st.error("Channel not found.")

        except Exception as e:
            st.error(f"Error: {e}")
            
