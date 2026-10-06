import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).parent.parent / ".env")

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge"
VECTOR_STORE_ID = os.getenv("VECTOR_STORE_ID")

# Get existing files
existing_files = {}

for vector_file in client.vector_stores.files.list(
    vector_store_id=VECTOR_STORE_ID
).data:
    file = client.files.retrieve(vector_file.id)
    existing_files[file.filename] = vector_file.id

# Add or replace files
for file_path in KNOWLEDGE_DIR.glob("*.md"):
    file_name = file_path.name
    print(f"Processing: {file_name}")

    # Remove existing file from vector store
    if file_name in existing_files:
        print(f"Replacing: {file_name}")

        client.vector_stores.files.delete(
            vector_store_id=VECTOR_STORE_ID,
            file_id=existing_files[file_name]
        )

    # Upload latest version
    with open(file_path, "rb") as file:
        uploaded_file = client.files.create(
            file=file,
            purpose="assistants"
        )

    # Add latest version to vector store
    client.vector_stores.files.create(
        vector_store_id=VECTOR_STORE_ID,
        file_id=uploaded_file.id
    )

    print(f"Updated: {file_name}")

print("Knowledge base update completed.")