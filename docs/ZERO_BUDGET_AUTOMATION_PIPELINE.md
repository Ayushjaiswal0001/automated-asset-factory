# Zero-Budget Digital Asset Agency Automation Pipeline

This document describes the automated cloud rendering and asset publishing pipeline using only free-tier resources.

## Overview

The system implements a hybrid architecture that leverages:
- **GitHub Actions**: Orchestration and Gumroad API interaction (free tier: 2,000 minutes/month)
- **Google Colab**: Free GPU-accelerated FFmpeg rendering (free tier: 12 hours/day)
- **Google Drive**: Intermediate storage for render outputs (free tier: 15GB)
- **Gumroad**: Automated product file uploads via API (free tier)
- **Tigris R2**: Media asset storage (free tier: 10GB)

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        GITHUB ACTIONS                                │
│                      (Orchestration)                               │
├─────────────────────────────────────────────────────────────────────┤
│  1. Check for queued render jobs (every 15 min via cron)           │
│  2. Trigger Colab render worker via Drive file                     │
│  3. Poll for completion marker                                       │
│  4. Download output from Drive                                       │
│  5. Upload to Gumroad via 4-step multipart API                     │
│  6. Update job status in database                                    │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         │ JSON trigger file in Drive
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        GOOGLE COLAB                                  │
│                    (FFmpeg Rendering)                                │
├─────────────────────────────────────────────────────────────────────┤
│  1. Poll for render-trigger-*.json files                             │
│  2. Retrieve source media via clipforge CLI                          │
│  3. FFmpeg processing: crop, watermark, subtitles                    │
│  4. Upload completion marker + output files to Drive                 │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         │ Output files via webViewLink
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      GUMROAD PRODUCTS                                │
│                    (Asset Distribution)                                │
├─────────────────────────────────────────────────────────────────────┤
│  4-step multipart upload:                                            │
│    1. POST /v2/files/presign - Get S3 presigned URLs                 │
│    2. PUT each part (100MB) to presigned URLs                        │
│    3. POST /v2/files/complete - Finalize upload                        │
│    4. PUT /v2/products/:id - Attach file to product                  │
└─────────────────────────────────────────────────────────────────────┘
```

## Files

### GitHub Actions Workflow
- **`.github/workflows/render-to-gumroad.yml`**: Main orchestration workflow

### GitHub Scripts
- **`.github/scripts/check_completion.py`**: Polls Drive for completion markers
- **`.github/scripts/download_render_output.py`**: Downloads rendered files from Drive
- **`.github/scripts/upload_to_gumroad.py`**: Uploads files to Gumroad via API

### Colab Worker
- **`colab/ffmpeg_render_worker.py`**: Google Colab worker script for FFmpeg rendering

### Gumroad Integration
- **`scripts/upload_to_gumroad.py`**: Standalone Gumroad API upload script

### Adobe Stock Metadata
- **`scifi_loop_adobe_stock_metadata.json`**: Optimized metadata for scifi_loop.mp4

## Required Secrets

### GitHub Actions Secrets

| Secret | Description | Scope |
|--------|-------------|-------|
| `GUMROAD_ACCESS_TOKEN` | OAuth token with `edit_products` scope | Gumroad API |
| `GOOGLE_SERVICE_ACCOUNT_KEY` | JSON credentials file for Drive API | Google Cloud |
| `GOOGLE_DRIVE_FOLDER_ID` | Folder ID for render triggers/completions | Google Drive |
| `TURSO_DATABASE_URL` | Turso database connection string | Database |
| `TURSO_AUTH_TOKEN` | Turso authentication token | Database |
| `CLIPFORGE_S3_ENDPOINT_URL` | Object storage endpoint | Storage |
| `CLIPFORGE_S3_BUCKET` | Object storage bucket name | Storage |
| `CLIPFORGE_S3_ACCESS_KEY_ID` | Access key for storage | Storage |
| `CLIPFORGE_S3_SECRET_ACCESS_KEY` | Secret key for storage | Storage |

## Usage

### Manual Workflow Trigger

```bash
# Via GitHub UI:
# Go to Actions → Render to Gumroad → Run workflow
# Enter candidate_id and output_format

# Or via API:
curl -X POST \
  -H "Authorization: token YOUR_GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/repos/YOUR_REPO/dispatches \
  -d '{"event_type":"render_queued"}'
