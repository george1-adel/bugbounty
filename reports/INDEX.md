# Reports Index

Maintained by `reporter-agent` only. One line per filed report — used for dedup checks before
filing a new report, and by the orchestrator to assemble the Checkpoint 2 / final summary.

| Date | Target | Vuln Class | Severity | File | Status |
|------|--------|-----------|----------|------|--------|
| 2026-08-10 | magazine.tagheuer.com | IDOR / Broken Object-Level Authorization | Low–Medium (CVSS 5.3) | *(no file — never written)* | **Submitted to program (2026-08-11)** — finding submitted directly to YesWeHack by user; no report file exists locally (never written). No further testing to be dispatched on this finding unless program requests additional evidence. |
| 2026-08-10 | api.tagheuer.com | Broken/Missing Authentication (Paidy payment webhook) — unauth-reachable content-dependent branch on `order_ref`/`payment_id`/`status` | Medium (CVSS 5.3; contingent fraud ceiling unverified) | 2026-08-10-api-tagheuer-broken-auth-paidy-webhook.md | Filed (rewritten 2026-08-11: wrong Step 5 + Akamai-overlay section removed, status-oracle evidence added) |
| 2026-08-10 | account.tagheuer.com | Broken/Insecure Authentication (CIAM) — session token in URL (CWE-598) | Medium (CVSS 6.4, unchanged) | 2026-08-10-account-tagheuer-ciam-session-token-in-url.md | Filed (rewritten 2026-08-11: false "saved addresses / account settings" impact claims deleted; proven read breadth `/services/orders`+`wishlist`+`mywatches`+profile SSR added; ATO affirmatively ruled out; logout-non-revocation added as amplifier; "session-management issues" exclusion pre-empted; freshness/re-capture note added) |
