from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from config import QDRANT_HOST, QDRANT_PORT, POST_COLLECTION, USER_COLLECTION, VECTOR_SIZE
from qdrant_client.models import Filter, FieldCondition, MatchValue


client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)

def init_qdrant():
    existing = [c.name for c in client.get_collections().collections]

    if POST_COLLECTION not in existing:
        client.create_collection(
            collection_name=POST_COLLECTION,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )

    if USER_COLLECTION not in existing:
        client.create_collection(
            collection_name=USER_COLLECTION,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )

def upsert_post(post_id: str, vector: list, payload: dict):
    numeric_id = abs(hash(post_id))

    client.upsert(
        collection_name=POST_COLLECTION,
        points=[
            PointStruct(
                id=numeric_id,
                vector=vector,
                payload=payload
            )
        ]
    )
    
def upsert_user(user_id: str, vector: list, payload: dict):
    numeric_id = abs(hash(user_id))   # FIX

    client.upsert(
        collection_name=USER_COLLECTION,
        points=[
            PointStruct(
                id=numeric_id,
                vector=vector,
                payload=payload
            )
        ]
    )
    
def get_post(post_id: str):
    numeric_id = abs(hash(post_id))   # FIX
    result = client.retrieve(
        collection_name=POST_COLLECTION,
        ids=[numeric_id],
        with_vectors=True
    )
    return result[0] if result else None

def get_user(user_id: str):
    numeric_id = abs(hash(user_id))   # FIX
    result = client.retrieve(
        collection_name=USER_COLLECTION,
        ids=[numeric_id],
        with_vectors=True
    )
    return result[0] if result else None


def search_posts(vector: list, limit=20, exclude_user_id=None):
    query_filter = None

    if exclude_user_id:
        query_filter = Filter(
            must_not=[
                FieldCondition(
                    key="userId",
                    match=MatchValue(value=exclude_user_id)
                )
            ]
        )

    result = client.query_points(
        collection_name=POST_COLLECTION,
        query=vector,
        limit=limit,
        query_filter=query_filter,
        with_payload=True,
        with_vectors=False
    )

    return result.points


def search_users(vector: list, limit=10, exclude_user_id=None):
    query_filter = None

    if exclude_user_id:
        query_filter = Filter(
            must_not=[
                FieldCondition(
                    key="userId",
                    match=MatchValue(value=exclude_user_id)
                )
            ]
        )

    result = client.query_points(
        collection_name=USER_COLLECTION,
        query=vector,
        limit=limit,
        query_filter=query_filter,
        with_payload=True,
        with_vectors=False
    )

    return result.points

def scroll_posts(limit=100):
    points, _ = client.scroll(collection_name=POST_COLLECTION, limit=limit, with_payload=True, with_vectors=True)
    return points