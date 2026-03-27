import asyncio
import json
from nats.aio.client import Client as NATS
from config import NATS_URL
from embedder import get_embedding, build_post_text
from qdrant_service import upsert_post
from user_profile import update_user_from_post_event, update_user_from_search_event

nc = NATS()

async def process_message(msg):
    subject = msg.subject
    data = json.loads(msg.data.decode())

    print(f"📩 Received [{subject}] -> {data}")

    if subject == "post.created" or subject == "post.updated":
        post_text = build_post_text(data)
        vector = get_embedding(post_text)

        upsert_post(
            post_id=data["postId"],
            vector=vector,
            payload=data
        )
        print(f"✅ Indexed post {data['postId']}")

    elif subject.startswith("user.activity."):
        action = data.get("action")

        if action in ["like", "save", "view", "share", "comment"]:
            update_user_from_post_event(data)
            print(f"✅ Updated user profile from {action}")

        elif action == "search":
            update_user_from_search_event(data)
            print("✅ Updated user profile from search")

async def start_consumer():
    await nc.connect(NATS_URL)

    subjects = [
        "post.created",
        "post.updated",
        "user.activity.like",
        "user.activity.save",
        "user.activity.view",
        "user.activity.share",
        "user.activity.comment",
        "user.activity.search",
    ]

    for sub in subjects:
        await nc.subscribe(sub, cb=process_message)
        print(f"📡 Subscribed to {sub}")

    while True:
        await asyncio.sleep(1)