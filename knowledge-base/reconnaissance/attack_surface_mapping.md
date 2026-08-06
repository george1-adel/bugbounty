---
name: attack_surface_mapping
description: Attack surface mapping methodology used by recon-agent before any vulnerability testing begins
---

# Attack Surface Mapping

`recon-agent` reads this file first, for every engagement. This is where your own recon
methodology goes — the structure below is a starting point, replace/extend the bracketed
sections with your own approach and preferred tools.

## Asset Discovery

[Your own approach to subdomain/host/service enumeration for black-box targets.]

## Endpoint & Parameter Discovery

[Your own approach to crawling, JS analysis, API spec discovery, parameter mining.]

## Technology Fingerprinting

[Your own approach to identifying frameworks, libraries, versions, cloud provider signals.]

## Auth Flow Mapping

[Your own approach to understanding login/session/API-key auth, token storage, role/tenant
structure.]

## White-Box Additions (when source is available)

[Your own approach to mapping repository structure, entry points, routes/handlers, and
auth/authz logic from source.]

## Output Format for Leads

[Your own standard for how a "lead" (a specific endpoint+parameter worth a specialist's
attention) should be phrased so the orchestrator can build a concrete dispatch plan from it —
`recon-agent`'s own file already has a default shape for this; put your refinements here if you
want something different.]
