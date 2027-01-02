import os
from datetime import datetime, timezone

import googleapiclient.discovery
from supabase import create_client

API_KEY = os.environ["YOUTUBE_API_KEY"]
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]

youtube = googleapiclient.discovery.build(
    "youtube", "v3", developerKey=API_KEY
)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

TOPICS = [
    "gaming",
    "Roblox",
    "music",
    "technology",
    "sports",
    "education",
    "entertainment"
]


def discover_channels():
    print("Discovering new channels...")

    for topic in TOPICS:
        try:
            result = youtube.search().list(
                part="snippet",
                q=topic,
                type="channel",
                maxResults=50
            ).execute()

            channels = []

            for item in result.get("items", []):
                channels.append({
                    "channel_id": item["id"]["channelId"],
                    "channel_name": item["snippet"]["title"]
                })

            if channels:
                supabase.table("tracked_channels").upsert(
                    channels
                ).execute()

            print(f"Discovered {len(channels)} channels for {topic}")

        except Exception as error:
            print("Discovery error:", topic, error)


def track_channels():
    channels = (
        supabase.table("tracked_channels")
        .select("channel_id")
        .execute()
    ).data

    print("Tracking", len(channels), "channels")

    for start in range(0, len(channels), 50):
        batch = channels[start:start + 50]
        ids = ",".join(c["channel_id"] for c in batch)

        try:
            result = youtube.channels().list(
                part="snippet,statistics",
                id=ids
            ).execute()

            for data in result.get("items", []):
                stats = data["statistics"]

                if "subscriberCount" not in stats:
                    continue

                supabase.table("subscriber_history").insert({
                    "channel_id": data["id"],
                    "channel_name": data["snippet"]["title"],
                    "subscriber_count": int(stats["subscriberCount"])
                }).execute()

                supabase.table("tracked_channels").update({
                    "channel_name": data["snippet"]["title"],
                    "last_checked": datetime.now(
                        timezone.utc
                    ).isoformat()
                }).eq("channel_id", data["id"]).execute()

                print("Updated:", data["snippet"]["title"])

        except Exception as error:
            print("Tracking error:", error)


if __name__ == "__main__":
    discover_channels()
    track_channels()