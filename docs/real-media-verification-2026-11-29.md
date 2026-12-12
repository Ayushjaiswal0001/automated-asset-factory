# Real-media verification — 29 November 2026

## Rights and source selection

The earlier NASA results and rights record are preserved in [the 28 November report](real-media-verification-2026-11-28.md); its source remains PENDING for promotional/campaign use.

Two Pexels interview/podcast videos were checked and found to contain no audio stream, so they were excluded from speech transcription. The [USGS “Working with the USGS MD-DE-DC Water Science Center” item](https://www.usgs.gov/media/videos/working-usgs-md-de-dc-water-science-center) is 3:49 and is marked Public Domain on its item page. The page credits Natalie Bates (contractor for USGS) and Lonnie Lanham (USGS).

A 20.05-second excerpt was made locally from that video for private pipeline QA. The source excerpt is 1920×1080 H.264 with audio; SHA-256 is 710870ff8eaa329b509d0e2d3970f33071b161196cf039dbb03aeed9ca8fd947. ClipForge ingested it with rights PENDING and publishing_ready=false. The USGS copyright label does not by itself establish publicity/model releases, endorsement rights, or campaign-specific clearance. No output was posted or submitted.

## M3–M4 measurements

- Ingested duration: 20.05 seconds; video 1920×1080, H.264; audio present.
- faster-whisper small, CPU INT8, four threads: English, 9 segments and 42 word timings. No reference transcript was available for WER measurement.
- FFmpeg scene detection: 4 intervals — 0.000–4.972, 4.972–9.276, 9.276–13.046, and 13.046–20.053 seconds.
- The clip generator produced these candidates; READY is a heuristic score only:

| Candidate | Source interval | Duration | Score | Visual review |
|---|---:|---:|---:|---|
| 9b00b402-1d53-4e5f-8536-4f18396366b5 | 4.69–8.97 s | 4.28 s | 70.5 | Rendered; visible speaker handoff; rejected as a representative edit |
| fb6b126f-cde3-414c-9798-b772268672c9 | 13.09–19.99 s | 6.90 s | 69.75 | Rendered; source changes to an end card; rejected as a representative edit |
| 57e0ec91-1d2c-4c60-b704-5d8e909dabde | 13.09–17.41 s | 4.33 s | 70.5 | Selected for crop and subtitle QA |

## M5 render checks

The selected output is in ignored local data at .data/pexels_qa/media/renders/57e0ec91-1d2c-4c60-b704-5d8e909dabde.mp4.

- FFmpeg/ffprobe validation: valid; 1080×1920; 30 FPS; H.264 video and AAC audio; 4.333 seconds; 2,966,507 bytes.
- Video starts at 0.000 s for 4.333 s; audio starts at 0.000 s for 4.320 s (0.013-second duration difference).
- Mean volume: -19.1 dBFS; detected black-frame duration: 0.
- Frames at 1.0 and 3.5 seconds were visually reviewed. The subject remained in frame, captions stayed in the lower safe area, and text matched the source transcript at those checks. The clip crop is centered but retains visible USGS branding from the source.
- ClipForge reported validated=true and publishing_ready=false because the source rights record remains PENDING.

The 4.28-second exploratory render had 0.267 seconds of detected black frames. The 6.90-second exploratory render had no detected black frames but included the source end card. All three were pipeline outputs; only the 4.33-second one was selected for this visual QA. These samples are short and not cleared for campaign use. No independent human transcription or editorial review was performed.

No NASA records or earlier measurements were changed.

## Authorized Blender Foundation source: Sintel

The Blender Foundation's [Durian sharing page](https://durian.blender.org/sharing/) states that Sintel is licensed under CC BY 3.0 and allows commercial reuse with proper attribution. For an excerpt, it specifies `© copyright Blender Foundation | durian.blender.org`. Blender excludes its site logos, trademarks, and material that was not made by the Durian project. The [official download page](https://durian.blender.org/download/) links the source-hosted 1024×436 H.264/AAC mirror used for this QA run. No identifiable real people appear in this animated film.

The full 888.064-second source is stored only under ignored `.data/real_media_qa/` and has SHA-256 `1dc6f2ca9762dfcc7d1b1843129a3e4f351d1fe935dea2241c7b359c11ebc1d8` (129,241,752 bytes). A separate local QA database and media root were used. The source record is `AUTHORIZED` for the copyright permission granted by CC BY 3.0; its evidence names the required attribution and exclusions. That source-level flag does not establish campaign-specific terms, account eligibility, or approval to post. An attribution sidecar accompanies every retained test clip, and no clip was published or submitted.

### M3–M4 measurements

- Ingested source: 1024×436 H.264 video, six-channel 48 kHz AAC audio, 888.064 seconds, 129,241,752 bytes; SHA-256 matches the downloaded file.
- faster-whisper small, CPU INT8, four threads: English, 11 transcript segments and 60 word timestamps. The film contains long stretches without dialogue; the transcript is sparse.
- FFmpeg scene detection at threshold 0.35 found 90 intervals. Silence detection found 130 intervals totaling 193.101 seconds.
- Default 15–60-second candidate generation produced no clips. A QA-only 2–15-second window produced five heuristic `READY` candidates; `READY` is not editorial or campaign approval.

### M5 retained outputs

All three retained outputs validate as 1080×1920, 30 FPS H.264/AAC with burned-in captions. Their audio and video streams start together; their duration difference is 0.013333 seconds. All passed black-frame validation with zero detected black frames. The listed SHA-256 values were rechecked against the stored files and database records.

| Candidate | Source interval | Duration | Score | Bytes | Mean volume | SHA-256 |
|---|---:|---:|---:|---:|---:|---|
| `71ba66de-c0df-49b1-884f-43c908f97599` | 117.68–122.86 s | 5.180 s | 68.55 | 1,720,047 | -23.8 dBFS | `948f5a08844573a47a4c10704d8225f90db3dcce2cf2f6148d497193e32e27d7` |
| `965646ea-0c98-478b-a4cd-93303d812030` | 127.34–131.22 s | 3.880 s | 68.05 | 823,182 | -24.1 dBFS | `7b530487c12f85e16c7985b9375b870999dc178e87a2a38d0a0dd5e3c3b57cf4` |
| `b829e5f2-c495-426e-ac0b-c4be548e7ac5` | 207.98–211.70 s | 3.733 s | 69.30 | 1,072,092 | -22.8 dBFS | `dd560cdec823e74cc9486d6853111fd9118004dd58014a01f71884c486178fe8` |

Frames were visually checked at sampled caption times. The burned-in text matched the stored transcript at those samples and stayed in the lower caption area. The 117.68-second excerpt is an extreme face close-up; the 127.34-second shot leaves the character small and to the right; the 207.98-second excerpt keeps the character and dragon in frame and is the strongest crop of the three. This exposes the current static center-crop limitation on wide 2.35:1 footage. These are pipeline QA outputs, not editorially approved campaign assets. The attribution sidecar must accompany any later reuse in a manner that meets CC BY 3.0 attribution requirements.

One 11.64-second alternative was correctly rejected because validation detected more than one second of black video. A separate technically valid alternative was removed after visual review found the speaker mostly outside the center crop. These checks remain in the isolated QA database; neither was retained as an output.

The pre-existing NASA and USGS records remain `PENDING`; this new Blender source did not change their rights status or measurements.
