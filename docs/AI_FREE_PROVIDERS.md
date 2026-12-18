# Free AI providers — migration increment

Prepared December 17, 2026. This is a review candidate, not a production activation.
The owner requested replacing the retired paid Gemini setup, diagnosing Groq,
and adding free providers. Current live keys and account entitlements were not
available in the development environment. No live inference was performed.

## What is implemented

At `/admin/ai`, choose **Free only — exclude Gemini**, then save the provider
priority (for example `cloudflare,openrouter,groq`). Remove a name to disable that
provider. Duplicates and unknown names are rejected before settings are changed.
Existing installations retain their legacy policy until this migration is
explicitly activated; merely deploying the candidate does not retire their key.
An invalid saved policy fails closed. Old forms that omit the policy preserve it.

In free mode, `ask()` and both legacy connection-test endpoints cannot call
Gemini. Groq no longer depends on the legacy fallback toggle. Every provider
attempt consumes the existing global and per-feature daily budget; running out
never triggers an unbudgeted fallback. Each provider is attempted at most once.
The router stops scheduling attempts after the caller's time window (capped at
30 seconds); HTTPX timeouts apply per I/O phase, not as a hard wall-clock deadline.
429 responses cause a separate process-local provider cooldown. Process restarts
clear cooldowns, but the DB-backed application budget survives.

Provider HTTP errors, timeouts, connection errors and malformed responses can
advance to the next eligible provider. The feature's existing non-AI fallback
runs if none succeeds. JSON shape and side-effect validation remain with the
existing feature caller. New-provider logs contain metadata only, including
provider/model and sanitized HTTP error hints; raw provider error bodies and
source text are not logged. The existing seven-day admin summary includes the
new provider names. One request may have multiple logged attempts.

## Hosting configuration

Never paste API keys into chat or commit them. Store these in the application's
hosting secret settings. All destinations are fixed HTTPS endpoints; credentials
are sent only to the intended provider and redirects are disabled.

| Provider | Required host settings | Guard |
|---|---|---|
| Cloudflare | `CSS_CLOUDFLARE_API_KEY`, `CSS_CLOUDFLARE_ACCOUNT_ID`, `CSS_CLOUDFLARE_FREE_PLAN=1` | Valid account ID, confirmed Workers Free account, reviewed model allowlist |
| OpenRouter | `CSS_OPENROUTER_API_KEY`, `CSS_OPENROUTER_MODEL` | Explicit `vendor/model:free` ID and zero prompt/completion maximum prices |
| Groq | `CSS_GROQ_API_KEY`, `CSS_GROQ_MODEL`, `CSS_GROQ_FREE_PLAN=1` | Explicit model and confirmed free account; no inherited model default |

Cloudflare defaults to `@cf/meta/llama-3.3-70b-instruct-fp8-fast`; it is currently the only
allowed model in this increment. `CSS_CLOUDFLARE_MODEL` can explicitly select it.
OpenRouter has no default: choose a current free model with JSON-object support
from its catalogue. Dynamic routers and paid model IDs are rejected. No credit
purchase, subscription upgrade, paid model fallback or automatic top-up is added.

The `FREE_PLAN` flags are operator attestations, **not provider-side billing
controls**. Set them only after checking the actual account has no paid usage
path. The app cannot establish a billing plan from an API key; if the host account
is subsequently upgraded, remove its flag before further requests. Provider terms
and availability can change. A configured card is not proof of a working key.

## Groq diagnosis and activation

1. Inspect the current host's Groq model and account plan. The old default
   `llama-3.3-70b-versatile` is listed as Enterprise/Contact Sales in Groq's
   current model catalogue; do not assume the existing key still has access.
2. Inspect the existing AI interaction log. In legacy mode, a configured dead
   Gemini key prevents Groq from being attempted on authentication errors,
   missing models, server failures and timeouts. Groq also needs the legacy
   admin fallback toggle. A Groq failure must be distinguished from no Groq call.
3. Configure verified free credentials/models on a staging host and select
   free-only policy. Run **Test … JSON response** for each enabled provider.
   Tests use only `{"ok": true}`, bypass mode/feature gates, retain policy/rate/
   budget gates, and verify parsed contents. The `test` daily cap defaults to 5.
4. Diagnose sanitized HTTP results: 401 key; 403 model/account access; 402 free
   access unavailable; 404 missing model; 429 quota/rate limit. A timeout or 5xx
   does not establish a bad key. Never resolve 402 by adding payment.
5. Evaluate realistic synthetic routing, answers, drafting and intake-label
   cases. Confirm structured-output accuracy and latency before ordering providers.
6. After release authorization and successful CI, activate free-only policy in
   production and retire the old Gemini secret. Confirm real request logs show
   the intended provider and the fallback paths remain usable.

## Deliberately retained boundaries

