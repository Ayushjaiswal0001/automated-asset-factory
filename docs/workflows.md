# GitHub Actions workflows

## Latest cloud evidence — rechecked 1 December 2026

Authenticated read-only inspection under `Ayushjaiswal0001` verified repository access and historical runs `46300727691`, `46301146048`, and `46305179229`. The worker succeeded once and two separate hosted readers confirmed the same complete transcript digest. The 2 December continuation did not make a new GitHub or cloud request. Required Turso/Tigris secret names are present in the authorized inventory, but values are not available in the current shell. Current included Actions allowance is unknown because the billing endpoint requires GitHub OAuth `user` scope; an attempted standard scope refresh was not authorized. Do not dispatch until the owner verifies the allowance and overage settings. Production work remains gated as described in [production acceptance](PRODUCTION_ACCEPTANCE.md).

## Historical remote workflow snapshot (29 November; superseded where noted)

The private repository is restricted to the correct owner account, `Ayushjaiswal0001`, and Actions are enabled with all eight workflows active. Worker implementation commit `96347f12ef05683f7e2eb6aaaa492c422ed455dd` and the manual worker workflow integration at `8b67a5f51d2a900c1c70fc8d15c966ea5195f005` are verified on remote `main`. Every workflow grants only `contents: read`, external actions are pinned to full commit SHAs, and every checkout sets `persist-credentials: false`.

Latest hosted CI `46276910233` passed 116 tests, lint and formatting on `4f52553`. Synthetic media `46268591622` passed 19 integration tests, and publishing dry run `46268698801` passed without an Instagram API call. Turso smoke `46274905167` failed invalid header validation; recovery run `46277352069` failed the Turso preflight and the new storage job failed with safe `StorageError` diagnostics pending. The owner billing page showed `$0.04 / $12.00` included compute and `0 / 0.5 GB` Actions storage before these short workflows; post-run meter was not refreshed. The `$0` Actions budget remains unchanged. Owner-scoped metadata confirms all six required Turso/Tigris secret names; no values were viewed. Repository variables are empty. Branch protection could not be inspected (HTTP 403).

## Workflow inventory

| Workflow | Trigger | Work | Secrets and effects |
|---|---|---|---|
| `ci.yml` | Push, pull request, manual | Locked dependencies, tests, Ruff, FFmpeg setup | `contents: read`; no production secrets |
| `campaign-discovery.yml` | Daily schedule or manual | Turso probe, public campaign refresh, expiry monitor | Requires Turso secrets; never joins, submits, or publishes |
| `analytics-report.yml` | Daily schedule or manual | Report verified stored metrics | Requires Turso secrets; no Meta Insights request |
| `operations-recovery.yml` | Every six hours or manual | Recover stale jobs and clean runner-local partial files; optional storage preflight uploads, verifies, downloads and deletes one temporary object; optional worker executes one queued transcription | Both manual inputs default false. Worker requires successful database recovery and storage preflight; publishing/submission/production flags stay false. Run `46277352069` exercised storage only; worker was skipped. |
| `turso-smoke.yml` | Manual | Durable read/write probe | Requires Turso secrets; writes a probe record |
| `submission-deadlines.yml` | Manual only | List urgent submission tasks | Does not submit; no cron because cron cannot meet 30 minutes reliably |
| `media-pipeline-smoke.yml` | Manual | Synthetic ingestion, candidate, render, validation tests | No user media or production secrets |
| `publishing-dry-run.yml` | Manual | Exercise the disabled dry-run path | Does not call Meta |

Scheduled discovery, analytics, and recovery jobs have a job-level guard. They run on manual dispatch or when repository variable `CLIPFORGE_AUTOMATION_ENABLED` is `true`. No repository variables are configured, so scheduled job bodies are dormant. Publishing remains disabled and its workflow is manual-only; campaign submissions remain manual, with no automated submission workflow.

Concurrency is configured for CI by workflow/ref, with cancellation of superseded runs enabled. Campaign discovery, analytics, operations recovery, Turso smoke, and the submission deadline monitor each use a fixed workflow-specific concurrency group and do not cancel an in-progress run. The media-pipeline smoke and publishing dry-run workflows declare no concurrency group. The three safe manual runs above used standard hosted Ubuntu runners. GitHub documents the `[skip ci]` marker for push and pull-request events in [Skip workflow runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs).

The submission deadline monitor remains manual because GitHub schedules can be delayed. The transcription worker is manual-only and defaults off; no scheduled source processing or production render workflow is enabled. Its 360-minute maximum job timeout follows the [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idtimeout-minutes). The queued worker's source-lock lease is eight hours (two-hour termination margin), protected by a workflow test; direct local transcription retains its 24-hour default. The worker did run successfully once (run `46301146048`), and independent readback is recorded above. Current cloud credentials are not present in this local shell.

## Remaining operational limits

The 29 November inventory reported no repository Actions secrets at that time; the current authorized inventory lists the expected Turso/Tigris secret names, with values neither inspected nor disclosed. This local shell has no Turso/Tigris runtime values, so it cannot query the remote DB or retrieve cloud assets. The current included Actions allowance is unknown, and no dispatch is allowed until it is verified. No alternate account or paid overage was used.
