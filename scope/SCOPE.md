---
status: active
---

# Engagement Scope

This file is read by the orchestrator (`CLAUDE.md`, Step 0) at the start of every session. While
`status: template` (above) is set, the orchestrator will treat this as "no active engagement" and
ask you for the details below before doing anything else. Once filled in, change `status` to
`active`.

## Program

- **Name**: postmanlabs (GitHub org) + att (GitHub org) - dependency confusion assessment
- **Platform**: private / external red-team style assessment
- **Program URL / policy link**: https://github.com/orgs/postmanlabs ; https://github.com/orgs/att

## Scope Type

Determined by the orchestrator asking at the start of the engagement (`CLAUDE.md` Step 0) — not
assumed from how the target was phrased.

- [ ] Single domain
- [x] Open scope (whole company/program — related assets still to be discovered)
- [ ] Pre-collected subdomains — asset list already provided at: `[file or directory path]`
- [ ] Wildcard
- [ ] Other: `[describe]`

## Authorized Targets

GitHub organization `postmanlabs` and GitHub organization `att` — all repositories under both orgs (treated as open scope).

- `github.com/postmanlabs/*` (all public repos)
- `github.com/att/*` (all public repos)

## Explicit Exclusions

- **OUT OF SCOPE**: Publishing or registering any package on npm (or any registry) under a
  missing/conflicting name. That is external-offensive and affects the wider ecosystem; not
  permitted. This was an explicit boundary set by the user.

## Rules of Engagement

- **Rate limits**: Respect GitHub API and npm registry courtesy limits (no aggressive bursts).
- **Denial of service**: not permitted.
- **Test accounts**: N/A (recon on public repos + public npm registry meta only).
- **Data handling**: GitHub token must never be written to disk or committed; use inline only
  for API reads; never echo it into files/reports.
- **Testing window**: N/A.
- **Other constraints**: Recon/identification only — no exploit or package registration.

## Testing Mode

- [ ] Black-box (URL/domain only)
- [x] White-box (source code available at: `github.com/postmanlabs/*` — public repos)
- [ ] Combined (both)