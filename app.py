from fastapi import FastAPI, Query
from qdrant_service import init_qdrant, search_posts, search_users, get_post, scroll_posts
from user_profile import get_user_vector
from embedder import get_embedding
from consumer import start_consumer
import asyncio
import math
import time

app = FastAPI(title="Recommendation Service")

@app.on_event("startup")
async def startup():
    init_qdrant()
    asyncio.create_task(start_consumer())
    print("🚀 Recommendation service started")

def trending_score(payload):
    likes = payload.get("likesCount", 0)
    saves = payload.get("savesCount", 0)
    views = payload.get("viewsCount", 0)
    shares = payload.get("sharesCount", 0)
    created_at = payload.get("createdAtTs", time.time())

    popularity = likes * 3 + saves * 5 + shares * 4 + views * 1
    age_hours = max((time.time() - created_at) / 3600, 1)
    decay = math.exp(-math.log(2) * age_hours / 48)
    return popularity * decay

@app.get("/recommend/posts/{user_id}")
def recommend_posts(user_id: str, limit: int = 20):
    user_vector = get_user_vector(user_id)
    if not user_vector:
        return {"items": [], "message": "No profile yet"}

    results = search_posts(user_vector, limit=limit, exclude_user_id=user_id)

    items = []
    for r in results:
        payload = r.payload or {}
        payload["similarityScore"] = r.score
        items.append(payload)

    return {"items": items}

@app.get("/recommend/users/{user_id}")
def recommend_users(user_id: str, limit: int = 10):
    user_vector = get_user_vector(user_id)
    if not user_vector:
        return {"items": [], "message": "No profile yet"}

    results = search_users(user_vector, limit=limit, exclude_user_id=user_id)

    items = []
    for r in results:
        payload = r.payload or {}
        payload["similarityScore"] = r.score
        items.append(payload)

    return {"items": items}

@app.get("/recommend/similar/{post_id}")
def similar_posts(post_id: str, limit: int = 10):
    post = get_post(post_id)
    if not post:
        return {"items": [], "message": "Post not found"}

    results = search_posts(post.vector, limit=limit)

    items = []
    for r in results:
        payload = r.payload or {}
        if payload.get("postId") != post_id:
            payload["similarityScore"] = r.score
            items.append(payload)

    return {"items": items[:limit]}

@app.get("/recommend/trending/{user_id}")
def personalized_trending(user_id: str, limit: int = 20):
    user_vector = get_user_vector(user_id)
    posts = scroll_posts(limit=200)

    scored = []
    for p in posts:
        payload = p.payload or {}
        vector = p.vector

        # cosine-ish similarity approximation from qdrant vector not directly scored here
        user_similarity = 0
        if user_vector and vector:
            dot = sum(a*b for a,b in zip(user_vector, vector))
            user_similarity = dot

        trend = trending_score(payload)
        final_score = (trend * 0.6) + (user_similarity * 0.4)

        payload["finalScore"] = final_score
        scored.append(payload)

    scored.sort(key=lambda x: x["finalScore"], reverse=True)
    return {"items": scored[:limit]}

@app.get("/recommend/search")
def personalized_search(user_id: str, q: str = Query(...), limit: int = 20):
    user_vector = get_user_vector(user_id)
    query_vector = get_embedding(q)

    # blend query + user preference
    if user_vector:
        blended = [(0.7 * qv + 0.3 * uv) for qv, uv in zip(query_vector, user_vector)]
    else:
        blended = query_vector

    results = search_posts(blended, limit=limit)

    items = []
    for r in results:
        payload = r.payload or {}
        payload["similarityScore"] = r.score
        items.append(payload)

    return {"items": items}

from user_profile import USER_MEMORY

@app.get("/user-profile/{user_id}")
def get_user_profile(user_id: str):
    return USER_MEMORY.get(user_id, {}) 