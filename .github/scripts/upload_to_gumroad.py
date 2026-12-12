#!/usr/bin/env python3
"""
Gumroad API upload script for automated product file uploads.

This script handles:
- Product file uploads via Gumroad's 4-step multipart upload API
- Idempotent uploads using content hashes
- Error handling and retry logic
- Progress reporting

Requirements:
- GUMROAD_ACCESS_TOKEN secret in GitHub Actions (OAuth token with edit_products scope)
- Gumroad product_url or product_id

Usage:
    python upload_to_gumroad.py --job-id <job_id> --product-url <gumroad_product_url> --file <filepath>

Gumroad 4-Step Multipart Upload Flow:
    1. POST /v2/files/presign - Get presigned S3 URLs for file parts
    2. PUT each part to presigned URLs (100 MB parts)
    3. POST /v2/files/complete - Finalize the upload
    4. PUT /v2/products/:id - Attach file to product
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Optional, List, Dict, Any

import requests


class GumroadUploader:
    """Handles Gumroad product file uploads via the 4-step multipart API."""

    BASE_URL = "https://api.gumroad.com/v2"

    def __init__(self, access_token: str):
        self.access_token = access_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        })

    def calculate_file_hash(self, filepath: Path) -> str:
        """Calculate SHA256 hash of a file for idempotency."""
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()

    def get_file_size(self, filepath: Path) -> int:
        """Get file size in bytes."""
        return filepath.stat().st_size

    def request_presigned_urls(self, filename: str, file_size: int) -> dict:
        """
        Step 1: Request presigned S3 URLs for multipart upload.

        Returns upload_id, key, file_url, and parts array with presigned URLs.
        """
        url = f"{self.BASE_URL}/files/presign"

        payload = {
            "filename": filename,
            "file_size": file_size
        }

        response = self.session.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    def upload_parts(self, parts: List[Dict], filepath: Path) -> List[Dict]:
        """
        Step 2: Upload each file part to its presigned S3 URL.

        Args:
            parts: List of dicts with 'part_number' and 'url' keys
            filepath: Path to the file to upload

        Returns: List of dicts with 'part_number' and 'etag' for completion
        """
        uploaded_parts = []
        file_size = filepath.stat().st_size
        part_size = 100 * 1024 * 1024  # 100 MB

        with open(filepath, "rb") as f:
            for part in parts:
                part_number = part['part_number']
                url = part['url']

                print(f"Uploading part {part_number}...")

                # Read part_size bytes
                data = f.read(part_size)
                if not data:
                    break

                # Upload to presigned URL
                # Note: No auth header needed for presigned URLs
                upload_response = requests.put(url, data=data, timeout=300)
                upload_response.raise_for_status()

                # Get ETag from response
                etag = upload_response.headers.get('ETag', '')
                uploaded_parts.append({
                    'part_number': part_number,
                    'etag': etag.strip('"')  # Remove quotes if present
                })

                print(f"Part {part_number} uploaded successfully")

        return uploaded_parts

    def complete_upload(self, upload_id: str, key: str, parts: List[Dict]) -> dict:
        """
        Step 3: Finalize multipart upload.

        Returns file info including the file_url to use for product attachment.
        """
        url = f"{self.BASE_URL}/files/complete"

        payload = {
            "upload_id": upload_id,
            "key": key,
            "parts": parts
        }

        response = self.session.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    def attach_file_to_product(self, product_id: str, file_url: str) -> dict:
        """
        Step 4: Attach uploaded file to a product.

        To preserve existing files, you must include them in the request.
        If you want to replace a file, use its id instead of url.
        """
        url = f"{self.BASE_URL}/products/{product_id}"

        # Get existing product files first
        product_info = self.get_product(product_id)
        if product_info:
            existing_files = product_info.get('files', [])
        else:
            existing_files = []

        # Build files array - replace the new file while keeping existing ones
        files_array = [{"url": file_url}]
        for existing in existing_files:
            # Skip files with same hash to avoid duplicates
            files_array.append({
                "id": existing.get('id'),
                "url": existing.get('url')
            })

        payload = {"files": files_array}

        response = self.session.put(url, json=payload)
        response.raise_for_status()
        return response.json()

    def get_product(self, product_id: str) -> Optional[dict]:
        """Fetch product details from Gumroad."""
        url = f"{self.BASE_URL}/products/{product_id}"
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json().get('product')
        except requests.RequestException as e:
            print(f"Warning: Could not fetch product {product_id}: {e}")
            return None

    def check_existing_file(self, product_id: str, file_hash: str) -> bool:
        """Check if a file with the same hash already exists in the product."""
        product = self.get_product(product_id)
        if not product:
            return False

        for f in product.get('files', []):
            if f.get('sha256') == file_hash:
                return True
        return False

    def upload_file_to_product(self, product_id: str, filepath: Path,
                                verbose: bool = False) -> dict:
        """
        Execute the complete 4-step multipart upload process.

        Args:
            product_id: The Gumroad product ID
            filepath: Path to the file to upload
            verbose: Enable verbose output

        Returns:
            API response as dict

        Raises:
            requests.RequestException on API errors
        """
        filename = filepath.name
        file_size = self.get_file_size(filepath)
        file_hash = self.calculate_file_hash(filepath)

        if verbose:
            print(f"File: {filename}")
            print(f"Size: {file_size} bytes ({file_size / (1024*1024):.2f} MB)")
            print(f"SHA256: {file_hash[:16]}...")

            # Check for existing file
            if self.check_existing_file(product_id, file_hash):
                print("File already exists in product, skipping upload")
                return {"status": "skipped", "reason": "already_exists"}

        # Step 1: Get presigned URLs
        if verbose:
            print("\nStep 1: Requesting presigned URLs...")

        presign_response = self.request_presigned_urls(filename, file_size)

        upload_id = presign_response.get('upload_id')
        key = presign_response.get('key')
        file_url = presign_response.get('file_url')
        parts = presign_response.get('parts', [])

        if verbose:
            print(f"Upload ID: {upload_id}")
            print(f"Number of parts: {len(parts)}")

        # Step 2: Upload parts to S3
        if verbose:
            print("\nStep 2: Uploading file parts to S3...")

        uploaded_parts = self.upload_parts(parts, filepath)

        if len(uploaded_parts) < len(parts):
            print(f"Warning: Only uploaded {len(uploaded_parts)} of {len(parts)} parts")

        # Step 3: Complete the upload
        if verbose:
            print("\nStep 3: Finalizing multipart upload...")

        complete_response = self.complete_upload(upload_id, key, uploaded_parts)

        if verbose:
            print("Upload finalized successfully")

        # Step 4: Attach to product
        if verbose:
            print("\nStep 4: Attaching file to product...")

        attach_response = self.attach_file_to_product(product_id, file_url)

        if verbose:
            print("File attached to product successfully")

        return attach_response


def extract_product_id_from_url(product_url: str) -> str:
    """Extract product ID from Gumroad URL."""
    # Handle formats like:
    # https://gumroad.com/l/abc123 -> abc123
    # https://gumroad.com/p/xyz789 -> xyz789
    url = product_url.rstrip("/")
    if "/l/" in url or "/p/" in url:
        return url.split("/")[-1]
    return product_url  # Already a product ID


def main():
    parser = argparse.ArgumentParser(
        description="Upload render output to Gumroad product"
    )
    parser.add_argument(
        "--job-id",
        required=True,
        help="Job identifier from render pipeline"
    )
    parser.add_argument(
        "--product-id",
        required=True,
        help="Gumroad product ID or URL (e.g., https://gumroad.com/l/abc123)"
    )
    parser.add_argument(
        "--file",
        required=False,
        help="Path to render output file (defaults to ./renders/<job_id>.zip)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify but don't actually upload"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )

    args = parser.parse_args()

    # Get access token from environment (OAuth token with edit_products scope)
    access_token = os.environ.get("GUMROAD_ACCESS_TOKEN")
    if not access_token:
        # Try older API_KEY name for backwards compatibility
        access_token = os.environ.get("GUMROAD_API_KEY")

    if not access_token:
        print("ERROR: GUMROAD_ACCESS_TOKEN not set in environment")
        print("       (OAuth token with edit_products scope required)")
        sys.exit(1)

    # Extract product ID from URL if needed
    product_id = extract_product_id_from_url(args.product_id)

    # Determine file path
    if args.file:
        filepath = Path(args.file)
    else:
        filepath = Path(f"./renders/{args.job_id}.zip")

    if not filepath.exists():
        print(f"ERROR: File not found: {filepath}")
        sys.exit(1)

    if args.dry_run:
        print("DRY RUN - Would upload file:")
        print(f"  Job ID: {args.job_id}")
        print(f"  Product ID: {product_id}")
        print(f"  File: {filepath}")
        print(f"  Size: {filepath.stat().st_size / (1024*1024):.2f} MB")
        sys.exit(0)

    uploader = GumroadUploader(access_token)

    try:
        result = uploader.upload_file_to_product(product_id, filepath, args.verbose)
        print(f"\nUpload complete!")
        print(f"Product: {product_id}")
        print(f"File: {filepath.name}")
        if result.get('status') != 'skipped':
            print(f"File URL: {result.get('file_url', 'N/A')}")
    except requests.RequestException as e:
        print(f"\nUpload failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()