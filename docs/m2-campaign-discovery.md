# M2 campaign discovery and intelligence

**State:** implemented locally; not committed or pushed. Public Content Rewards reads are read-only. Campaigns with insufficient evidence remain `UNKNOWN` and do not receive a numeric profitability score.

## Access boundary

The adapter requests only HTTPS public Discover, campaign detail, Terms, and `robots.txt` pages. It checks robots rules, blocks `/api/`, rejects redirects, enforces a response size and timeout, and retries only bounded transient GET failures. It does not sign in, join, fetch hidden assets, submit a post, or publish.

The direct public campaign pages display more information in a rendered browser than the static HTML response available to the adapter in this environment. On 27 November 2026, the adapter read the title and teaser but not the dynamic campaign fields. We reviewed the directly visible public pages separately and recorded a dated snapshot in [campaign-review-2026-11-27.md](campaign-review-2026-11-27.md). That snapshot is not treated as a current database fact and does not make the campaigns eligible. No private endpoint or hidden page data is used.

## Current official policy evidence

The current [Creator Terms](https://contentrewards.com/terms), last updated 17 November 2026, say:

- Creators must be 18 or older.
- CPM and Pool earnings have a 10% Creator fee. Per-post and Retainer fees are 10% below a $5,000 campaign budget and 0% at or above $5,000.
- CPM payouts normally use a seven-day earning period followed by a three-day validation hold. Recurring CPM tracking is normally 30 days, subject to campaign-specific terms, funding, eligibility and review.
- Withdrawals go through Whop; the terms describe an estimate of about three to five business days, or instant withdrawal for a Whop fee. Whop controls those fees, timing and KYC.
- A published post must be submitted within 30 minutes. A post is for one campaign unless sharing is enabled; rejection normally prevents resubmission elsewhere.
- The post must be public. The creator must clear third-party rights, including music. When a brand supplies footage/assets, the terms describe a limited license for the campaign; exact campaign asset terms still matter.
- Campaigns may require pre-post review. Draft approval is not final approval or a payment guarantee.

The [Submit a video help page](https://help.contentrewards.com/en/articles/15319814-submit-a-video) confirms the connected-and-verified account, public post, 30-minute age, no-duplicate-submission checks, and the manual portal flow.

## Eligibility and ranking

Eligibility uses explicit evidence gates for campaign status/platform, deadline, creator age, account authorization/type/country, campaign requirements, campaign join state, and source rights. A known failed gate can produce `INELIGIBLE`; an unknown required gate keeps the result `UNKNOWN`. A discovery filter for Instagram is not treated as proof that Instagram is allowed by a campaign.

Profitability uses the configured components for reward potential (30%), eligibility (20%), payout reliability (20%), content suitability (15%), and freshness (15%). If any required input is unknown, the score is null and ranking reports the campaign as unranked. A maximum reward or `up to` CPM is not used as expected revenue.

Expiry is set only from an observed exact deadline with its timezone. Relative text such as “launched two weeks ago” does not produce a synthetic expiry. `campaigns monitor` updates lifecycle only from stored verified deadlines.

## 27 November tracked campaign examples

The direct public-page facts and unresolved fields are in [the dated review](campaign-review-2026-11-27.md). On the same day a live `clipforge campaigns refresh` again discovered both IDs but left each `UNKNOWN`. The static adapter did not extract their rendered platform rates, status, budget, or requirement counts.

At that snapshot the adapter-missing fields for each campaign were:

- **Eligibility and status:** `accepting_clips`, `allowed_platforms`, `campaign_deadline`, `campaign_expiry_timezone`, `eligible_account_country`, `eligible_creator_requirements`, campaign join state, connected/verified target account, account type, creator age attestation, source rights, and campaign-rule compliance.
- **Reward:** `reward_type`, `platform_rewards`, ISO `currency_code`, campaign-specific creator fee, eligible view definition, viewer/account-country applicability, and expected eligible views.
- **Payout:** `remaining_budget` in the current database, payout method specific to this campaign, withdrawal threshold, minimum view count, tracking-window override, campaign payout timing, funding continuity and payout-history evidence.
- **Rights and submission:** exact source-material rights/license, hidden content/creator requirements, preapproval setting, and campaign-specific submission window. General current policy is 30 minutes; campaign-specific overrides remain unknown.

Some general-policy fields are known from the Terms (age floor, CPM fee, normal payout timing, Whop, rights duty, public post, 30-minute deadline). General terms do not fill campaign-specific unknowns.

## Commands

```powershell
uv run --locked clipforge campaigns refresh
uv run --locked clipforge campaigns rank
uv run --locked clipforge campaigns inspect <internal-campaign-id>
uv run --locked clipforge campaigns monitor
```

`inspect` expects ClipForge's internal database ID, not the provider's external UUID.

## Tests and limitations

The test suite covers duplicate discovery, rediscovery preservation, incomplete detail evidence, unknown eligibility and profitability, expired verified deadlines, provider failures, redirect/API-path blocking, database rollback/recovery, idempotent manual submission tasks, and malformed responses.

The public page's rendered fields are not currently retrievable by the static HTTP adapter under the allowed request boundary. No officially documented Content Rewards campaign API was verified. Until the provider documents or authorizes an access method, the adapter intentionally preserves unknowns instead of using private endpoints or reverse-engineered browser calls.

## Fixed-per-post estimate (local-only)

`clipforge campaigns fixed-estimate` computes conditional net proceeds for a fixed amount per approved clip and, only when all payout-route inputs are supplied, a scenario count toward an INR target. It performs no database access, provider requests, account authorization, or withdrawal. Its inputs are owner-supplied attestations, not independently verified evidence; missing inputs keep the clip count unknown. Output is always labeled `SCENARIO_ONLY_NOT_A_PAYOUT` and never enters the reward ledger.

Example, only after independently reviewing the exact campaign and the current payout route:

```powershell
uv run --locked clipforge campaigns fixed-estimate `
  --amount-per-approved-clip 10 --currency USD --creator-fee-rate 0.10 `
  --terms-reviewed --payout-trigger-reviewed `
  --net-inr-rate <current-net-INR-per-campaign-currency> `
  --minimum-withdrawal-inr <verified-minimum> --withdrawal-fee-inr <verified-fee> `
  --payout-route-reviewed --target-inr 100
```

Do not assume a single Content Rewards fee tier: the [current Creator Terms](https://contentrewards.com/terms) distinguish CPM/Pool from Per-post/Retainer and campaign budget tiers, while the [payout help page](https://help.contentrewards.com/en/articles/15319815-payouts) describes approval and minimum-view conditions. Verify the exact campaign's fee and trigger, and the payout screen's conversion, minimum, fee and timing. A computed count remains conditional on creator eligibility, approval, view qualification, funding, payout availability and the provider honoring the payout.

Whop's [official API overview](https://docs.whop.com/api-reference/overview) and [Payouts API](https://docs.whop.com/api-reference/payouts/payout) describe commerce, balances and payout operations; this research did not identify a documented public Whop feed for Content Rewards-style creator campaigns. Whop is treated as a payout rail here, not an offer-discovery source. No Whop API call or payout operation is implemented. A withdrawal requires a separate owner action and must be supported by actual balance and payout evidence.

## Owner-assisted fixed-Reel campaign import and trend shortlist

No official, anonymous, automated discovery source establishes every gate at once for a specific creator below 5,000 followers. The 2 December 2026 systeme.io listing showed $300 per approved Instagram post and $3,000 remaining, but its explicit 5,000-follower requirement makes it **`INELIGIBLE_FOLLOWER_THRESHOLD` for the specified under-5K account**. It is historical only and must not be shortlisted as eligible. Follow-up public research found Hypee to be the strongest *platform lead*: its campaign index advertises paid Reel and UGC briefs with no follower minimum, but brand identities/full briefs are gated until signup and payment is brand-direct rather than escrow. Oye Creators says India-based creators have no minimum follower count and supports cash campaigns, but no specific live cash brief was publicly identified, and its public agreement/IP policy conflict on rights. Caratam could not be verified as an official creator platform/opportunity. These are leads, not verified account-eligible offers; see [the dated campaign evidence](campaign-review-2026-12-02.md). No sign-up, account connection, application, contact, posting, or financial action occurred.

The fallback is a separately migrated local database at `.data/campaign-intelligence/clipforge.sqlite`. It is isolated from the main database, prior pilot DBs, and CRM; every database-backed campaign-intelligence command requires `--db-path`, the CLI rejects protected paths and equivalent aliases before opening SQLite, and it refuses to migrate any nonempty unrelated SQLite file. Generic local CLI commands also require an explicitly selected database path or a deliberate `--allow-default-database` opt-in before touching the default. It makes no network requests and no account authorization. Owner-provided facts and evidence remain explicitly labeled **owner-attested, not independently provider-verified**. An import is not a join, application, acceptance, payment, or verified earnings.

```powershell
uv run --locked clipforge campaigns template campaign
uv run --locked clipforge campaigns template trend
# Save/edit the JSON templates only after reviewing the linked official pages.
$campaign_db = ".data/campaign-intelligence/clipforge.sqlite"
uv run --locked clipforge campaigns assisted-import .\\campaign.json --db-path $campaign_db
uv run --locked clipforge campaigns shortlist --db-path $campaign_db
uv run --locked clipforge campaigns trend-import .\\trend.json --db-path $campaign_db
uv run --locked clipforge campaigns trends --db-path $campaign_db
uv run --locked clipforge campaigns match .\\match.json --db-path $campaign_db
uv run --locked clipforge campaigns performance .\\performance.json --db-path $campaign_db
```

The campaign template requires source/terms, India rules, owner-account eligibility, a stated campaign `minimum_followers`, an owner-supplied `account_followers` count, campaign status/deadline, per-approved-Reel amount/currency/fee, approval mode/conditions, payout trigger, current FX evidence, payout minimum/fee/route, rights, and excerpted evidence. The follower gate is derived by comparing the two counts with `evaluate_follower_threshold`; a caller cannot mark eligibility true independently. Missing counts or floor, malformed inputs, and below-floor accounts fail closed at import. The account count is an owner attestation, not an account lookup or provider verification. Campaign and FX checks older than three days and one day respectively are rejected. Only explicitly open, Instagram-allowed, India-eligible and owner-account-eligible fixed-per-Reel submissions with the follower floor met and that clear ₹100 net are accepted; CPM/retainer/unknown amounts are rejected. This threshold tests the conditional per-approved-post net amount before the separate withdrawal minimum and fee; it does not imply a ₹100 cash withdrawal from one post. Currency conversion and campaign status are still owner attestations, not automated validation of provider pages. Each imported observation is append-only; a later recheck is a new record. Isolated migration `002_campaign_follower_threshold.sql` adds the stated floor and a gate defaulting to `UNKNOWN`; prior imported rows remain unknown and are rejected by matching/shortlist gates unless evidence is re-imported into a new observation. `shortlist` marks stale, expired, low-value or incompatible items as `REJECT`; items without a compatible trend or enough confidence remain `HOLD`, never represented as a live independently verified offer.

Trend imports retain source URLs and excerpts, observation basis, first/last-seen timestamps, momentum, saturation, lifecycle, audience geography, and audio-rights status. Trend freshness is seven days. The tool does not scrape Instagram, reverse-engineer endpoints, search private feeds, or assert that a trend is viral. Audio-dependent concepts require an explicit compatible rights status; otherwise do not use the audio. Campaign brief, country, rights, deadline, originality and account rules are hard gates; trends cannot override them. A match stores three original concepts (hook, story, payoff, caption/hashtags) and selects the strongest by recorded hook/audience/originality rubric; concepts are proposals only and must receive human rights/editorial review before use.

Commercial, trend opportunity, execution-feasibility, and overall priority scores are separate. The trend score weights observed momentum, campaign relevance, audience fit, freshness, inverse saturation, production feasibility, and creative quality. A label of `PRIORITIZE_FOR_OWNER_REVIEW` is only a relative shortlist signal, never permission to join or apply. Prior performance feedback is recorded and counted separately, but does not currently drive the numerical trend score; the confidence label explicitly marks `NO_HISTORY`. Evidence marked `LOW` returns no trend or overall score. Scores are for owner-review prioritization, not a reach or virality prediction. Scores rank review effort; they are not reach forecasts or virality claims. Performance feedback records a permalink, capture timestamp, evidence URL, access basis and selected metrics; it does not publish, contact anyone, or change campaign eligibility. Owner-supplied metrics remain attestations unless independently checked.

## Fail-closed provider evidence and change review

The owner-assisted campaign ledger distinguishes `CREATOR_REGISTRATION`, `PUBLIC_LISTING`, `FULL_CAMPAIGN_BRIEF`, and `PROVIDER_ORDER_STATUS`. A registration page never establishes an open job; a public index (including Hypee's paid examples) is not a campaign-specific brief, and its direct-to-brand payment is explicitly treated as not guaranteed. A campaign import must match a recent archived full brief on campaign/brand identity, open status, reward, platform, follower floor, country/account eligibility, payment model and guarantee, approval/payment conditions, deadline, rights, complete brief text, deliverables, and eligibility conditions. A later listing cannot supersede a brief. The imported owner-attested statements and cited evidence are not provider verification.

Caratam imports additionally require a recent `PROVIDER_ORDER_STATUS` observation for the same campaign showing actual brand orders are open; creator registration or a “catalog open soon” page does not count. TickTime imports require campaign-specific evidence for country and owner-account fit, the follower floor compared with the owner-supplied account count, and explicit rights terms; no campaign may bypass these gates through a public listing. Direct brand payment is never described as guaranteed: assisted imports currently require evidence of funded escrow or a platform guarantee, and direct-pay offers remain out of the eligible shortlist.

Provider observations are append-only. A new observation is compared with the previous archived observation for changes in status, source URL, excerpt, and material campaign facts; changed fields are recorded for owner re-review. Imports reject evidence older than three days, evidence that predates the latest relevant observation, and a public listing that is newer than the archived full brief. The shortlist also fails closed on a later material change or closed availability. This workflow is deliberately manual and local: it does not poll providers, log in, or revisit evidence without a new owner-supplied observation. Re-audit only when new evidence or a material change warrants it.

`VERIFIED_ELIGIBLE` is reserved for a campaign with no missing or failed mandatory gates at shortlist time. It is still based on reviewed owner-supplied evidence and does not mean provider-side confirmation, campaign acceptance, guaranteed approval, actual earnings, or payment. Unknown or contradictory facts remain ineligible for that status.

## 4 December public recheck supplement

The 3 December isolated board snapshot was not changed. On 4 December India time, public review found two additional unqualified leads: InfluencerMetric's technology UGC casting call (₹1,000–₹2,000 displayed, 1,000+ followers, 5 Dec apply-by, full brief/brand/exact fee gated behind sign-in) and Acnestar's college creator campaign (₹500, 1,000+ followers, one Reel, 2–3 Stories and a college visit; city/student/date and terms remain unresolved). The full dated evidence, public-term caveats and a conditional unpublished Acnestar concept are recorded in [the campaign discovery report](campaign-discovery-2026-12-03.md). The account's known “under 5,000” count does not establish either 1,000-follower threshold. Neither lead is qualified or imported; no sign-up, application, contact, account link, filming or publication occurred. Do not treat the platform's escrow/payout statements as evidence this campaign is funded, accepted or paid.

## 3 December read-only cross-provider discovery cycle

The fresh read-only cycle and source-backed board imports are documented in [campaign-discovery-2026-12-03.md](campaign-discovery-2026-12-03.md). It observed 82 Content Rewards Instagram-filtered public cards and manually reviewed three TickTime fixed-cash campaign pages (Platinum Rx ₹2,000, MintLink ₹100, VCR Story Mela ₹50). All 85 unique leads were archived once in the isolated board; each remains `NEWLY_DISCOVERED` / `OWNER_REVIEW`. Content Rewards cards had no rate/type/platform campaign facts parsed; an Instagram search filter is not account or campaign eligibility evidence. The TickTime leads lack sufficient account-fit, exact deadline/rights and/or payment/net terms; the platform's terms say brands pay directly and it does not hold/release funds. None is qualified. No Hypee scraping/signup, contact, application, account link, external commitment, publication, or money movement occurred. The readback verified 85 observations and zero duplicate provider IDs; financial totals remain empty. This new cycle supersedes no prior evidence but records current public snapshots; re-review stale/changed evidence before any further decision.

## 29 November public listing recheck

The read-only adapter returned 73 public cards. None exposed an actual rate or allowed-platform value; the isolated snapshot contains 73 `UNKNOWN` eligibility results, zero profitability scores, and zero observed campaign reward facts. See [the dated campaign evidence snapshot](campaign-review-2026-11-29.md). This count is a point-in-time public listing result, not an account eligibility finding. No campaign was joined or applied to.

## 2 December public campaign and trend recheck

The public Content Rewards rendered Discover page exposed a “Per post” model filter and the apparent fixed-payment systeme.io campaign. The safe `campaigns public-inspect` command preserved public evidence without database writes. Its public brief required 5,000+ followers, so it is excluded for the specified under-5K account regardless of its other unresolved country, minimum-view, monitoring, and usage-rights conditions. The local eligibility API now has a fail-closed follower threshold evaluator; it takes a supplied follower count and campaign threshold, performs no account lookup, and returns `UNKNOWN` if either is missing. General country support or public lists do not prove account eligibility or a payout quote.

The exact public observations, conditional fee/FX arithmetic, unscreened cards, evidence links, and remaining owner-only checks are in [campaign-review-2026-12-02.md](campaign-review-2026-12-02.md). A separate Virlo public sample was used only for non-predictive format matching; no trend or audio-rights claim overrides campaign rules. The final 2 December recheck adds the current public terms on draft pre-approval, submission review/timing, rights/license, disclosure, and the India payout path; unknown conditions remain explicitly owner-verification-required. No campaign was joined or applied to, and revenue/withdrawal remains unverified.

## Local campaign opportunity and earnings board

The isolated forward-only migration `004_central_campaign_dashboard.sql` adds the provider register, canonical opportunity observations and lifecycle history, plus append-only financial evidence. It lives only in `.data/campaign-intelligence/clipforge.sqlite` by default and is separate from the operational ClipForge database and CRM. The CLI's protected-path guard remains in force. The board makes no provider requests, applications, publishing actions, or transfers.

```powershell
$campaign_db = ".data/campaign-intelligence/clipforge.sqlite"
uv run --locked clipforge campaigns provider-registry --db-path $campaign_db
uv run --locked clipforge campaigns opportunity-observation .\\opportunity.json --db-path $campaign_db
uv run --locked clipforge campaigns opportunities --db-path $campaign_db
uv run --locked clipforge campaigns opportunity-history <opportunity-id> --db-path $campaign_db
uv run --locked clipforge campaigns opportunity-transition <opportunity-id> AWAITING_VERIFICATION --actor owner --evidence "Reviewed current public brief" --db-path $campaign_db
```

An observation JSON includes `provider`, `title`, public HTTPS `source_url`, timezone-aware `observed_at`, `actor`, `evidence_excerpt`, `attestation`, and a `facts` object. For the board to assess `VERIFIED_ELIGIBLE` (still an assessment of supplied evidence, not independent provider verification), `facts` must establish an open campaign and future exact deadline; deliverables; acceptable, scoped rights; credible payment terms, route, and withdrawal conditions; fixed cash reward and currency; all fees/tax/FX inputs needed to calculate positive INR net; and the creator profile/account-fit gates including owner-supplied follower count and stated floor. Missing evidence is `OWNER_REVIEW` or `CONDITIONAL`; an explicit failed gate or non-positive net is `INELIGIBLE`. Net proceeds are explicitly an estimate, not revenue. Duplicate canonical URLs/provider IDs share one opportunity; observations and lifecycle events are retained as history. Stale observations cannot replace newer facts; a material change requires newer evidence and sets a re-review flag.

Lifecycle commands only record events that an owner says occurred. Moving to `APPLICATION_AWAITING_OWNER_APPROVAL` is a draft/review state, not a submission. `APPLICATION_APPROVED_BY_OWNER` requires `--owner-confirmation`; `APPLICATION_SUBMITTED`, `ACCEPTED`, `PUBLISHED`, and `RECEIVED` require owner confirmation of the real-world event. Submission also requires recent eligibility review and evidence no older than three days. Payment stages require their matching recorded evidence: `REWARD_APPROVED`, `NET_PAYABLE`, `WITHDRAWABLE_BALANCE`, and `ACTUAL_RECEIVED`. Use `financial-event` only to record an existing balance or receipt; `ACTUAL_RECEIVED` requires explicit confirmation and an evidence reference. It always reports `transfer_initiated: false`. Dashboard totals group by currency and event type; estimates, approved rewards, payables, withdrawable balances, and actually received money are not interchangeable.

```powershell
uv run --locked clipforge campaigns financial-event <opportunity-id> ACTUAL_RECEIVED `
  --amount 100 --currency INR --reference <receipt-reference> --db-path $campaign_db `
  --evidence "Owner-verified receipt evidence" --actor owner `
  --occurred-at 2026-12-03T12:00:00+05:30 --owner-confirmed-received
```

Use a source-backed reference only when recording an actual event. Test fixtures are synthetic and do not imply real revenue. No campaign has been submitted from this board, no owner authorization or external event is present for this work, and verified collected revenue/withdrawal remains ₹0.
