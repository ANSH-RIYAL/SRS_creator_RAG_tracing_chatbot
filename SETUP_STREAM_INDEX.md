# Setup STREAM_UPDATE Index

## Quick Setup (Console UI - Recommended)

1. Go to: https://console.cloud.google.com/vertex-ai/matching-engine/indexes?project=srs-creator

2. Click **"CREATE INDEX"**

3. Fill in the form:

   **Basic Information:**
   - **Index name**: `srs-kb-index-stream`
   - **Description**: `SRS KB index with STREAM_UPDATE for real-time vector upserts`

   **Index Configuration:**
   - **Index update method**: `STREAM_UPDATE` ⚠️ **CRITICAL**
   - **Index algorithm**: `BRUTE_FORCE`
   - **Distance measure type**: `DOT_PRODUCT`
   - **Dimensions**: `768`
   - **Region**: `us-central1`

4. Click **"CREATE"** and wait 10-20 minutes for provisioning

5. Once created, get the **Index Resource Name** from the console (looks like: `projects/888139060921/locations/us-central1/indexes/1234567890`)

6. Create an **Index Endpoint**:
   - Go to: https://console.cloud.google.com/vertex-ai/matching-engine/index-endpoints?project=srs-creator
   - Click **"CREATE ENDPOINT"**
   - Name: `srs-kb-index-stream-endpoint`
   - Region: `us-central1`
   - Click **"CREATE"**
   - Once created, click **"DEPLOY INDEX"**
   - Select your `srs-kb-index-stream` index
   - Deployment ID: `srs_kb_deployed_stream`
   - Click **"DEPLOY"**

7. Update `configs/secrets.env`:
   ```bash
   VERTEX_INDEX_ID=srs-kb-index-stream
   VERTEX_INDEX_RESOURCE_NAME=projects/888139060921/locations/us-central1/indexes/YOUR_INDEX_ID
   VERTEX_INDEX_ENDPOINT_RESOURCE_NAME=projects/888139060921/locations/us-central1/indexEndpoints/YOUR_ENDPOINT_ID
   ```

## Alternative: gcloud CLI

If you prefer CLI, use the matching-engine specific commands (note: requires alpha/beta):

```bash
gcloud alpha vertex-ai matching-engine indexes create \
  --project=srs-creator \
  --region=us-central1 \
  --display-name="srs-kb-index-stream" \
  --metadata-file=index_metadata.json
```

Where `index_metadata.json` contains the proper format (check console for exact format after creating via UI).

## Test After Creation

Run: `python3 scripts/test_vector_services.py` to verify everything works.

