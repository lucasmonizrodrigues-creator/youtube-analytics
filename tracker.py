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


def track_channels():
    channels = (
        supabase.table("tracked_channels")
        .select("channel_id,channel_name")
        .execute()
    ).data

    for channel in channels:
        try:
            result = youtube.channels().list(
                part="snippet,statistics",
                id=channel["channel_id"]
            ).execute()

            if not result.get("items"):
                continue

            data = result["items"][0]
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
                "last_checked": datetime.now(timezone.utc).isoformat()
            }).eq("channel_id", data["id"]).execute()

            print("Updated:", data["snippet"]["title"])

        except Exception as error:
            print("Failed:", channel["channel_id"], error)


if __name__ == "__main__":
    track_channels()