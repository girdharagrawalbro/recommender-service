from sentence_transformers import SentenceTransformer
from config import EMBEDDING_MODEL

model = SentenceTransformer(EMBEDDING_MODEL)

def get_embedding(text: str):
    if not text:
        text = "empty"
    return model.encode(text).tolist()

def build_post_text(post: dict) -> str:
    caption = post.get("caption", "")
    category = post.get("category", "")
    tags = " ".join(post.get("tags", []))
    mood = post.get("mood", "")
    return f"{caption} {category} {tags} {mood}".strip()

def build_user_interest_text(user_profile: dict) -> str:
    categories = " ".join(user_profile.get("top_categories", []))
    searches = " ".join(user_profile.get("recent_searches", []))
    tags = " ".join(user_profile.get("liked_tags", []))
    return f"{categories} {searches} {tags}".strip()