The new adapters are text-only. Image/PDF bytes, travel scanning, name
harmonization and the Gemini-only `intake_read` / `intake_attach` features are
blocked in free mode. The intake UI's availability checks use the selected
policy, so it can return to its quick reading/rules paths. Existing feature
opt-ins, permissions and action confirmation remain required. Enabling new
providers does not expand any Gemini-specific consent to those features.

Next increments: validate a free vision/document model and its document handling,
review vendor consent for named-person and advanced intake features, benchmark
provider quality, and only then enable those routes. Public free quotas are
limited; all-provider exhaustion must leave manual/rules workflows usable.

## Provider references checked during planning

- [Cloudflare pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/):
  Workers Free has a 10,000-neuron daily allocation; paid-plan overages and
  billing-required models are outside this plan.
- [OpenRouter FAQ](https://openrouter.ai/docs/faq): explicit free models,
  50 free requests/day without purchasing credits.
- [Groq models](https://console.groq.com/docs/models): verify current access for
  the configured model; free entitlement remains account-specific and unverified.
- [Cerebras limits](https://inference-docs.cerebras.ai/support/rate-limits):
  expiring trial credits, not a recurring free tier; excluded.
- [Mistral plans](https://docs.mistral.ai/deployment/ai-studio/tier/): free mode
  excludes API usage; excluded.

Offline adapter tests verify request shapes and failure handling. They do not
prove current provider entitlement, live JSON support or production quality.

## Local validation

782 non-browser AI and intake regression tests passed. The final provider-specific
run passed 50 tests, including malformed token metadata and exact boolean checking
for the JSON diagnostic. JUnit gates reported no failures or skips. Release-note,
evaluation-contract, lock-input, Python compilation and diff checks passed.
Full application/browser CI and live-provider quality checks remain required.

## December 17 live-error follow-up

The first live Cloudflare test returned HTTP 410. Its original unquantized
Llama 3.1 8B default is no longer available in Cloudflare's catalogue; the FP8
8B and Llama 3.2 small alternatives are also marked deprecated November 20.
The replacement default is `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, currently
listed with `response_format` support and not among billing-required models.
It uses the same Workers Free daily neuron allowance; as a larger model it
consumes more of that allowance per token. No plan upgrade is needed.

If the host explicitly set the retired `CSS_CLOUDFLARE_MODEL`, remove that
variable to use the new default, or set it to the new ID after this fix deploys.
Retired IDs are rejected by the allowlist. Synthetic admin connection tests now
have a 20-second scheduling window; normal feature request timeouts remain
unchanged. HTTP 410 diagnostics explicitly identify retirement. No live success
is claimed until the owner reruns the synthetic test with the saved host key.

OpenRouter documents separate dollar budgets and request quotas. A zero remaining
budget can block requests (normally 402 or 403); HTTP 429 instead reports request
limits. The screenshot alone does not establish which free quota was reached.
A key's dollar cap is not the same as the account credit balance. To avoid a zero
key budget blocking testing, leave the optional key dollar cap unset while keeping
account credits at zero and top-ups disabled; the app still requires an explicit
`:free` model and zero maximum prompt/completion prices. Do not buy credits to
resolve this setup. Inspect key/workspace limits and OpenRouter activity if 429
persists after the cooldown; model-specific capacity can differ from daily quota.

References: [current Cloudflare model](https://developers.cloudflare.com/workers-ai/models/llama-3.3-70b-instruct-fp8-fast/),
[Cloudflare pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/),
[OpenRouter limits and status codes](https://openrouter.ai/docs/api-reference/limits).

For OpenRouter 429s, the adapter now maps bounded provider error metadata/messages
to fixed categories: daily request limit, per-minute request limit or upstream
model-provider limit. It never displays raw provider prose, names or payloads.
If the body is missing, malformed or unrecognized, the message says the quota
source is not identified rather than implying the daily free allowance is used.
These are provider-reported categories, not an independent account-quota audit.
No activity/log rows in the dashboard do not establish invalid credentials or
remaining quota; rejected requests may be absent from generation records.

## Timeout diagnostics

Free-provider timeout messages identify the HTTP client's reported phase:
connection setup, sending request data, waiting for response data, or waiting
for a local connection. An unclassified timeout explicitly says unknown phase.
Elapsed milliseconds appear in connection-test messages; the interaction log
also records each failed attempt's duration in its Latency column. Attempts
blocked before a provider call still have no measured latency. Successful
fallback attempts keep their own timing, rather than the preceding failure's.

These are client observations, not a diagnosis of Cloudflare's internal state.
A connection timeout may involve the host network, proxy or connection setup;
a response-read timeout does not prove model overload or depleted quota.
Existing timeouts, budgets, failover order and free-only guards are unchanged.
No exception prose, URL, credential, prompt or response body is added to logs.
The owner reported both routing and the tiny Cloudflare JSON test timing out;
a new live test after deployment is required to identify the actual phase.
