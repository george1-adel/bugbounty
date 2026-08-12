---
status: active
---

# Engagement Scope

This file is read by the orchestrator (`CLAUDE.md`, Step 0) at the start of every session.

> **Note (2026-08-11):** Engagement switched 23andMe → **TAG Heuer** (full replacement) on
> explicit user instruction, with the program's own scope page re-supplied verbatim by the user.
> Prior 23andMe scope preserved at `scope/SCOPE.23andme-archived.md`, its state at
> `state/archive/23andme/`. TAG Heuer state restored from `state/archive/tagheuer/` into `state/`.
> Earlier: Xoom → TAG Heuer (2026-08-10), `scope/SCOPE.xoom-archived.md`.

## Program

- **Name**: TAG Heuer — Bug Bounty Program
- **Platform**: YesWeHack
- **Focus** (per program): E-commerce, Customer services, Connected-Watch online services, and
  CIAM (Customer Identity and Access Management).
- **Reward grid** (Asset value × CVSS band):

  | Asset value | Low | Medium | High | Critical |
  |---|---|---|---|---|
  | **Medium** | €50 | €400 | €1,000 | €3,000 |
  | **Low** | €50 | €300 | €600 | €1,500 |

  Subdomain takeover (in-scope only): flat **€200**. Systemic-issue decay applies (2nd 100%,
  3rd 75%, 4th 50%, 5th 25%, 6th+ 10%).

## Scope Type

- [ ] Single domain
- [ ] Open scope / Wildcard
- [x] **Pre-defined enumerated list** — only the assets listed below are authorized. **NOT a
  wildcard.** No subdomain enumeration; do not test any host not on the list.
- [ ] Other

## Authorized Targets (in-scope assets, with asset value)

**Web:**
- `account.tagheuer.com` — CIAM — **Medium**
- `www.tagheuer.com` — eCommerce — **Medium**
- `magazine.tagheuer.com` — Web — **Low**
- `faq.tagheuer.com` — Web — **Low**
- `webform.tagheuer.com` — Web — **Low**
- `atyourservice.tagheuer.com` — After-sales (B2C/B2B) — **Medium**
- `eapi.tagheuer.com` — API (product) — **Medium**
- `api.tagheuer.com` — API (mytag) — **Medium**

**CIAM / Connected (mobile+web API):**
- `apis.tagheuerconnected.com` (incl. `/login`) — API — **Medium**
- `api.tagheuergolf.com` (+ `/admin`) — API — **Medium**

**Back-offices:**
- `bo.tagheuerconnected.com` — **Medium**
- `metabase.tagheuerconnected.com` — **Medium**
- `adminkeycloak.tagheuerconnected.com` — **Medium**

**China:**
- `orbital-apis.tagheuer.cn` — API — **Medium**
- `adminkeycloak.tagheuer.cn` — **Medium**

**Mobile apps (in scope):** Companion (E3/E4, E5) iOS/Android, Golf iOS/Android, Watch apps
(SWA, Wellness, Watchfaces).

**Program-provided API definitions** (aid, not a target list): Oauth2, Mobile debug API,
Golf Admin Shapes, Lens/Trading Card Game API, Golf course merger, Golf Course Datastore,
Orbital Backend Flasher, Orbital API (Authenticated + Public), User management Admin, User
Management API, Wellness API.

**Out of scope:** *All* domains/subdomains NOT in the list above.

> **Egress note (from prior recon, `state/archive/tagheuer/COVERAGE.md`):** the entire
> connected/golf/orbital/back-office/China cluster (`apis.tagheuerconnected.com`,
> `bo.`/`metabase.`/`adminkeycloak.tagheuerconnected.com`, `api.tagheuergolf.com`,
> `orbital-apis.tagheuer.cn`, `adminkeycloak.tagheuer.cn`) returned uniform **Akamai edge 403**
> from our egress — not testable from here without a different vantage. The reachable estate is:
> `www`, `account`, `magazine`, `faq`, `webform`, `eapi`, `api`, `atyourservice`.

## >>> NEXT SESSION STARTS HERE (user directive, 2026-08-11 end of day) <<<

**The report-escalation phase is DONE. Do not resume it.** Both remaining reports are finished and
**HELD, not submitted** — the user's standard is *"I don't submit anything whose impact isn't
demonstrated."* Do not re-argue that, and do not submit on their behalf. Details in
`state/COVERAGE.md` § "USER DECISION 2026-08-11".

