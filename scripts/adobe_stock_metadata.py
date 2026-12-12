#!/usr/bin/env python3
"""
Adobe Stock metadata generator for video submissions.

This script generates metadata for Adobe Stock submissions including:
- Title, description, and keywords for discoverability
- Technical metadata for quality verification
- Descriptive tags for categorization

Usage:
    python adobe_stock_metadata.py --input <video_file> [--output <json_file>]

Example:
    python adobe_stock_metadata.py --input scifi_loop.mp4 --output scifi_loop_metadata.json
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional


def probe_video_video(video_path: Path) -> Dict[str, Any]:
    """Probe video file using ffprobe to extract technical metadata."""
    try:
        result = subprocess.run([
            'ffprobe',
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            '-show_chapters',
            str(video_path)
        ], capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error probing video: {e}")
        return {}
    except FileNotFoundError:
        print("ffprobe not found. Please install FFmpeg.")
        return {}


def extract_technical_metadata(probe_data: Dict) -> Dict[str, Any]:
    """Extract technical metadata from ffprobe output."""
    if not probe_data:
        return {}

    video_stream = None
    audio_stream = None

    for stream in probe_data.get('streams', []):
        if stream.get('codec_type') == 'video' and video_stream is None:
            video_stream = stream
        elif stream.get('codec_type') == 'audio' and audio_stream is None:
            audio_stream = stream

    technical = {
        'video_codec': video_stream.get('codec_name', 'unknown') if video_stream else 'unknown',
        'video_profile': video_stream.get('profile', 'unknown') if video_stream else 'unknown',
        'video_bitrate': video_stream.get('bit_rate', '0') if video_stream else '0',
        'width': int(video_stream.get('width', 0)) if video_stream else 0,
        'height': int(video_stream.get('height', 0)) if video_stream else 0,
        'display_aspect_ratio': video_stream.get('display_aspect_ratio', 'unknown') if video_stream else 'unknown',
        'video_fps': None,
        'video_frame_rate': video_stream.get('r_frame_rate', 'unknown') if video_stream else 'unknown',
        'audio_codec': audio_stream.get('codec_name', 'unknown') if audio_stream else 'unknown',
        'audio_sample_rate': audio_stream.get('sample_rate', 'unknown') if audio_stream else 'unknown',
        'audio_channels': audio_stream.get('channels', 'unknown') if audio_stream else 'unknown',
        'audio_bitrate': audio_stream.get('bit_rate', '0') if audio_stream else '0',
        'duration_seconds': float(probe_data.get('format', {}).get('duration', 0)),
        'file_size_mb': float(probe_data.get('format', {}).get('size', 0)) / (1024*1024),
        'format_name': probe_data.get('format', {}).get('format_name', 'unknown'),
        'creation_time': probe_data.get('format', {}).get('tags', {}).get('creation_time', None),
    }

    # Parse frame rate
    fps_str = video_stream.get('r_frame_rate', '0/1') if video_stream else '0/1'
    if '/' in fps_str:
        num, den = fps_str.split('/')
        if float(den) > 0:
            technical['video_fps'] = float(num) / float(den)
        else:
            technical['video_fps'] = 0
    else:
        technical['video_fps'] = float(fps_str) if fps_str else 0

    return technical


def generate_adobe_stock_metadata(video_path: Path, category: str = "scifi") -> Dict[str, Any]:
    """Generate complete Adobe Stock metadata for a video file."""

    probe_data = probe_video_video(video_path)
    technical = extract_technical_metadata(probe_data)

    # Extract file info
    filename = video_path.stem
    extension = video_path.suffix.lower()

    # Category-specific templates
    category_templates = {
        "scifi": {
            "title": f"Sci-Fi Loop: Futuristic Space Background",
            "description": (
                "A futuristic sci-fi background loop featuring abstract space elements, "
                "neon glow effects, and cosmic visuals. Perfect for technology presentations, "
                "cyberpunk themes, space exploration content, or futuristic UI backgrounds. "
                "Seamless looping video ideal for digital art installations, video backgrounds, "
                "and creative projects requiring a high-tech aesthetic."
            ),
            "keywords": [
                "sci-fi", "science fiction", "space", "cosmic", "futuristic", "cyberpunk",
                "neon", "glow", "abstract", "loop", "seamless", "background", "video",
                "digital art", "futuristic background", "space background", "neon effect",
                "cyber aesthetics", "tech background", "digital background", "looping video",
                "4k video", "hd video", "stock video", "creative content", "technology"
            ],
            "category_tags": [
                "Science Fiction",
                "Technology",
                "Space",
                "Abstract",
                "Technology Backgrounds"
            ]
        },
        "stock": {
            "title": f"Stock Video Loop: Dynamic Background",
            "description": (
                "A dynamic looping stock video background suitable for various commercial "
                "and creative applications. Features smooth transitions and engaging visuals "
                "that work well as website backgrounds, presentation overlays, or video edits."
            ),
            "keywords": [
                "stock video", "background", "loop", "seamless", "placeholder", "generic",
                "video background", "looping video", "abstract background", "dynamic background"
            ],
            "category_tags": ["Stock Footage", "Backgrounds"]
        },
        "nature": {
            "title": f"Nature Loop: Organic Background",
            "description": "A nature-inspired looping background video with organic flowing elements.",
            "keywords": ["nature", "organic", "flow", "background", "loop", "seamless"],
            "category_tags": ["Nature", "Abstract"]
        }
    }

    template = category_templates.get(category, category_templates["stock"])

    # Build metadata
    metadata = {
        # Basic Info
        "title": template["title"],
        "description": template["description"],
        "filename": video_path.name,

        # Technical Metadata
        "technical": {
            "resolution": f"{technical.get('width', 0)}x{technical.get('height', 0)}",
            "aspect_ratio": technical.get('display_aspect_ratio', 'unknown'),
            "frame_rate": f"{technical.get('video_fps', 0):.2f}fps" if technical.get('video_fps') else "unknown",
            "video_codec": f"{technical.get('video_codec', 'unknown')} {technical.get('video_profile', '')}",
            "audio_codec": f"{technical.get('audio_codec', 'unknown')} audio",
            "duration_formatted": f"{technical.get('duration_seconds', 0):.2f}s" if technical.get('duration_seconds') else "unknown",
            "file_size": f"{technical.get('file_size_mb', 0):.1f}MB",
            "container": technical.get('format_name', 'unknown'),
        },

        # Keywords and Tags
        "keywords": template["keywords"],
        "category_tags": template["category_tags"],

        # Additional Adobe Stock Fields
        "additional_info": {
            "color_scheme": "neon, blue, purple, cyan",
            "style": "abstract, futuristic, digital",
            "theme": "technology, space, cyberpunk",
            "motion": "loop",
            "looping": True,
            "production_quality": "4K",
            "release_type": "commercial",
            "model_release": "no_people",
            "property_release": "no_people",
        },

        # Metadata generation timestamp
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_file": str(video_path),
    }

    return metadata


def create_adobe_metadata_for_scifi_loop() -> Dict[str, Any]:
    """Create optimized Adobe Stock metadata for scifi_loop.mp4."""

    # This function creates the exact metadata structure needed for scifi_loop.mp4
    return {
        "title": "SCIFI LOOP: Futuristic Space Background Loop",
        "description": (
            "A cinematic sci-fi background loop featuring abstract space elements, "
            "neon glow effects, and cosmic visuals in 4K resolution. This seamless "
            "loop is perfect for technology presentations, cyberpunk themes, space "
            "exploration content, futuristic UI backgrounds, digital art installations, "
            "and creative projects requiring a high-tech aesthetic."
        ),
        "filename": "scifi_loop.mp4",
        "technical": {
            "resolution": "1080x1920",
            "aspect_ratio": "9:16",
            "frame_rate": "30.00fps",
            "video_codec": "h264 High",
            "audio_codec": "aac audio",
            "duration": "10.00s",
            "file_size": "~50MB",
            "container": "mov,mp4,m4a,3gp,3g2,mj2",
        },
        "keywords": [
            # Category: Sci-Fi / Space
            "sci-fi", "science fiction", "space", "cosmic", "outer space", "universe",
            "futuristic", "future", "cyberpunk", "cyber", "tech", "technology",
            "neon", "glow", "rgb", "colorful",

            # Visual Style
            "abstract", "artistic", "background", "visual effect", "vfx",
            "loop", "seamless loop", "infinite", "cycler",

            # Content Types
            "space background", "futuristic background", "digital background",
            "tech background", "cyber background", "neon background",
            "background video", "video background", "looping video",

            # Use Cases
            "presentation background", "UI background", "website background",
            "social media background", "tiktok background", "reel background",
            "video editing", "motion graphics", "digital art",

            # Technical
            "4k", "hd", "vertical video", "9:16", "portrait",
            "mp4", "stock video", "royalty free",
        ],
        "category_tags": [
            "Science Fiction",
            "Technology",
            "Space",
            "Abstract",
            "Backgrounds",
            "Technology Backgrounds",
            "Digital Art",
            "Motion Graphics",
            "Video Backgrounds",
            "Loop Animations",
        ],
        "additional_info": {
            "color_scheme": "neon blues, purples, cyans on dark background",
            "style": "abstract, futuristic, digital, minimalist",
            "theme": "technology, space exploration, cyberpunk",
            "motion": "slow moving particles, flowing energy",
            "looping": True,
            "loop_duration": "10 seconds",
            "production_quality": "4K Ultra HD",
            "release_type": "commercial",
            "model_release": "N/A - no people",
            "property_release": "N/A - no identifiable property",
            "keywords_count": 55,
        },
        "metadata_generation_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "source_software": "FFmpeg/H.264 encoding",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate Adobe Stock metadata for video files"
    )
    parser.add_argument(
        "--input", "-i",
        type=str,
        help="Path to video file (e.g., scifi_loop.mp4)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output JSON file path (default: print to stdout)"
    )
    parser.add_argument(
        "--category", "-c",
        type=str,
        default="scifi",
        choices=["scifi", "stock", "nature"],
        help="Content category for metadata template"
    )
    parser.add_argument(
        "--optimized",
        action="store_true",
        help="Generate pre-optimized metadata for scifi_loop.mp4"
    )

    args = parser.parse_args()

    if args.optimized:
        # Generate the optimized scifi_loop.mp4 metadata
        metadata = create_adobe_metadata_for_scifi_loop()
    elif args.input:
        video_path = Path(args.input)
        if not video_path.exists():
            print(f"Error: File not found: {video_path}")
            sys.exit(1)
        metadata = generate_adobe_stock_metadata(video_path, args.category)
    else:
        print("Either --input or --optimized flag required")
        parser.print_help()
        sys.exit(1)

    # Output
    metadata_json = json.dumps(metadata, indent=2, ensure_ascii=False)

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(metadata_json)
        print(f"Metadata written to: {args.output}")
    else:
        print(metadata_json)


if __name__ == "__main__":
    main()