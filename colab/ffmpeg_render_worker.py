#!/usr/bin/env python3
"""
Google Colab worker for FFmpeg-based video rendering.

This worker polls Google Drive for render trigger files, processes video
clipping/cropping/watermarking using FFmpeg, and uploads results back to Drive.

Designed for zero-cost operation using free GPU/TPU time in Colab.
"""

import argparse
import datetime
from datetime import timezone
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except ImportError:
    subprocess.run([
        'pip', 'install',
        'google-api-python-client',
        'google-auth-httplib2',
        'google-auth-oauthlib'
    ], check=True)
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload


class ColabRenderWorker:
    """Colab worker for FFmpeg-based video rendering."""

    def __init__(self, folder_id: str):
        self.folder_id = folder_id
        self.creds = self._get_credentials()
        self.service = build('drive', 'v3', credentials=self.creds)
        self.poll_interval = 60  # seconds

    def _get_credentials(self):
        creds_json = os.environ.get('GOOGLE_SERVICE_ACCOUNT_KEY')
        if not creds_json:
            raise ValueError("GOOGLE_SERVICE_ACCOUNT_KEY not set")
        return service_account.Credentials.from_service_account_info(
            json.loads(creds_json),
            scopes=['https://www.googleapis.com/auth/drive']
        )

    def poll_for_jobs(self):
        """Continuously poll Google Drive for render trigger files."""
        print("Starting FFmpeg render worker...")
        print(f"Monitoring Drive folder: {self.folder_id}")

        while True:
            try:
                jobs = self._find_trigger_files()
                for job in jobs:
                    print(f"\nFound job: {job['name']}")
                    self.process_job(job)
                    self._cleanup_job_files(job['id'])
            except Exception as e:
                print(f"Error polling for jobs: {e}")
                import traceback
                traceback.print_exc()
            time.sleep(self.poll_interval)

    def _find_trigger_files(self):
        """Find render trigger JSON files in the monitored folder."""
        query = (
            f"name contains 'render-trigger-' and "
            f"mimeType='application/json' and "
            f"'{self.folder_id}' in parents and "
            f"trashed=false"
        )
        results = self.service.files().list(
            q=query,
            fields='files(id, name, modifiedTime)',
            orderBy='modifiedTime asc'
        ).execute()
        return results.get('files', [])

    def process_job(self, trigger_file):
        """Process a single render job."""
        job_id = trigger_file['name'].replace('render-trigger-', '').replace('.json', '')
        print(f"Processing job: {job_id}")

        # Fetch trigger parameters
        request = self.service.files().get_media(fileId=trigger_file['id'])

        with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as tmp:
            request.execute(tmp)
            tmp_path = tmp.name

        with open(tmp_path, 'r') as f:
            params = json.load(f)
        os.unlink(tmp_path)

        print(f"Job params: {json.dumps(params, indent=2)}")

        # Run FFmpeg render
        output_dir = Path(f"/content/render_output/{job_id}")
        output_dir.mkdir(parents=True, exist_ok=True)

        success, output_files = self._run_ffmpeg_render(params, output_dir)

        if success:
            self._upload_completion_marker(job_id, output_files)
        else:
            self._upload_error_marker(job_id)

        return success

    def _run_ffmpeg_render(self, params: dict, output_dir: Path):
        """Run FFmpeg-based video processing."""
        candidate_id = params.get('candidate_id')

        # Download source media from Turso/R2 using clipforge CLI
        source_path = f"/tmp/source/{candidate_id}"
        os.makedirs(source_path, exist_ok=True)

        try:
            # Use clipforge CLI to retrieve the source
            result = subprocess.run(
                ['clipforge', 'assets', 'retrieve', candidate_id, '--output', source_path],
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode != 0:
                print(f"Failed to retrieve source: {result.stderr}")
                return False, []

            # Find the source file
            source_files = list(Path(source_path).glob('*.mp4'))
            if not source_files:
                print("No MP4 source file found")
                return False, []

            source_file = source_files[0]
            print(f"Source file: {source_file}")

        except subprocess.TimeoutExpired:
            print("Source retrieval timed out")
            return False, []
        except Exception as e:
            print(f"Error retrieving source: {e}")
            return False, []

        # Get render settings
        render_settings = params.get('render_settings', {})
        resolutions = render_settings.get('resolutions', ['1080x1920'])
        watermark = render_settings.get('watermark', None)
        subtitle = render_settings.get('subtitle', None)

        output_files = []

        for resolution in resolutions:
            width, height = map(int, resolution.lower().split('x'))
            output_file = output_dir / f"clipped_{resolution}.mp4"

            success = self._render_video(
                source_file=source_file,
                output_file=output_file,
                width=width,
                height=height,
                watermark=watermark,
                subtitle=subtitle,
                crop='center'
            )

            if success:
                output_files.append(str(output_file))

        # Create ZIP archive
        zip_path = self._create_output_zip(output_dir, job_id)
        if zip_path:
            output_files.append(zip_path)

        return True, output_files

    def _render_video(self, source_file: Path, output_file: Path,
                      width: int, height: int,
                      watermark: str = None,
                      subtitle: str = None,
                      crop: str = 'center') -> bool:
        """
        Render video with FFmpeg.

        Applies:
        - 9:16 aspect ratio crop
        - Optional watermark overlay
        - Optional subtitle burn-in
        - libx264 encoding with AAC audio
        """
        temp_output = output_file.with_suffix('.tmp.mp4')

        # Build FFmpeg command
        cmd = [
            'ffmpeg', '-y',
            '-i', str(source_file),
            '-vf', f'crop={width}:{height}',  # 9:16 crop
        ]

        # Add watermark if provided
        if watermark:
            overlay_pos = 'overlay=10:10'  # Top-left with 10px padding
            cmd[3] = f'crop={width}:{height}, overlay=10:10'

        # Add subtitle burn-in if provided
        if subtitle:
            sub_filter = f'subtitles={subtitle}'
            if watermark:
                cmd[3] = f'crop={width}:{height}, {sub_filter}, overlay=10:10'
            else:
                cmd[3] = f'crop={width}:{height}, {sub_filter}'

        # Output settings
        cmd.extend([
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',  # Quality
            '-c:a', 'aac',
            '-b:a', '128k',
            '-movflags', '+faststart',
            str(temp_output)
        ])

        print(f"Running FFmpeg: {' '.join(cmd[:5])}... {' '.join(cmd[5:-1])}...")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minute timeout
            )

            if result.returncode != 0:
                print(f"FFmpeg error: {result.stderr}")
                return False

            # Move to final location
            shutil.move(str(temp_output), str(output_file))
            print(f"Created: {output_file}")
            return True

        except subprocess.TimeoutExpired:
            print("FFmpeg timed out")
            return False
        except Exception as e:
            print(f"FFmpeg failed: {e}")
            return False

    def _create_output_zip(self, output_dir: Path, job_id: str) -> str:
        """Create ZIP archive of output files."""
        zip_path = output_dir.with_suffix('.zip')

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in output_dir.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(output_dir)
                    zipf.write(file_path, arcname)

        return str(zip_path)

    def _upload_completion_marker(self, job_id: str, output_files: list):
        """Upload completion marker to Google Drive."""
        completion_data = {
            'job_id': job_id,
            'status': 'SUCCESS',
            'completed_at': datetime.datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'output_files': [self._upload_file_to_drive(f, f"{job_id}_output.zip") for f in output_files],
            'worker_node': os.environ.get('COLAB_GPU', 'unknown')
        }

        marker_path = f'/tmp/completion-{job_id}.json'
        with open(marker_path, 'w') as f:
            json.dump(completion_data, f, indent=2)

        media = MediaFileUpload(marker_path, mimetype='application/json')
        self.service.files().create(
            media_body=media,
            body={'name': f'render-complete-{job_id}.json', 'parents': [self.folder_id]}
        ).execute()
        os.unlink(marker_path)

    def _upload_file_to_drive(self, file_path: str, destination_name: str) -> str:
        """Upload a file to Google Drive and make it publicly accessible."""
        file_metadata = {'name': destination_name, 'parents': [self.folder_id]}
        media = MediaFileUpload(file_path, mimetype='application/zip')
        uploaded = self.service.files().create(
            media_body=media, body=file_metadata, fields='id,webViewLink'
        ).execute()
        self.service.permissions().create(
            fileId=uploaded['id'], body={'role': 'reader', 'type': 'anyone'}
        ).execute()
        return uploaded.get('webViewLink', uploaded['id'])

    def _upload_error_marker(self, job_id: str):
        """Upload error marker to Google Drive."""
        error_data = {
            'job_id': job_id,
            'status': 'ERROR',
            'error_at': datetime.datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'error_message': 'Render process failed'
        }
        error_path = f'/tmp/error-{job_id}.json'
        with open(error_path, 'w') as f:
            json.dump(error_data, f, indent=2)
        media = MediaFileUpload(error_path, mimetype='application/json')
        self.service.files().create(
            media_body=media,
            body={'name': f'render-error-{job_id}.json', 'parents': [self.folder_id]}
        ).execute()
        os.unlink(error_path)

    def _cleanup_job_files(self, trigger_file_id: str):
        """Clean up processed trigger file."""
        try:
            self.service.files().delete(fileId=trigger_file_id).execute()
        except Exception as e:
            print(f"Warning: Could not delete trigger file: {e}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='FFmpeg Render Worker for Colab')
    parser.add_argument('--folder-id', required=False,
                        help='Google Drive folder ID (overrides env var)')
    args = parser.parse_args()

    folder_id = args.folder_id or os.environ.get('GOOGLE_DRIVE_FOLDER_ID')
    if not folder_id:
        raise ValueError("GOOGLE_DRIVE_FOLDER_ID not set")

    worker = ColabRenderWorker(folder_id)
    worker.poll_for_jobs()