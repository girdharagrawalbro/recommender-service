import numpy as np
from scoring import weighted_event_score
from qdrant_service import get_post, get_user, upsert_user
from embedder import get_embedding, build_user_interest_text

# in-memory cache for demo
# in production: store in Mongo/Redis/Postgres
USER_MEMORY = {}

def normalize(vec):
    arr = np.array(vec, dtype=float)
    norm = np.linalg.norm(arr)
    if norm == 0:
        return arr.tolist()
    return (arr / norm).tolist()

def average_vectors(vectors, weights):
    if not vectors:
        return None
    vectors = np.array(vectors, dtype=float)
    weights = np.array(weights, dtype=float).reshape(-1, 1)
    weighted_sum = np.sum(vectors * weights, axis=0)
    total_weight = np.sum(weights)
    if total_weight == 0:
        return vectors.mean(axis=0).tolist()
    return normalize((weighted_sum / total_weight).tolist())

def get_or_create_user_memory(user_id: str):
    if user_id not in USER_MEMORY:
        USER_MEMORY[user_id] = {
            "interests": [],
            "top_categories": [],
            "liked_tags": [],
            "recent_searches": [],
            "events": [],
            "vector": None
        }
    return USER_MEMORY[user_id]

def update_user_from_post_event(event: dict):
    user_id = event["userId"]
    post_id = event["postId"]
    action = event["action"]
    timestamp = event["timestamp"]

    user_mem = get_or_create_user_memory(user_id)
    post = get_post(post_id)
    if not post:
        return

    post_vector = post.vector
    post_payload = post.payload or {}

    score = weighted_event_score(action, timestamp)

    user_mem["events"].append({
        "postId": post_id,
        "action": action,
        "score": score,
        "timestamp": timestamp,
        "vector": post_vector
    })

    # keep recent 300
    user_mem["events"] = sorted(user_mem["events"], key=lambda x: x["timestamp"], reverse=True)[:300]

    category = post_payload.get("category")
    if category:
        user_mem["top_categories"].append(category)
        user_mem["top_categories"] = user_mem["top_categories"][-50:]

    tags = post_payload.get("tags", [])
    user_mem["liked_tags"].extend(tags)
    user_mem["liked_tags"] = user_mem["liked_tags"][-100:]

    rebuild_user_vector(user_id)

def update_user_from_search_event(event: dict):
    user_id = event["userId"]
    query = event["query"]
    timestamp = event["timestamp"]

    user_mem = get_or_create_user_memory(user_id)
    query_vector = get_embedding(query)
    score = weighted_event_score("search", timestamp)

    user_mem["events"].append({
        "postId": None,
        "action": "search",
        "score": score,
        "timestamp": timestamp,
        "vector": query_vector
    })

    user_mem["recent_searches"].append(query)
    user_mem["recent_searches"] = user_mem["recent_searches"][-50:]

    rebuild_user_vector(user_id)

def rebuild_user_vector(user_id: str):
    user_mem = get_or_create_user_memory(user_id)
    events = user_mem["events"]

    vectors = [e["vector"] for e in events if e.get("vector")]
    weights = [e["score"] for e in events if e.get("vector")]

    if not vectors:
        profile_text = build_user_interest_text(user_mem)
        vec = get_embedding(profile_text)
    else:
        vec = average_vectors(vectors, weights)

    user_mem["vector"] = vec

    upsert_user(
        user_id=user_id,
        vector=vec,
        payload={
            "userId": user_id,
            "top_categories": user_mem["top_categories"][-10:],
            "liked_tags": user_mem["liked_tags"][-20:],
            "recent_searches": user_mem["recent_searches"][-10:],
        }
    )

def get_user_vector(user_id: str):
    user_mem = get_or_create_user_memory(user_id)
    if user_mem["vector"]:
        return user_mem["vector"]

    qdrant_user = get_user(user_id)
    if qdrant_user:
        return qdrant_user.vector

    return None