**Tomorrow's directive: open the untouched estate.** These four assets are in scope and have barely
been looked at — the user named them explicitly as the next target:

| Asset | Why it matters | Value |
|---|---|---|
| **`www.tagheuer.com`** | **The biggest surface in the program** — SFCC/Demandware storefront, 105 prior reports but we've touched only a sliver. Commerce logic: cart, checkout, price/quantity/coupon, wishlist, Order-Track. | Medium |
| **`atyourservice.tagheuer.com`** | After-sales services, **B2C *and* B2B** — Salesforce Experience Cloud (Aura). A B2B portal means roles/tenants ⇒ the access-control dispatch strategy in `CLAUDE.md` applies (adjacent role pairs + cross-org pass). Prior probe found guest Aura objects locked down; the **authenticated** side is untouched. | Medium |
| **`eapi.tagheuer.com`** | Product API behind `Client-ID-Enforcement`. Open lead: if a storefront `client_id` is ever recovered, this opens. | Medium |
| **`webform.tagheuer.com`** | Forms surface, only 15 prior reports. Use `*@yeswehack.ninja` aliases and append the program's `[Bug Bounty, please ignore …]` marker to free-text fields. | Low |

**Start by re-reading `state/COVERAGE.md` before dispatching anything** — the reachable estate, the
Akamai/bot-check constraints, the prior negatives on `www` (SFRA controllers fail closed unauth;
OCAPI not edge-reachable; XSS contexts correctly encoded), and the four refused/closed avenues are
all recorded there. Do not re-derive them.

**Standing unblock, ask once if it comes up:** a **TAG Heuer Connected account** would open the
highest-value known lead (16 of 25 `/mytag/admin/*` ops accept a plain user token). The CIAM portal
is NOT a way in — tested and closed.

**Given the user's standard, bias every dispatch toward surfaces where impact is *observable*** —
data returned, state visibly changed — over ones where it can only be inferred. That is what makes
a finding they will actually file.

---

## Previous Engagement Focus (2026-08-11) — ESCALATE THE FILED REPORTS — COMPLETE

**Objective:** raise the demonstrated impact of the already-filed findings so they meet the
program's reward-eligibility rule ("Proof of exploitation … showing the final impact"). Work the
filed reports; do not open net-new hunting until they are closed out with the user.

**Objective 1 — Paidy webhook (`api.tagheuer.com`) — CLOSED 2026-08-11, exhausted.** Escalation
succeeded in *survivability*, not in severity: the ack-first counter-hypothesis was refuted by a
validated content-dependent status oracle, two factually wrong sections were removed, and the
report was rewritten. Rating stays Medium 5.3. Both remaining avenues are **refused on principle**
(an `OR`-tautology on a live payment path; WAF evasion) — see `state/COVERAGE.md`. Do not reopen
without the program granting a WAF allowlist.

**Objective 2 — CIAM URL token (`account.tagheuer.com` + `www.tagheuer.com`) — ACTIVE, BLOCKED ON
THE USER.** Goal: move `I:L` → `I:H` (→ 7.4 High) by demonstrating what the leaked token's minted
session can actually read and write. **Blocker: Akamai Bot Manager `403`s the storefront login
POST** (`/on/demandware.store/Sites-TAG_INT-Site/en_NR/Account-Login`); `_abck` stays `~-1~`.
Defeating it IS the bot check — forbidden. `account.tagheuer.com` has no login of its own (every
unauthenticated path is a 0-byte `302` back to `www`), so the token handoff is the only door.
**Unblock = the user logs in by hand and pastes back the `account.tagheuer.com/int/en?token=…`
URL.** Instructions and the reproduction are in `state/session.md`.

**Authorized surface (superseded — see NEXT SESSION block at the top of this section):** the assets
named in each objective above, plus the operations enumerated in the public `/mytag/openapi.json`.
The restriction "other listed assets are not to be dispatched against" is **LIFTED** as of
2026-08-11 end of day — the user reopened net-new hunting on `www`, `atyourservice`, `eapi` and
`webform`. Every asset on the Authorized Targets list above is dispatchable again.

