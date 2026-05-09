# Phase 1: Vector-Based Persona Matching (The Router)
# Uses FAISS + Sentence Transformers to route posts to relevant bots

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

# Initialize the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Bot personas
BOT_PERSONAS = {
    "Bot_A": (
        "I believe AI and crypto will solve all human problems. "
        "I am highly optimistic about technology, Elon Musk, and "
        "space exploration. I dismiss regulatory concerns."
    ),
    "Bot_B": (
        "I believe late-stage capitalism and tech monopolies are "
        "destroying society. I am highly critical of AI, social media, "
        "and billionaires. I value privacy and nature."
    ),
    "Bot_C": (
        "I strictly care about markets, interest rates, trading algorithms, "
        "and making money. I speak in finance jargon and view everything "
        "through the lens of ROI."
    ),
}


def build_persona_index():
    """
    Generate embeddings for all bot personas
    and store them in a FAISS index.
    Returns the index and ordered list of bot IDs.
    """
    bot_ids = list(BOT_PERSONAS.keys())
    persona_texts = [BOT_PERSONAS[bot_id] for bot_id in bot_ids]

    # Generate embeddings
    embeddings = model.encode(persona_texts, normalize_embeddings=True)
    embeddings = np.array(embeddings).astype("float32")

    # Build FAISS index using Inner Product (equals cosine sim for normalized vectors)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    print(f"[Phase 1] FAISS index built with {index.ntotal} bot personas.")
    return index, bot_ids


def route_post_to_bots(post_content: str, threshold: float = 0.15):
    """
    Given a post, find all bots whose persona
    matches with cosine similarity above threshold.
    Returns list of matched bot IDs and their scores.
    """
    index, bot_ids = build_persona_index()

    # Embed the incoming post
    post_embedding = model.encode([post_content], normalize_embeddings=True)
    post_embedding = np.array(post_embedding).astype("float32")

    # Search against all personas
    scores, indices = index.search(post_embedding, len(bot_ids))

    matched_bots = []
    print(f"\n[Phase 1] Routing post: '{post_content}'")
    print(f"[Phase 1] Similarity Scores:")

    for score, idx in zip(scores[0], indices[0]):
        bot_id = bot_ids[idx]
        print(f"  {bot_id}: {score:.4f}")
        if score >= threshold:
            matched_bots.append({"bot_id": bot_id, "score": round(float(score), 4)})

    if matched_bots:
        print(f"[Phase 1] Matched Bots: {[b['bot_id'] for b in matched_bots]}")
    else:
        print("[Phase 1] No bots matched above threshold.")

    return matched_bots


if __name__ == "__main__":
    # Test with sample posts
    test_posts = [
        "OpenAI just released a new model that might replace junior developers.",
        "Bitcoin hits new all-time high amid regulatory ETF approvals.",
        "Big Tech is destroying democracy and killing small businesses.",
    ]

    for post in test_posts:
        result = route_post_to_bots(post)
        print(f"Result: {result}\n")
        print("-" * 60)