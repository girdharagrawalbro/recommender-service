import time
from embedder import get_embedding, build_post_text
from qdrant_service import init_qdrant, upsert_post

posts = [
    {
        "postId": "p1",
        "userId": "u10",
        "caption": "Building AI agents with Python",
        "category": "tech",
        "tags": ["AI", "Python", "ML"],
        "mood": "productive",
        "likesCount": 50,
        "savesCount": 20,
        "viewsCount": 1000,
        "sharesCount": 8,
        "createdAtTs": time.time() - 3600
    },
    {
        "postId": "p2",
        "userId": "u11",
        "caption": "Best chest workout for beginners",
        "category": "fitness",
        "tags": ["gym", "fitness", "chest"],
        "mood": "energetic",
        "likesCount": 100,
        "savesCount": 40,
        "viewsCount": 3000,
        "sharesCount": 20,
        "createdAtTs": time.time() - 7200
    },
    {
        "postId": "p3",
        "userId": "u12",
        "caption": "MongoDB schema tips for scalable apps",
        "category": "tech",
        "tags": ["MongoDB", "backend", "Node.js"],
        "mood": "focused",
        "likesCount": 80,
        "savesCount": 30,
        "viewsCount": 2500,
        "sharesCount": 10,
        "createdAtTs": time.time() - 10800
    }
]

init_qdrant()

for p in posts:
    text = build_post_text(p)
    vec = get_embedding(text)
    upsert_post(p["postId"], vec, p)

print("✅ Seeded posts")