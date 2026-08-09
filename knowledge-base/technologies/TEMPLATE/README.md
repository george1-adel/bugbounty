---
name: <technology_slug>
description: <one-line — what this framework/server/CMS/library is, and that technology-agent is pointed here when recon fingerprints it on the target>
---

# <Technology Name> (framework / server / CMS / library)

[Plain description: what this technology is, and why its presence changes how you test — the class
of issues that are specific to it and wouldn't apply on a different stack.]

## Fingerprint / Confirm It's Really This

[How to confirm the target actually runs this technology, and which **version** — response headers,
cookies, default paths, error-page signatures, favicon hash, JS globals, etc. Version matters: it
drives which known issues apply. Your own knowledge goes here.]

## Technology-Specific Attack Surface

[The endpoints, default routes, admin panels, debug/actuator endpoints, config files, and features
that exist *because* the app uses this technology — the surface you wouldn't look for otherwise.
This is what recon keys on to decide the technology is present and worth an agent.]

## Known Weaknesses & Version-Specific Issues

[Tech-specific vulnerability patterns and known-CVE classes tied to versions — what to check for on
this stack. Your own methodology and references.]

## Testing Techniques

[How you actually test the above on this technology, in the order you'd apply it — default creds,
debug modes, template/SSTI specifics, deserialization formats, whatever is specific to THIS tech.]

## False Positives

[Signatures that suggest this tech but don't confirm it, version banners that lie, WAF/CDN pages
that mimic it — what `validator-agent` should be skeptical of.]

## Impact & Reporting Notes

[What confirmed tech-specific issues typically allow, how you score severity for them, and any
evidence this technology's findings need at report time.]

---

Supporting files for this technology live alongside this README:

- `wordlists/` — default paths, routes, admin panels, param names specific to this technology
- `payloads/` — tech-specific payloads / exploit templates (SSTI strings, deserialization gadgets, …)
- `scripts/` — fingerprinters, version checkers, PoC builders specific to this technology

`technology-agent` is told to `Read` this file first (the orchestrator names which technology
folder), then check these three directories and use whatever it finds directly via `Bash`, instead
of improvising from memory.
