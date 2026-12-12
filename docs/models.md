# Models and media processing

## Speech recognition

The optional processing extra installs faster-whisper. Default transcription uses model small, CPU device, INT8 compute, four CPU threads, word timestamps, VAD filtering, and beam size 5. Audio is extracted as mono 16 kHz PCM using FFmpeg and timestamped transcript segments/words are saved in the database.

PyAV is constrained to >=11,<19 because the current released faster-whisper audio decoder passes metadata_errors to av.open, a keyword removed in PyAV 19. A regression test decodes the synthetic pipeline media with the installed faster-whisper/PyAV stack.

## Verified smoke run

A 12-second sample containing locally generated Windows TTS and a generated color-card video was ingested with a local rights evidence note. Systran/faster-whisper-small ran on CPU INT8 and produced three English transcript segments with word timestamps. No user or copyrighted media was used. The model is open source and was cached locally; the test did not call a paid inference API.

## Scene and clip analysis

FFmpeg detects scene boundaries and silence. Clip candidate generation aligns windows to transcript segments and calculates an explainable heuristic from lexical hook/curiosity/emotion counts, token diversity, sentence boundaries, duration, source resolution and audio presence. Score weights are 25/25/20/15/10/5 for hook, content interest, context completeness, emotional curiosity, ending and technical quality.

Topic segmentation is a token-overlap heuristic. Speaker segmentation is stored as UNKNOWN. There is no semantic model for factual context, safety, face tracking, sentiment, or speaker identity. Human review remains required.

## Rendering

FFmpeg creates a center-cropped 9:16 H.264/AAC MP4, 30 FPS, yuv420p, burn-in subtitles and a thumbnail. ffprobe checks metadata and the code analyzes audio/black-frame indicators. The crop is centered; it is not face-aware. Synthetic integration tests have rendered and validated files. There is no remote media store.
