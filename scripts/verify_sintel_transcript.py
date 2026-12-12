"""Read-only remote acceptance check for the one hosted Sintel transcription."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from typing import Any

from clipforge.config import Settings
from clipforge.db import Database

JOB_ID = "5b9f7299-3f2f-46f1-8888-6e61e67f43c6"
SOURCE_ID = "775a9084-7743-43de-bace-55db9e45feb0"
SOURCE_SHA256 = "1dc6f2ca9762dfcc7d1b1843129a3e4f351d1fe935dea2241c7b359c11ebc1d8"
MODEL_NAME = "faster-whisper:small:cpu-int8"
REQUIRED_CREDIT = "© copyright Blender Foundation | durian.blender.org"
REQUIRED_EVIDENCE = ("CC BY 3.0", REQUIRED_CREDIT, "exclude Blender/Durian logos")


def _text(value: Any) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return str(value)


def read_remote_transcript(*, print_segments: bool) -> dict[str, str | int]:
    settings = Settings.from_env()
    if not settings.uses_remote_database:
        raise RuntimeError("remote Turso configuration is required")

    database = Database(settings)
    connection = database.connect()
    try:
        job = connection.execute(
            "SELECT id, job_type, entity_id, status, attempts, max_attempts, completed_at "
            "FROM jobs WHERE id = ?",
            (JOB_ID,),
        ).fetchone()
        if job is None:
            raise ValueError("target job is absent")
        if job[0] != JOB_ID or job[1] != "transcribe" or job[2] != SOURCE_ID:
            raise ValueError("target job does not match the expected source")
        if job[3] != "SUCCEEDED":
            raise ValueError("target job is not SUCCEEDED")

        source = connection.execute(
            "SELECT sha256, authorization_status, authorization_evidence, source_kind "
            "FROM ingested_sources WHERE id = ?",
            (SOURCE_ID,),
        ).fetchone()
        if source is None:
            raise ValueError("target source is absent")
        evidence = _text(source[2] or "")
        if (
            source[0] != SOURCE_SHA256
            or source[1] != "AUTHORIZED"
            or source[3] != "AUTHORIZED_URL"
            or any(item not in evidence for item in REQUIRED_EVIDENCE)
        ):
            raise ValueError("source attribution or authorization metadata did not match")

        transcript_rows = connection.execute(
            "SELECT id, source_id, language, model_name, status, segments_json "
            "FROM transcripts WHERE source_id = ? AND model_name = ?",
            (SOURCE_ID, MODEL_NAME),
        ).fetchall()
        if len(transcript_rows) != 1:
            raise ValueError("expected exactly one transcript row for the source and model")
        transcript = transcript_rows[0]
        raw_segments, segments, digest = _validate_transcript_row(transcript)
        expected_digest = os.environ.get("EXPECTED_TRANSCRIPT_SHA256")
        if expected_digest and digest != expected_digest:
            raise ValueError("separate-job transcript digest did not match")

        result: dict[str, str | int] = {
            "transcript_id": _text(transcript[0]),
            "transcript_status": _text(transcript[4]),
            "transcript_sha256": digest,
            "segment_count": len(segments),
            "job_status": _text(job[3]),
            "attempts": int(job[4]),
            "max_attempts": int(job[5]),
        }
        print(f"job_id={JOB_ID}; status={job[3]}; attempts={job[4]}/{job[5]}")
        print(f"source_id={SOURCE_ID}; authorization=AUTHORIZED; source_kind=AUTHORIZED_URL")
        print(f"source_sha256={source[0]}; attribution_evidence=verified")
        print(f"required_credit={REQUIRED_CREDIT}")
        print(
            f"transcript_id={transcript[0]}; model={transcript[3]}; "
            f"status={transcript[4]}; language={transcript[2] or 'unknown'}; "
            f"segments={len(segments)}; segments_sha256={digest}"
        )
        if expected_digest:
            print("separate_job_refetch=verified; transcript_content_hash_matches=true")
        if print_segments:
            for index, segment in enumerate(segments, start=1):
                print(
                    f"segment[{index:03d}] {float(segment['start']):.3f}-"
                    f"{float(segment['end']):.3f} "
                    f"{json.dumps(segment['text'], ensure_ascii=False)}"
                )

        output_path = os.environ.get("GITHUB_OUTPUT")
        if output_path:
            with open(output_path, "a", encoding="utf-8") as output:
                for key, value in result.items():
                    output.write(f"{key}={value}\n")
        return result
    finally:
        connection.close()


def _validate_transcript_row(
    transcript: Any,
) -> tuple[str, list[dict[str, Any]], str]:
    """Validate persisted transcript identity, completion, content, and timestamps."""
    if _text(transcript[1]) != SOURCE_ID:
        raise ValueError("transcript is associated with a different source")
    if _text(transcript[4]) != "COMPLETE":
        raise ValueError("stored transcript is not COMPLETE")

    raw_segments = _text(transcript[5])
    segments = json.loads(raw_segments)
    if not isinstance(segments, list) or not segments:
        raise ValueError("stored transcript segments must be a non-empty JSON array")

    previous_start = -1.0
    for segment in segments:
        if not isinstance(segment, dict):
            raise ValueError("stored transcript contains a malformed segment")
        try:
            start = float(segment["start"])
            end = float(segment["end"])
            text = segment["text"]
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("stored transcript contains a malformed segment") from error
        if (
            not math.isfinite(start)
            or not math.isfinite(end)
            or start < 0
            or end <= start
            or start < previous_start
            or not isinstance(text, str)
            or not text.strip()
        ):
            raise ValueError("stored transcript contains an invalid segment")
        previous_start = start

    digest = hashlib.sha256(raw_segments.encode("utf-8")).hexdigest()
    return raw_segments, segments, digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print-segments", action="store_true")
    args = parser.parse_args()
    try:
        read_remote_transcript(print_segments=args.print_segments)
    except Exception as error:
        print(f"readback=FAILED; error_type={type(error).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
