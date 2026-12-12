#!/usr/bin/env python3
"""
Download render output files from Google Drive.

This script downloads the completed render output from Google Drive
and prepares it for Gumroad upload.
"""

import argparse
import json
import os
import time

try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
except ImportError:
    import subprocess
    subprocess.run(['pip', 'install', 'google-api-python-client', 'google-auth'], check=True)
    from google.oauth2 import service_account
    from googleapiclient.discovery import build


def main():
    parser = argparse.ArgumentParser(
        description='Download render output from Google Drive'
    )
    parser.add_argument('--job-id', required=True,
                        help='Render job ID')
    parser.add_argument('--output-dir', default='./renders',
                        help='Output directory for downloaded files')
    parser.add_argument('--drive-folder', required=True,
                        help='Google Drive folder ID')
    args = parser.parse_args()

    creds_json = os.environ.get('GOOGLE_SERVICE_ACCOUNT_KEY')
    if not creds_json:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_KEY not set")

    creds = service_account.Credentials.from_service_account_info(
        json.loads(creds_json),
        scopes=['https://www.googleapis.com/auth/drive']
    )
    service = build('drive', 'v3', credentials=creds)

    import tempfile
    from pathlib import Path

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Find completion marker
    completion_marker = f"render-complete-{args.job_id}.json"

    results = service.files().list(
        q=f"name='{completion_marker}' and '{args.drive_folder}' in parents",
        fields='files(id, name, modifiedTime)'
    ).execute()

    files = results.get('files', [])
    if not files:
        print(f"No completion marker found for job {args.job_id}")
        return 1

    marker_id = files[0]['id']
    request = service.files().get_media(fileId=marker_id)

    with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as tmp:
        request.execute(tmp)
        tmp_path = tmp.name

    with open(tmp_path, 'r') as f:
        completion_data = json.load(f)

    os.unlink(tmp_path)

    if completion_data.get('status') != 'SUCCESS':
        print(f"Render failed: {completion_data.get('error_message', 'Unknown error')}")
        return 1

    # Download output files
    output_files = completion_data.get('output_files', [])

    for i, output_url in enumerate(output_files):
        if output_url.startswith('http'):
            # It's a webViewLink, need to get the file
            file_id = output_url.split('/')[-2].split('?')[0] if 'id=' in output_url else None

            if file_id:
                output_name = f"{args.job_id}.zip"
                output_path = output_dir / output_name

                print(f"Downloading {output_url} to {output_path}")

                request = service.files().get_media(fileId=file_id)
                with open(output_path, 'wb') as f:
                    request.execute(f)

                print(f"Downloaded: {output_path}")
        else:
            print(f"Already local: {output_url}")

    print(f"\nOutput files downloaded to {output_dir}")
    return 0


if __name__ == '__main__':
    exit(main())