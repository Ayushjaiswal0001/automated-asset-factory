# Real-media verification — 28 November 2026

## Scope and rights boundary

This was a local engineering check of the M3–M5 pipeline. It used NASA's documented Image and Video Library API (`search`, `asset`, `metadata`, and `captions`) and the public asset host. No rendered-page scraping, undocumented endpoints, Content Rewards access, Instagram access, campaign joining, submission, or publishing was used.

The source was NASA item `GSFC_20121001_GPM_m11102_Dalia`, **Faces of GPM: Dalia Kirschbaum**. NASA metadata describes an interview with a Goddard scientist and lists production contributors. The small `mobile` rendition was 320×180, 184.8 seconds, 8,040,879 bytes (SHA-256 `98a47b8768a6d9af591a0f2c986dbc5b3bfe763ddce11ddfbdc4925272cf5740`). The `medium` rendition was 1280×720, 184.733 seconds, 53,714,417 bytes (SHA-256 `a231f166da8793120d3f32a4ca0392e376553efd956ab203c8dc1f08af41b7b1`). NASA supplied a caption track through its documented captions endpoint.

NASA's media guidance says NASA material is generally not subject to U.S. copyright and may be used factually without implying endorsement, while third-party rights remain separate. It also warns that commercial use of media with an identifiable person may require that person's permission. The API metadata does not establish campaign-use rights or clear every contributor. ClipForge therefore recorded both ingested files as `PENDING`; neither is eligible for account publishing or campaign use. The files, transcripts, test databases, and renders are under ignored `.data/real_media_qa/` and are not committed.

Sources: [NASA Image and Video Library API documentation](https://api.nasa.gov/), [NASA Images and Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/).

## Measured pipeline results

- Ingestion verified local file checks, SHA-256, ffprobe metadata, audio presence, and rights-state persistence. The 320×180 and 1280×720 renditions remained separate source records; rights were not promoted from `PENDING`.
- CPU `faster-whisper-small` INT8 produced 32 English segments and 443 timestamped words from the 320×180 rendition. Against 478 normalized words from NASA's caption track, word edit distance was 83 and approximate WER was **17.4%**. This is one caption-based comparison, not an independent human accuracy evaluation.
- FFmpeg analysis found 26 scene intervals (25 cuts) and three silence intervals totaling 6.19 seconds on the mobile rendition.
- Candidate generation produced a 43.27-second candidate at 124.22–167.48 seconds. The existing heuristic marked it `READY` at score 63.0 on the mobile rendition and 65.25 when scene analysis was repeated on the medium rendition. `READY` is an internal technical gate, not editorial or rights approval.
- The 1280×720 source rendered to 1080×1920, 30 FPS H.264/AAC, 43.27 seconds, 17,150,346 bytes. FFmpeg/ffprobe validation passed. Frames at 5, 20, and 40 seconds were inspected for a landscape shot, a person outdoors, and an interview close-up; after the subtitle fix, the crop retained the subject in these sampled frames and captions appeared legibly in the lower area. This remains one source and one selected clip, not a varied-footage quality audit.

## Defect found and fixed

The renderer passed `-ss` after the input. For clips whose selected start time is greater than zero, FFmpeg's subtitles filter then compared clip-relative SRT cue times against source-relative frame timestamps, so subtitles could disappear. A low-resolution frame check also showed the former fixed font/margin values produced oversized captions near the top. The renderer now seeks before opening the input, uses a smaller caption style with a lower safe-area placement, and wraps text at 28 characters. A regression test renders a nonzero-start clip over a solid-color test video and checks that bright caption pixels appear in the lower frame region. The real 1080×1920 sample render was repeated and visually checked after the fix.

## Remaining blockers and limits

- No source-specific permission was established for promotional or monetized reuse of this NASA interview; its rights state remains `PENDING`. Provide a source whose rights cover the intended account and campaign use, including any identifiable people, music, and third-party material, before M3 authorized-media verification or M10 acceptance can pass.
- M4 remains partial: one short sample, one ASR model, no human transcript scoring, no speaker/context audit, and no representative source set.
- M5 remains partial: one 16:9 source and one selected clip were reviewed; other aspect ratios, subjects, motion, faces, subtitle density, and three-clip review remain open.
- No Meta authorization, public render, campaign use, submission, or publishing occurred.
