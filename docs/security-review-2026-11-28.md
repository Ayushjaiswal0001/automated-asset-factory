# Security review — 28 November 2026

## Result

The managed static review identified two low-severity campaign-input issues in the pre-fix snapshot. A manual follow-up of the OAuth request handler found one additional low-severity local denial-of-service condition. All three code findings are fixed in the current working tree and have targeted regression tests. A separate locked-dependency audit found an affected `cryptography` version; the dependency was upgraded and the refreshed lock passed both OSV and PyPI advisory checks.

This is a source and dependency review, not a production security certification. No live account or cloud operation was attempted.

## Confirmed findings and fixes

### Campaign names could alter terminal display (CWE-150, Low)

Public campaign labels flowed from Content Rewards HTML into `CampaignData.name`, then directly to the terminal in discovery and ranking. Raw control characters, including ESC, BEL, CR, and LF, could therefore alter or obscure nearby output in terminals that interpret them. Unicode format controls could also reorder displayed text.

The CLI now escapes Unicode control and format characters before printing campaign names at both sinks. Tests exercise both command paths with ESC, BEL, CR, LF, and a bidi override character. Exploitation would require control characters in a response and an operator running the affected command in a terminal that interprets them; no code execution or account authority was shown.

### Deep campaign HTML could exhaust recursion (CWE-674, Low)

The adapter limited response bytes but did not limit HTML depth or node count. Its tree walk and text extraction recursively traversed externally supplied markup, so a small deeply nested response could raise `RecursionError` and abort discovery or detail refresh.

Tree walking and text extraction are now iterative. The HTML parser rejects structures deeper than 128 levels or larger than 50,000 nodes. Discovery and detail retrieval convert those limit violations to `INVALID_RESPONSE`; a terms-page violation keeps campaign detail available while leaving policy fields unknown. Tests cover listing depth, detail depth, terms depth, and excessive nodes. The demonstrated impact was one failed local discovery/detail operation, with no persistent data or account changes.

### A slow localhost HTTP request could stall OAuth callback handling (CWE-400, Low)

Python's synchronous HTTP server applies its listener timeout while waiting to accept a connection. Once a local client connected, an incomplete request line could block the callback handler beyond the configured OAuth wait. A client that periodically sent bytes could also keep a simple inactivity timeout alive.

The callback now reads request lines under one absolute per-request deadline, limits the total request to 16 KiB, closes each HTTP connection after one response, and bounds the listener wait by the configured deadline. Request-processing errors remain unlogged. A regression test drips bytes into an incomplete request and verifies the callback exits on its deadline. The threat requires another local process able to connect to the loopback port and only affects authorization availability; it grants no OAuth or account authority.

### Locked dependency had known advisories

The first online audit of the complete `uv.lock` export found `cryptography 46.0.7` affected by:

- [PYSEC-2026-3552](https://osv.dev/vulnerability/PYSEC-2026-3552), fixed in 50.0.0.
- [PYSEC-2026-3553](https://osv.dev/vulnerability/PYSEC-2026-3553), fixed in 49.0.0.
- [PYSEC-2026-3554](https://osv.dev/vulnerability/PYSEC-2026-3554), fixed in 49.0.0.
- [GHSA-537c-gmf6-5ccf](https://github.com/advisories/GHSA-537c-gmf6-5ccf), a duplicate alias for the bundled OpenSSL issue, fixed in 48.0.1.

The project uses `cryptography` for Fernet token encryption; no ClipForge call to PKCS#7 decryption or X.509 path verification was found in the reviewed source. This limits what was established about direct exploitability, but the locked package was within the affected ranges. The allowed range is now `cryptography>=50,<51` and the lock resolves to 50.0.2, which is supported on Python 3.12. After the update, `pip-audit` 2.10.1 reported no known vulnerabilities against both OSV and PyPI for an all-extras export of the lockfile. The PyPI check required hashes; the OSV check required their presence.

## OAuth and other reviewed code paths

The managed scan did not report an OAuth defect. Manual follow-up confirmed the original synchronous request timeout gap described above and fixed it. The current path uses a single-use state value, loopback-only binding, a bounded callback wait and query size, exact callback-path validation, rejection of duplicated or ambiguous parameters, generic browser errors, and no request-line logging. It verifies token scopes, target username, professional account type, and expiry before encrypted persistence. The CLI is opt-in, prints the official authorization URL for the owner to open, refuses GitHub Actions, and does not publish or submit content. Existing publishing gates remain disabled by default.

Static review also covered credential handling and reachable Git history, logging, database queries and recovery, cleanup containment, job idempotency, local media validation, FFmpeg/ffprobe subprocess invocation, manual submissions, ledger updates, and all eight workflow definitions. No additional source-level issue was confirmed in those areas. This does not establish their live-service behavior.

## Checks completed

- Managed Standard static scan of the repository snapshot completed with two low-severity reportable findings; both were reproduced from source and fixed afterward. Manual OAuth follow-up confirmed and fixed one additional low-severity finding missed by that scan.
- Targeted regression suite for `tests/test_campaigns.py` and `tests/test_pipeline.py` passed after the fixes.
- Full regression suite: 85 tests passed with `uv run --locked python -m unittest discover -s tests -v`.
- `uv sync --locked --extra dev --extra processing --extra integrations` passed after upgrading `cryptography`.
- Ruff lint and formatting checks, `uv lock --check`, all eight workflow YAML parses, and `git diff --check` passed.
- `pip-audit` 2.10.1 audited all locked runtime and optional dependencies against OSV and PyPI. Both post-fix audits reported no known vulnerabilities.
- Repository history and current files were scanned for high-confidence credential/private-key patterns; none were found.
- All eight workflow YAML files parsed successfully and their source permissions/checkout settings were inspected.

## Checks unavailable or not performed

- Daybreak advisory access returned `not_granted`. This restricted that advisory surface only; local source review, regression checks, and online dependency audits were still completed.
- No independent reviewer was used.
- The OAuth regression exercises a local socket and mocked Meta transport, not a real browser or Meta account.
- The connected GitHub tool surface did not expose branch-protection or repository dependency-alert read operations, so those remote settings remain unchecked.
- No live Meta authorization, Turso access, Content Rewards account access, campaign join/submission, Instagram publishing, or cloud workflow dispatch was performed. Required account credentials/authorizations were unavailable, and the project rules prohibit unauthorized account actions.
- Content Rewards publisher-side ability to inject control characters or nested HTML was not tested. The findings establish the unsafe parser/output behavior if such a response is received, not that the current site UI permits those inputs.
- Dependency advisory results reflect the OSV and PyPI data available on 28 November 2026; they do not prove absence of undisclosed vulnerabilities.

The managed scan reviewed the pre-remediation snapshot at revision `c2ba4925a8f2642943ecb71b146a875d015727c0`. Fixes and dependency audit results above were validated against the current local working tree after that scan completed.
