from pathlib import Path

import chromadb

BASE_DIR = Path(__file__).parent
POLICY_FILE = BASE_DIR / "policies" / "ap_policy.md"
DB_DIR = BASE_DIR / "chroma_db"   # ChromaDB saves everything in this folder


def split_into_sections(text):
    """Split the policy into chunks, one per '## ' section.
    Each chunk keeps its heading, so we always know where an answer came from."""
    sections = []
    for block in text.split("\n## ")[1:]:   # [1:] skips the title at the top
        title, _, body = block.partition("\n")
        sections.append({"title": title.strip(), "text": body.strip()})
    return sections


def main():
    text = POLICY_FILE.read_text()
    sections = split_into_sections(text)

    client = chromadb.PersistentClient(path=str(DB_DIR))
    collection = client.get_or_create_collection(name="ap_policy")

    # upsert = add or update. Running this again won't create duplicates
    # (the same idempotency idea as INSERT OR REPLACE in Step 3).
    collection.upsert(
        ids=[f"section-{i}" for i in range(len(sections))],
        documents=[f"{s['title']}: {s['text']}" for s in sections],
        metadatas=[{"section": s["title"], "source": POLICY_FILE.name} for s in sections],
    )

    print(f"Loaded {len(sections)} policy sections into ChromaDB:")
    for s in sections:
        print(f"  - {s['section'] if 'section' in s else s['title']}")


if __name__ == "__main__":
    main()