```

### Local Testing

```bash
# Test Gumroad upload (dry run)
GUMROAD_ACCESS_TOKEN=your_token \
python scripts/upload_to_gumroad.py \
  --job-id test-001 \
  --product-id https://gumroad.com/l/abc123 \
  --file ./test-output.zip \
  --dry-run

# Test with verbose output
GUMROAD_ACCESS_TOKEN=your_token \
python scripts/upload_to_gumroad.py \
  --job-id test-001 \
  --product-id abc123 \
  --file ./test-output.zip \
  --verbose
```

### Generate Adobe Stock Metadata

```bash
# For scifi_loop.mp4 (optimized)
python scripts/adobe_stock_metadata.py --optimized

# For any video file
python scripts/adobe_stock_metadata.py \
  --input /path/to/video.mp4 \
  --output video_metadata.json \
  --category scifi
```

## Gumroad 4-Step Multipart Upload Flow

### Step 1: Request Presigned URLs
```bash
curl -X POST https://api.gumroad.com/v2/files/presign \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"filename":"render.zip","file_size":52428800}'
```

Response:
```json
{
  "upload_id": "uuid-123",
  "key": "path/to/file.zip",
  "file_url": "https://cdn.gumroad.com/file.zip",
  "parts": [
    {"part_number": 1, "url": "https://presigned-url-1"},
    {"part_number": 2, "url": "https://presigned-url-2"}
  ]
}
```

### Step 2: Upload Each Part
```bash
curl -X PUT https://presigned-url-1 \
  --data-binary @part1.bin

curl -X PUT https://presigned-url-2 \
  --data-binary @part2.bin
```

### Step 3: Complete Upload
```bash
curl -X POST https://api.gumroad.com/v2/files/complete \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "upload_id": "uuid-123",
    "key": "path/to/file.zip",
    "parts": [{"part_number": 1, "etag": "abc"}, {"part_number": 2, "etag": "def"}]
  }'
```

### Step 4: Attach to Product
```bash
curl -X PUT https://api.gumroad.com/v2/products/PRODUCT_ID \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"files": [{"url": "https://cdn.gumroad.com/file.zip"}]}'
```

## FFmpeg Render Settings

The Colab worker applies the following FFmpeg transformations:

| Parameter | Value | Purpose |
|-----------|-------|---------|
| Crop | 1080x1920 | 9:16 aspect ratio for vertical video |
| Video Codec | libx264 | H.264 encoding |
| Audio Codec | aac | 128kbps AAC audio |
| Preset | medium | Balance speed/quality |
| CRF | 23 | Quality (lower = better) |
| Fast Start | +faststart | Web-optimized MP4 |

## Cost Model

| Resource | Free Tier Limit | Estimated Monthly Cost |
|----------|-----------------|------------------------|
| GitHub Actions | 2,000 min | $0 (within limit) |
| Google Colab | 12 hr/day | $0 (within limit) |
| Google Drive | 15 GB | $0 (within limit) |
| Gumroad | 10 products | $0 (within limit) |

## Monitoring

### Check Workflow Status
```bash
# List recent runs
gh run list --workflow render-to-gumroad.yml

# Watch specific run
gh run watch RUN_ID
```

### Check Render Queue
```bash
# Check database directly
sqlite3 src/clipforge/dev.db "SELECT * FROM render_jobs WHERE status IN ('QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED')"
```

## Troubleshooting

### Upload Fails
1. Verify `GUMROAD_ACCESS_TOKEN` has `edit_products` scope
2. Check file size doesn't exceed Gumroad limits
3. Verify product exists and URL/ID is correct

### Colab Worker Not Processing
1. Check `GOOGLE_SERVICE_ACCOUNT_KEY` is valid
2. Verify `GOOGLE_DRIVE_FOLDER_ID` exists
3. Confirm trigger file format is correct JSON

### File Not Appearing on Gumroad
1. Check for duplicate file hash (already exists)
2. Verify Step 4 completed successfully
3. Check file permissions on Drive

## Security Notes

- OAuth tokens never touch logs (passed via environment variables)
- Presigned S3 URLs don't require authentication
- Drive files use service account credentials
- No secrets stored in repository

## Next Steps

1. Set up Google Drive folder for render outputs
2. Configure Gumroad product with correct product ID
3. Test end-to-end pipeline with a sample video
4. Add monitoring alerts for failed jobs
5. Document any custom render settings for specific use cases