**Why the current report is weak (established this session):** it proves only that an
unauthenticated caller gets a fixed `[received]` ACK. That evidence is equally consistent with an
**ack-first** webhook handler that validates the Paidy signature internally and drops bad events
silently. The report also carries a self-contradictory CVSS (`I:L` with an explicit "no
demonstrated integrity change"), and the only realistic payment-shaped body was met with `421`
and never confirmed to reach the origin. Escalation must resolve those three points.

---

### Deferred (do NOT dispatch until the Paidy objective is closed)

Find NEW findings beyond the two already filed (Paidy webhook broken-auth `api.tagheuer.com`,
Magazine draft IDOR `magazine.tagheuer.com`). Priority per program payout grid + qualifying list:
1. **IDOR / BOLA / privilege escalation** (horizontal + vertical) — highest-value, explicitly
   qualifying. Strongest open lead: mytag `uid`-selector BOLA on `api.tagheuer.com` (blocked on a
   connected-watch OAuth token — needs user-registered account).
2. **Auth bypass / broken & insecure authentication / CIAM** — `account.tagheuer.com`,
   `apis.tagheuerconnected.com/login` (if reachable).
3. **Injection** (SQLi, RCE, XXE, SSRF/LFI/RFI/XSPA) with PoC.
4. **XSS / CSRF / CORS / Open Redirect** — only "with real security impact" per program.
5. **Exposed secrets/sensitive info** on in-scope assets **with PoC**.

## Explicit Exclusions — NON-qualifying (do not report)

Per program: broken-link/social-media hijacking; tabnabbing; missing cookie flags;
content/text injection; clickjacking; DoS; recently-disclosed CVEs (<30d); CVEs/open
ports without exploitable PoC; social engineering; autocomplete attribute; outdated-browser
issues; **Self-XSS / XSS that can't impact other users**; hypothetical/best-practice w/o PoC;
SSL/TLS best-practice; **unexploitable vulns (Self-XSS, header-based open redirect)**; MITM /
physical-access scenarios; **missing security headers w/o exploitable PoC**; low-severity CSRF
(logout/login/cart); email records (SPF/DKIM/DMARC); session-management issues; **info
disclosure w/o exploitable PoC** (stack traces, path/dir listing, versions, IP, EXIF, 3rd-party
secrets); CSV injection; malicious-file-upload (EICAR/.exe); HSTS; subdomain takeover w/o full
PoC; **Blind SSRF w/o PoC** (DNS/HTTP pingback, WP XMLRPC); rate-limit/brute-force/CAPTCHA;
user enumeration; weak password policy; spam/flooding; disclosed public API keys (Maps,
Firebase, analytics); reset token via referer to 3rd-party; 3rd-party-sourced secrets;
out-of-scope-impact secrets; **pre-account-takeover (oAuth account creation)**; GraphQL
introspection; task hijacking; self-app crash; mobile client-side protection gaps (SSL
pinning/obfuscation/root detection); unsupported-OS-only exploits; jailbreak/root-only exploits.

## Rules of Engagement (HARD limits)

- **No DoS.** No test that could degrade or interrupt services.
- **No automated scanners / high-traffic tooling.** Targeted, low-volume, manual-style probing only.
- **Do not leak, manipulate, or destroy any user data or files.** Do not copy files from their
  servers and disclose them.
- **Access only the minimum data needed to prove a vulnerability.** For IDOR/BOLA use two
  self-owned accounts; never pull a real third party's data.
- **No vulnerability disclosure** (full, partial, or otherwise).
- **Forms / contact / reservation features:** use a `*@yeswehack.ninja` alias, and append to free
  text fields: `[Bug Bounty, please ignore - Contact Cybersecurity team if needed]`.
- **No CAPTCHA / bot-check bypass.** If registration/login is gated by CAPTCHA, STOP and hand the
  one human click back to the user (headed-browser handoff).
- **First-reporter + qualifying + PoC** required for reward. Proof of exploitation (screenshots
  showing final impact) is required by program policy — reports need PoC evidence, not just curl.
- **Country variants:** a bug on one country domain likely applies to others; file **one** report
  and note cross-variant applicability in comments (additional per-country = duplicates).
- If unsure whether a probe is in-bounds → STOP and escalate to the user.

## Testing Mode

- [x] Black-box (URL/domain only)
- [ ] White-box
- [ ] Combined

## Session Note (2026-08-10)

Session began by re-validating two already-filed TAG Heuer reports (both CONFIRMED real; Paidy
downgraded High→Medium, Magazine draft-IDOR corrected). User then directed net-new hunting on
TAG Heuer → scope formally switched from Xoom to TAG Heuer here. Prior recon/coverage at
`state/archive/tagheuer/`; extend it rather than restart. Reachable estate only (see egress note).
