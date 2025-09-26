import boto3
import json
from config import load_config

def ingest_vectors():
    # Load prepared vectors
    with open("vectors_data.json", 'r') as f:
        vector_data = json.load(f)

    # Convert to S3 Vectors format
    vectors = []
    for item in vector_data:
        vector = {
            "key": item['id'],
            "data": {"float32": item['embedding']},
            "metadata": {
                "user_id": item['metadata']['user_id'],
                "game_name": item['metadata']['game_name'],
                "category": item['metadata']['category'],
                "game_result": item['metadata']['game_result'],
                "location": item['metadata']['location']
            }
        }
        vectors.append(vector)

    print(f"Ingesting {len(vectors)} vectors...")

    config = load_config()

    # Create S3 Vectors client
    s3vectors = boto3.client("s3vectors", region_name=config['region'])

    # Ingest in batches of 500
    batch_size = 500
    success_count = 0

    for i in range(0, len(vectors), batch_size):
        batch = vectors[i:i+batch_size]
        
        try:
            s3vectors.put_vectors(
                vectorBucketName=config['resources']['s3_vector_bucket'],
                indexName=config['resources']['s3_vector_index'],
                vectors=batch
            )
            success_count += len(batch)
            print(f"✅ Batch {i//batch_size + 1}: {len(batch)} vectors ({success_count}/{len(vectors)})")
        except Exception as e:
            print(f"❌ Batch {i//batch_size + 1} failed: {e}")

    print(f"🎉 Ingested {success_count} vectors into S3 Vectors index")
    return True

if __name__ == "__main__":
    ingest_vectors()    