#!/usr/bin/env python3
"""Create a STREAM_UPDATE Vertex AI index for real-time vector upserts."""
import os
import json
from google.cloud import aiplatform_v1

# Set credentials
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = '/Users/anshriyal/Downloads/github/SRS_creator/firebase-credentials_dev.json'

PROJECT_ID = "srs-creator"
REGION = "us-central1"
DISPLAY_NAME = "srs-kb-index-stream"

# Initialize client
client = aiplatform_v1.IndexServiceClient()
parent = f"projects/{PROJECT_ID}/locations/{REGION}"

# Use gcloud command (most reliable)
import subprocess
import json

metadata_file = "/tmp/stream_index_metadata.json"
metadata = {
    "config": {
        "dimensions": 768,
        "distanceMeasureType": "DOT_PRODUCT_DISTANCE",
        "algorithmConfig": {
            "bruteForceConfig": {}
        },
        "shardSize": "SHARD_SIZE_MEDIUM"
    }
}

with open(metadata_file, 'w') as f:
    json.dump(metadata, f)

cmd = [
    "gcloud", "ai", "indexes", "create",
    f"--project={PROJECT_ID}",
    f"--region={REGION}",
    f"--display-name={DISPLAY_NAME}",
    f"--description=SRS KB index with STREAM_UPDATE for real-time vector upserts",
    f"--metadata-file={metadata_file}",
    "--index-update-method=STREAM_UPDATE"
]

print(f"Running: {' '.join(cmd)}")
result = subprocess.run(cmd, capture_output=True, text=True)
print(result.stdout)
if result.returncode != 0:
    print(f"Error: {result.stderr}")
    sys.exit(1)

print(f"Creating STREAM_UPDATE index: {DISPLAY_NAME}")
print(f"Project: {PROJECT_ID}, Region: {REGION}")
print("This may take 10-20 minutes...")

try:
    operation = client.create_index(parent=parent, index=index)
    print(f"\n✅ Operation started: {operation.name}")
    print("Waiting for completion (this takes 10-20 minutes)...")
    
    result = operation.result(timeout=1800)  # 30 min timeout
    
    print(f"\n✅ Index created successfully!")
    print(f"   Name: {result.name}")
    print(f"   Display Name: {result.display_name}")
    print(f"   Update Method: {aiplatform_v1.Index.IndexUpdateMethod(result.index_update_method).name}")
    print(f"\nUpdate configs/secrets.env with:")
    print(f"   VERTEX_INDEX_ID=srs-kb-index-stream")
    print(f"   VERTEX_INDEX_RESOURCE_NAME={result.name}")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

