from pathlib import Path

import chromadb

DB_DIR = Path(__file__).parent / "chroma_db"


def search_policy(question, n_results=2):
    """Find the policy sections most relevant to a question."""
    client = chromadb.PersistentClient(path=str(DB_DIR))
    collection = client.get_collection(name="ap_policy")

    results = collection.query(query_texts=[question], n_results=n_results)

    matches = []
    for doc, meta, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        matches.append({
            "section": meta["section"],
            "source": meta["source"],
            "text": doc,
            "distance": round(distance, 3),  # lower = closer in meaning
        })
    return matches


if __name__ == "__main__":
    questions = [
        "What should AP do if an invoice is 5% over the purchase order?",
        "Who needs to approve a $12,000 invoice?",
        "The catering invoice has no PO. Can we pay it?",
        "What's the capital of France?",   # off-topic: see what happens
    ]
    for q in questions:
        print(f"\nQ: {q}")
        for m in search_policy(q):
            print(f"  [{m['distance']}] {m['section']}")
