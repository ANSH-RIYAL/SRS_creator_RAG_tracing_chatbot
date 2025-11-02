#!/usr/bin/env bash
# Create a STREAM_UPDATE index for real-time vector upserts
# This replaces the BATCH_UPDATE index which doesn't support upsert_datapoints

PROJECT_ID="srs-creator"
REGION="us-central1"
INDEX_NAME="srs-kb-index-stream"

echo "Creating STREAM_UPDATE index (this takes 10-20 minutes)..."

gcloud ai indexes create \
  --project=$PROJECT_ID \
  --region=$REGION \
  --display-name=$INDEX_NAME \
  --metadata-from-file=metadata_file=<<EOF
{
  "config": {
    "approximateNeighborsCount": 10,
    "distanceMeasureType": "DOT_PRODUCT",
    "algorithmConfig": {
      "bruteForceConfig": {}
    },
    "shardSize": "SHARD_SIZE_MEDIUM"
  }
}
EOF

echo ""
echo "After creation, update configs/secrets.env with:"
echo "  VERTEX_INDEX_ID=srs-kb-index-stream"
echo "  VERTEX_INDEX_RESOURCE_NAME=<new_index_resource_name>"

