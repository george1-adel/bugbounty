---
status: template
---

# Engagement Scope

This file is read by the orchestrator (`CLAUDE.md`, Step 0) at the start of every session. While
`status: template` (above) is set, the orchestrator will treat this as "no active engagement" and
ask you for the details below before doing anything else. Once filled in, change `status` to
`active`.

## Program

- **Name**:
- **Platform**: [HackerOne / Bugcrowd / Intigriti / private / other]
- **Program URL / policy link**:

## Scope Type

Determined by the orchestrator asking at the start of the engagement (`CLAUDE.md` Step 0) — not
assumed from how the target was phrased.

- [ ] Single domain
- [ ] Open scope (whole company/program — related assets still to be discovered)
- [ ] Pre-collected subdomains — asset list already provided at: `[file or directory path]`
- [ ] Wildcard 
- [ ] Other: `[describe]`

## Authorized Targets

List every domain, subdomain pattern, IP range, mobile app, or repository that is explicitly
in scope. Be exact — the orchestrator and every sub-agent treat this list as authoritative and
will not test anything not listed here.

For "pre-collected subdomains" scope type, this can simply point at the file/directory above
rather than duplicating its contents here.

- `[e.g. *.example.com]`
- `[e.g. api.example.com]`
- `[e.g. github.com/example/backend (source available)]`

## Explicit Exclusions

- `[anything carved out of the above, e.g. status.example.com, third-party-hosted subdomains]`

## Rules of Engagement

- **Rate limits**: [e.g. max requests/sec, or "respect standard courtesy"]
- **Denial of service**: [typically: not permitted]
- **Test accounts**: [which accounts exist, their roles/tiers — needed for IDOR/authz testing]
- **Data handling**: [what to do if real user data is inadvertently accessed]
- **Testing window**: [if the program restricts testing to certain hours/dates]
- **Other constraints**: [anything else the program's policy requires]

## Testing Mode

- [ ] Black-box (URL/domain only)
- [ ] White-box (source code available at: `[path]`)
- [ ] Combined (both)
