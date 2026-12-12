# Batch clips — 2026-12-06

Ten clips cut from TJR's own channel, 22-28 s, 1080x1920, bold-pop captions, persistent
top disclosure, profanity bleeped and masked, no added music, no AI content. The owner's
recorded line "This is the paid partnership for TJR" is mixed onto the final seconds of
every clip, with TJR's speech ducked underneath it.

Source files: .data/clipping-media/*-voiced.mp4
Metadata: .data/clipping-media/batch/manifest.json
Captions: .data/clipping-media/captions.json
Queue: .data/clipping-media/queue.json

## The gate now binds a decision to one file

Recording a clip requires the asset path, a sha256 and a duration. Missing or malformed
values block with ASSET_PATH_MISSING, ASSET_HASH_INVALID or ASSET_DURATION_INVALID, and the
hash is part of the decision fingerprint, so re-cutting a clip produces a new decision
instead of silently replaying the old one. Migration 004 adds the columns; the ledger rows
for these ten carry the hash of the exact file on disk.

## Posting order

| # | file | seconds | hook |
|---|------|---------|------|
| 1 | dreamcar-1-voiced.mp4 | 25.1 | "It's time to say thank you and repay him with his very own dream car" |
| 2 | 6months-1-voiced.mp4 | 24.2 | "A lot of you guys are playing this mental masturbation game" |
| 3 | moneylessons-3-voiced.mp4 | 25.1 | "these guys are multi-billionaires because of how much they work" |
| 4 | tradingadvice-1-voiced.mp4 | 26.5 | "put in the work required to build the skill set" |
| 5 | moneylessons-2-voiced.mp4 | 27.5 | "I made the decision to move to Puerto Rico" |
| 6 | tradingadvice-2-voiced.mp4 | 26.4 | "how do we even build a skill set in the first place" |
| 7 | 10mtrader-2-voiced.mp4 | 26.1 | morning stack: hydrogen tablet, creatine |
| 8 | moneylessons-1-voiced.mp4 | 26.5 | "If you guys are watching this video, I know you're destined for something great" |

Held back: confluence-1 (chart screen recording, weak for Reels) and 10mtrader-1
(off-topic ramble about being sick).

moneylessons-1 is eighth rather than first because TJR's own burned-in "LESSON #1"
title appears in its final seconds and clashes with our caption band.

## Per clip, every time

1. Upload the mp4 as a public Reel from @clipnest7876.
2. Paste the caption exactly as it appears in queue.json.
3. Branded Content -> Paid partnership label on, where Instagram allows it.
4. Add a trending track from Instagram's library at 10-15% under the voice.
5. Submit the Reel URL in Content Rewards within 30 minutes.

## Known risks

- Incidental brand text: "ENFANTS RICHES DEPRIMES" on the shirt in several clips, a cap
  logo in dreamcar-1. The campaign says no logos. Crop tighter or swap sources if the
  brand objects.
- The spoken line is the owner's own voice, so it is not AI-generated content, but it is
  grammatically odd ("the paid partnership for TJR"). Re-record as "This is a paid
  partnership with TJR" if that matters to you; overlay_voice.py re-applies it in seconds.
## Operator console

    uv run --locked python -m clipforge clipping dashboard \
      --db-path .data/clipping-compliance/clipping.sqlite \
      --queue .data/clipping-media/queue.json --port 8765

Open http://127.0.0.1:8765/. It shows every queued clip with the gate status recorded
for its asset hash, its caption, and a copy button for the caption and the file path.
After you publish, paste the Reel URL into that row and press Mark posted: the queue
file is updated and a 30-minute countdown starts for the Content Rewards submission.

The console is loopback-only, needs a per-run token for writes, and has no publishing,
submission, or platform credentials. It records what you did; it cannot do it for you.
