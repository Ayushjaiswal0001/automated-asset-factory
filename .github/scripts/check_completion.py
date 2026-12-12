#!/usr/bin/env python3
"""
Check Google Drive for render completion markers.

This script polls Google Drive for a completion marker file indicating
that a Colab render job has finished successfully or failed.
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
        description='Check Google Drive for render completion marker'
    )
    parser.add_argument('--job-id', required=True,
                        help='Render job ID to check')
    parser.add_argument('--drive-folder', required=True,
                        help='Google Drive folder ID for triggers/completions')
    parser.add_argument('--timeout', type=int, default=2700,
                        help='Maximum seconds to wait (default 45 min)')
    args = parser.parse_args()

    creds_json = os.environ.get('GOOGLE_SERVICE_ACCOUNT_KEY')
    if not creds_json:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_KEY not set")

    creds = service_account.Credentials.from_service_account_info(
        json.loads(creds_json),
        scopes=['https://www.googleapis.com/auth/drive']
    )
    service = build('drive', 'v3', credentials=creds)

    start_time = time.time()
    completion_marker = f"render-complete-{args.job_id}.json"

    while time.time() - start_time < args.timeout:
        results = service.files().list(
            q=f"name='{completion_marker}' and '{args.drive_folder}' in parents",
            fields='files(id, name, modifiedTime)'
        ).execute()

        files = results.get('files', [])
        if files:
            # Read the completion marker
            marker_id = files[0]['id']
            request = service.files().get_media(fileId=marker_id)

            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as tmp:
                request.execute(tmp)
                tmp_path = tmp.name

            with open(tmp_path, 'r') as f:
                completion_data = json.load(f)

            os.unlink(tmp_path)

            print(f"COMPLETE=true")
            print(f"STATUS={completion_data.get('status', 'UNKNOWN')}")

            if completion_data.get('status') == 'SUCCESS':
                print(f"OUTPUT_URL={completion_data.get('output_url', 'N/A')}")
                return 0
            else:
                print(f"ERROR={completion_data.get('error_message', 'Unknown error')}")
                return 1

        time.sleep(30)

    print(f"COMPLETE=false")
    print(f"TIMEOUT_REACHED=true")
    return 1


if __name__ == '__main__':
    exit(main())