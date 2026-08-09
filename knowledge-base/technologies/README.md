---
name: technologies_index
description: How the per-technology knowledge category works — one folder per framework/server/CMS, each read by technology-agent when recon fingerprints that technology on the target.
---

# Technologies

Some vulnerabilities exist **because of what the app is built on**, not because of a generic
class — a specific framework's debug endpoint, a server's default route, a CMS's plugin surface, a
template engine's SSTI shape. This category holds one folder per such technology, and each folder's
`README.md` is the *skill* for testing that technology.

## How it's used (detection → dispatch)

1. **`recon-agent` fingerprints the stack** (Technology Fingerprinting in
   `../reconnaissance/attack_surface_mapping.md`) — framework, server, CMS, notable libraries, and
   **versions**. Identifying that a technology is present is recon's job; that's the "Attack
   Surface" trigger.
2. **The orchestrator checks whether that technology has a folder here.** If recon reports, say,
   `<framework>` and `knowledge-base/technologies/<framework>/` exists, the orchestrator dispatches
   **`technology-agent`** pointed at that folder.
3. **`technology-agent` reads `technologies/<tech>/README.md`** and applies it to the target,
   exactly like a vuln tester reads its class file. One generic agent, pointed at a different
   folder per technology — unlike the one-agent-per-class model for vulnerabilities, because which
   technologies appear is target-dependent and open-ended.

## Adding a technology

Copy `TEMPLATE/` to `technologies/<technology-slug>/` and fill in its `README.md` (and the
`wordlists/`/`payloads/`/`scripts/` beside it). The slug the orchestrator uses to dispatch is the
folder name, so keep it clean and predictable (e.g. the framework/server's common name).
