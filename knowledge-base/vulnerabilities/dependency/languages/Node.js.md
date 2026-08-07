---
name: dependency-confusion-nodejs
description: Node.js / npm ecosystem guide for Dependency Confusion — resolution model, attack surface, hunting techniques, evidence signals, and validation across npm, yarn, pnpm, and bun.

---

# Node.js / npm — Dependency Confusion Guide

> This is the **ecosystem-specific** layer. It inherits all shared methodology, evidence tiers,
> confidence model, false-positive reasoning, reporting rules, and the decision engine from
> `Common.md` — load that first. This file only adds what is unique to Node.js: the concrete
> artifacts to collect, how each package manager resolves a source, and the ecosystem-specific
> evidence that proves or disproves each prerequisite.

Node.js is the **highest-frequency** Dependency Confusion target: the public npm registry is open
to publishing, internal packages are frequently unscoped (or use an **unreserved** scope), and
resolution is spread across multiple `.npmrc` layers that drift between developer, CI, and
container environments.

---

## Ecosystem Map

The artifacts you **Collect** (Common.md phase 1). Everything below is Node-specific input to the shared methodology.

### Package managers

| Manager | Lock file | Config files | Default registry | Notes |
|---|---|---|---|---|
| **npm** | `package-lock.json`, `npm-shrinkwrap.json` | `.npmrc` | `registry.npmjs.org` | Default; checks public registry unless a scope is mapped. |
| **yarn v1 (Classic)** | `yarn.lock` | `.yarnrc`, reads `.npmrc` | `registry.yarnpkg.com` (npm mirror) | Different resolver than npm; still common in legacy. |
| **yarn v2+ (Berry)** | `yarn.lock` (new format) | `.yarnrc.yml` (+ `.npmrc` legacy) | configurable | Plug'n'Play; scoped registries via `npmScopes`. |
| **pnpm** | `pnpm-lock.yaml` | `.npmrc`, `pnpm-workspace.yaml` | `registry.npmjs.org` | Strict resolution; reads npm's `.npmrc`. |
| **bun** | `bun.lockb` (binary) | `.npmrc`, `bunfig.toml` | `registry.npmjs.org` | Read the lock with `bun bun.lockb` / `bun pm ls`. |

### Manifest & lock files

| File | Role | Why it matters for confusion |
|---|---|---|
| `package.json` | Declares dependencies + workspaces + overrides. | Source of internal package **names** and dependency **section** (production vs dev). |
| `package-lock.json` | Exact npm resolution snapshot. | **Primary evidence**: the `resolved` URL per package reveals the actual source. |
| `npm-shrinkwrap.json` | Like package-lock but **published with the package**. | Leaks internal registry URLs publicly if shipped. |
| `yarn.lock` | Yarn resolution snapshot. | `resolved` / `resolution` field reveals source. |
| `pnpm-lock.yaml` | pnpm resolution tree. | `resolution.tarball` reveals source. |
| `bun.lockb` | Bun binary lock. | Convert to text to read resolved URLs. |
| `lerna.json` | Lerna monorepo config. | `command.publish.registry` exposes the internal registry URL. |
| `pnpm-workspace.yaml` | pnpm workspace globs. | Confirms which packages resolve **locally** (not confusable). |

### Registry configuration files (the routing layer)

| File | Key directives |
|---|---|
| `.npmrc` | `registry=`, `@scope:registry=`, `//host/:_authToken=`, `always-auth=` |
| `.yarnrc` (v1) | `registry "..."`, `"@scope:registry" "..."` |
| `.yarnrc.yml` (Berry) | `npmRegistryServer`, `npmScopes.<scope>.npmRegistryServer`, `npmAuthToken` |
| `.pnpmfile.cjs` | `hooks.readPackage` — can rewrite dependency sources |
| `bunfig.toml` | `[install] registry=`, `[install.scopes]` |

> The **presence or absence** of an `@scope:registry=` mapping for an internal scope is the single
> most decisive routing fact in the npm ecosystem.

---

## Attack Surface

Where Dependency Confusion actually lives in a Node.js target. Match a recon lead to one of these shapes before testing.

1. **Unscoped internal package name** in `dependencies`/`devDependencies` that is **not published** (or not owned) on public npm → anyone can publish it.
2. **Scoped internal package under an unreserved scope** — `@company/*` used internally while the `@company` **org/scope is not reserved** on npmjs.com → the whole scope is claimable.
3. **Missing scope→registry mapping** — internal `@scope/*` present in `package.json` but **no** `@scope:registry=` in any `.npmrc`/`.yarnrc.yml` → npm queries public registry for it.
4. **Lock-file drift** — an internal package whose `resolved` URL points at `registry.npmjs.org` / `registry.yarnpkg.com` instead of the private registry.
5. **Proxy/mirror auto-fallback** — Artifactory/Nexus/Verdaccio virtual/group repos configured to fall through to public npm on an internal-scope miss.
6. **Published `npm-shrinkwrap.json`** on a public package that leaks internal registry URLs and internal dependency names.
7. **CI/container config drift** — the build installs with the public registry because `.npmrc` was not present in that environment.
8. **Leaked internal names** via source maps, webpack bundles, `npm-debug.log`, or committed `.npmrc`.

Dependency **section** sets the ceiling on impact:

| Section | Confusion risk | Why |
|---|---|---|
| `dependencies` | **Highest** | Installed in production. |
| `devDependencies` | High | Installed in CI/build (default for `npm install`); can steal CI secrets / poison artifacts. |
| `optionalDependencies` | Medium | Still resolved from the registry; benign public collision gets installed. |
| `peerDependencies` | Medium | Auto-installed by npm ≥ 7. |
| `bundledDependencies` | Low | Shipped in the tarball, not fetched at install. |

---

## Resolution Model

The ecosystem-specific reason confusion is possible — this is what proves prerequisite #3 from `Common.md` (can the untrusted source win?).

**npm registry precedence (highest → lowest):**
1. `--registry` CLI flag
2. `NPM_CONFIG_REGISTRY` env var
3. Project `.npmrc`
4. User `~/.npmrc`
5. Global `/etc/npmrc`
6. Built-in default (`registry.npmjs.org`)

**Scope routing:** an `@scope:registry=` line routes **only that scope** to a private registry. Without it, `@scope/*` is treated like any other public scoped package and fetched from the default registry.

**Manager-specific notes that change the verdict:**
- **npm ≥ 7** auto-installs `peerDependencies` (older npm only warns).
- **yarn v1** reads `.npmrc` for auth/registry *and* `.yarnrc` — configuration can conflict/drift.
- **yarn Berry** uses `npmScopes` in `.yarnrc.yml`; a missing scope entry = public fallback.
- **pnpm** reuses npm's `.npmrc`, so npm scope rules apply.
- **Version-selection trap:** without a pinned source, a resolver may prefer the **highest available version** across configured sources — a public package published with a higher version can be preferred over the intended internal one.

**Install command matters for reproducibility of a finding:**

| Command | Behavior | Confusion exposure |
|---|---|---|
| `npm install` / `npm update` | Re-resolves against registries; may bump versions. | **High** — can pull a newly-published malicious version. |
| `npm ci` / `yarn --frozen-lockfile` / `pnpm --frozen-lockfile` | Installs exactly per lock file. | Low **if** the lock file is clean; the attack persists if the lock already resolved wrong. |
| `npx <pkg>` | Fetches + executes immediately. | Extra risk — runs code on fetch. |

---

## Methodology

Node-specific execution of the six `Common.md` phases. Do not restate the shared reasoning — just bind it to Node artifacts.

1. **Collect** — Start from the shared source/asset corpus (`Common.md` §7 Collect — crawled + archived URLs from `recon-agent`). Filter it to Node file types and gather `package.json`, every lock file, all `.npmrc`/`.yarnrc*`/`bunfig.toml`, `lerna.json`/`pnpm-workspace.yaml`, and CI/Docker files; also mine `.js`/`.mjs`/`.cjs`, source maps (`.js.map`), and webpack bundles for leaked internal names (see Techniques).
2. **Identify** — Enumerate dependency names across all sections; flag internal candidates by scope/prefix (Reference Appendix). Note the configured registries and scope mappings.
3. **Validate** — For each candidate, test the four prerequisites against evidence: (a) internally-resolved dependency exists, (b) name/scope claimable on public npm, (c) resolver can prefer public, (d) no guardrail. Eliminate Node false positives.
4. **Correlate** — Confirm consistency across artifacts: manifest name ↔ lock `resolved` URL ↔ `.npmrc` scope mapping ↔ CI registry setup. A finding must hold across at least two independent artifacts.
5. **Score** — Apply `Common.md` weights (lock resolving to public npm = strong; internal-looking name alone = zero).
6. **Conclude** — Classify Potential / Likely / Confirmed per the shared model, or halt.

---

## Techniques

Concrete, ecosystem-specific hunting. All read-only / OSINT unless a program explicitly authorizes a live PoC.

**Find the artifacts (dorks & sources):**
```
# Code search (GitHub/GitLab)
filename:package.json "@company"
filename:.npmrc "_authToken"
filename:package-lock.json "resolved"
filename:lerna.json "registry"
extension:ts "import" "@company/"
# Google
site:github.com "package-lock.json" "@company"
"npm.company.com" filetype:json
```
Also mine: published npm tarballs' bundled `package.json`, **source maps** (`.js.map`) and **webpack bundles** (`require("@company/`), `npm-debug.log`, exposed `.git/`, and Wayback snapshots of manifests.

**Check public-registry status of a candidate (read-only):**
```
# Metadata (404 = name unclaimed on public npm)
curl -s -o /dev/null -w "%{http_code}" https://registry.npmjs.org/@company%2fauth-sdk
# Who owns it, if it exists
npm view @company/auth-sdk maintainers time.created
# Is the scope/org reserved?
#   https://www.npmjs.com/org/company   (or  https://www.npmjs.com/~<user>)
# Has an internal-looking name already been claimed & downloaded? (possible active exploitation)
curl -s https://api.npmjs.org/downloads/point/last-month/@company%2fauth-sdk
```

**Read the resolution source from lock files** (the decisive artifact):
```
# npm
grep -A2 '"@company/' package-lock.json | grep resolved
# yarn v1 / Berry
grep -A3 '"@company/' yarn.lock
# pnpm
grep -B1 -A2 '@company' pnpm-lock.yaml | grep tarball
# bun
bun bun.lockb | grep '@company'
```

---

## Confusion Vectors & Guardrail Bypass

What makes the untrusted source win — and, critically, the guardrails that **neutralize** the scenario (turning a suspect into a false positive).

**Vectors that let public npm win:**
- No `@scope:registry=` mapping for an internal scope.
- A global `registry=<private>` override with **no scope mapping**, so public packages route through private (and internal names can be shadowed).
- Proxy/virtual repo (Artifactory `npm-virtual`, Nexus `npm-group`, Verdaccio `proxy: npmjs`) that **falls through to public** on an internal miss.
- Lock file deleted/regenerated in an environment without the private `.npmrc`.
- Unreserved scope/org on npmjs.com.
- Higher public version preferred over internal when the source isn't pinned.

**Guardrails that mean it is NOT exploitable (verify each before reporting):**
- Correct `@scope:registry=` routing the internal scope to a private, non-public registry.
- The scope/org **is reserved** on npmjs.com by the real company.
- Lock file `resolved` URL points at the private registry **and** CI uses `npm ci` (integrity-checked).
- Package uses a source-pinned protocol: `file:`, `link:`, `workspace:`, `portal:`, `git:`/`github:`, or a direct tarball `https://…tgz` — **no name-based registry query happens**, so it cannot be hijacked by name.
- Registry firewall / allow-listing blocks public npm for internal scopes.

---

## Validation

Node-specific evidence mapped to the shared confidence model. Cite the artifact for every claim.

| Observation | Proves | Confidence contribution |
|---|---|---|
| Internal pkg's `resolved` URL = `registry.npmjs.org` / `registry.yarnpkg.com` in a live lock file | Resolver already uses public source | **Strong** (Confirmed-track) |
| `@scope/*` in `package.json` with **no** `@scope:registry=` in any `.npmrc` | Resolver will query public for it | Strong (prereq #3) |
| `registry.npmjs.org/@scope%2fname` returns **404** | Name is claimable on public npm | Supporting (prereq #2) |
| Scope/org not reserved on npmjs.com | Whole scope claimable | Strong (prereq #2, wider blast radius) |
| Proxy/virtual repo config shows public fallback for internal scope | Untrusted source can win | Strong (prereq #3) |
| Published `npm-shrinkwrap.json` leaks internal registry + names | Confirms internal deps | Supporting |
| Internal-looking name only, nothing else | — | **Zero** (not evidence) |

**Error messages as evidence** (what each leaks — do not treat leakage alone as a finding):

| Error | Meaning | Leaks |
|---|---|---|
| `E404 … GET registry.npmjs.org/@company%2f…` | Not on public npm | Confirms name **and** that install hit the public registry |
| `ETARGET notarget` | Version range missing on queried registry | Name + which registry was queried |
| `E401 Unauthorized` | Private registry needs auth | Package likely **protected** → false-positive candidate |
| `E403 Forbidden` on private host | Authed but not allowed | Confirms package **exists privately** |
| `EAI_AGAIN` / `ENOTFOUND` on internal host | DNS fail for internal registry | Internal registry hostname |
| `EINTEGRITY` | Hash mismatch vs lock | Tampering signal, not confusion by itself |

**Verdict gate (Node-specific):**
- **Confirmed** — internal package resolves to public npm in a live lock file, or scope is unreserved and unmapped, corroborated across artifacts, no guardrail.
- **Likely** — missing scope mapping + 404 on public npm, no live lock proof yet.
- **Potential** — internal-looking name + 404 only; no config/lock evidence.
- **Not a bug** — any guardrail above holds, or a source-pinned protocol is used.

PoC discipline (from `Common.md §16`): never publish a package; a 404 + missing-mapping + lock evidence is sufficient proof. Only run a live benign PoC if the program explicitly authorizes it.

---

## Output Format

Every discovered candidate is emitted as a record a reviewer can **open and verify directly** — carrying its provenance per `Common.md §9`: source, exact location, and a direct link. Never report a package name without saying *where* it was found and *how to reach it*.

**Per-finding record:**
```
package:        @company/auth-sdk
found_in:       <source type — see table>
file:           <path in repo, or served asset filename>
where:          <exact position inside the file>
link:           <clickable: repo blob URL #Lnn, or the asset/.map URL>
evidence:       <resolved URL | 404 on public npm | missing @scope:registry | unreserved scope>
classification: Potential | Likely | Confirmed
```

**Source-type → `where` / `link` mapping (be exact):**

| Found in | `file` | `where` (precise position) | `link` shape |
|---|---|---|---|
| `package.json` — own **`name`** | `package.json` | the `name` field → **this repo *is* the internal package** | repo blob URL `#L<line>` |
| `package.json` — dependency | `package.json` | which section: `dependencies` / `devDependencies` / `peerDependencies` / `optionalDependencies` → **this repo *consumes* it** | repo blob URL `#L<line>` |
| Lock file | `package-lock.json` / `yarn.lock` / `pnpm-lock.yaml` | the package key **and** its `resolved` / `resolution` / `tarball` value | repo blob URL `#L<line>` |
| Registry config | `.npmrc` / `.yarnrc.yml` | the `@scope:registry=` line — **or note its absence** | repo blob URL `#L<line>` |
| CI / Docker | `.github/workflows/*.yml`, `Dockerfile`, … | the install step / `registry-url` / `.npmrc` write | repo blob URL `#L<line>` |
| **Served JS bundle** | e.g. `app.min.js` | the `require("@company/…")` / `import` / webpack module id | the **asset URL** (e.g. `https://target/static/app.min.js`) |
| **Source map** | e.g. `app.js.map` | the `sources[]` path referencing the package | the **`.map` URL** |
| Published npm tarball | `package/package.json` in `<pkg>@<ver>` | the bundled manifest field | tarball URL |

> **`name` vs `dependencies` matters.** If the internal name is the manifest's own `name`, the repo is the package itself — a defensive-registration or source-of-truth lead. If it's a `dependencies` entry, the repo is a **consumer** — that is the confusion target. Always state which.

**Worked example (two records from one target):**
```
package:        @acme/auth-sdk
found_in:       package.json (dependency)
file:           package.json
where:          dependencies (line 14)
link:           https://github.com/acme/web-app/blob/main/package.json#L14
evidence:       404 on https://registry.npmjs.org/@acme%2fauth-sdk ; no @acme:registry in any .npmrc
classification: Likely

package:        @acme/telemetry
found_in:       served JS bundle
file:           app.min.js
where:          require("@acme/telemetry") in webpack module map
link:           https://app.acme.com/static/app.min.js
evidence:       404 on public npm ; @acme scope not reserved on npmjs.com
classification: Likely
```

---

## False Positives

Node-specific benign explanations to rule out (extends `Common.md §11`).

- **Legitimate public scoped packages** — `@types/*`, `@babel/*`, `@angular/*`, `@vue/*`, etc. Verify publisher/org, download history, publish age.
- **Company-owned public packages** — the org intentionally publishes `@company/*`; confirm with `npm view <pkg> maintainers`.
- **Source-pinned protocols** — `file:`, `link:`, `workspace:`, `portal:`, `git:`/`github:`, direct tarball URL. No name-based lookup.
- **Vendored packages** — committed under `vendor/` / `third_party/`; not fetched from a registry.
- **Properly scoped + mapped** — `@company:registry=<private>` present and the private registry is genuinely non-public.
- **Clean lock + `npm ci`** — `resolved` points to the private registry and CI is integrity-checked (attack only reappears if the lock is regenerated without the private config).
- **Typosquatting ≠ confusion** — a *similar* name (`lodsh`) is a different attack; confusion needs the **exact** name resolving to the wrong registry.
- **`bundledDependencies`** — shipped inside the tarball, not resolved at install.

---

## Reference Appendix

Compact lookups. Consult as needed; not a workflow.

### Internal-name indicators (indicators, never proof)
`@<company>/` scope · `internal-` · `corp-` · `company-` · `private-` · `sdk-` · `shared-` · `common-` · `platform-` · `backend-` · `frontend-` · `infra-` · `ops-` · `core-` · `lib-` · `svc-` · `api-` · `tool-` · `config-` · `@<team>/` scope

### Private registries — URL patterns & fallback behavior
| Registry | URL pattern | Fallback risk |
|---|---|---|
| JFrog Artifactory | `…/artifactory/api/npm/<repo>/` | Virtual repo (`npm-virtual`) proxies to public npm on miss. |
| Sonatype Nexus | `…/repository/<npm-group>/` | Group repo (hosted + proxy) falls through to public. |
| Verdaccio | `http://host:4873/` | `proxy: npmjs` on an internal scope = fallback on delete/miss. |
| GitHub Packages | `npm.pkg.github.com` | Scoped only; `@owner/*`. |
| Azure Artifacts | `pkgs.dev.azure.com/<org>/_packaging/<feed>/npm/registry/` | Upstream sources proxy public npm. |
| GitLab Registry | `gitlab.…/api/v4/projects/<id>/packages/npm/` | Per-project/instance scoped. |
| AWS CodeArtifact | `<domain>-<owner>.d.codeartifact.<region>.amazonaws.com/npm/<repo>/` | Upstream to npm; 12h token. |
| Cloudsmith / ProGet | `npm.cloudsmith.io/<org>/<repo>/` · `proget.…/npm/<feed>/` | Connectors to public registry. |

### Safe (source-pinned) protocols — not confusable
`file:` · `link:` · `workspace:` · `portal:` (pnpm/yarn) · `path:` (pnpm) · `git+https`/`git+ssh`/`github:`/`gist:` · direct `https://…tgz`

### Verification URLs
```
Package page:   https://www.npmjs.com/package/{name}
Org/scope:      https://www.npmjs.com/org/{scope}
Metadata API:   https://registry.npmjs.org/{name}        (scoped: @s%2fname)
Version:        https://registry.npmjs.org/{name}/{version}
Search API:     https://registry.npmjs.org/-/v1/search?text={q}&size=250
Downloads API:  https://api.npmjs.org/downloads/point/last-month/{name}
Tarball:        https://registry.npmjs.org/{name}/-/{name}-{version}.tgz
CDN inspect:    https://unpkg.com/{name}@{version}/  ·  https://cdn.jsdelivr.net/npm/{name}@{version}/
```

### Files worth hunting
Manifests/locks (`package.json`, `*-lock.*`, `npm-shrinkwrap.json`, `lerna.json`, `pnpm-workspace.yaml`) · configs (`.npmrc`, `.yarnrc`, `.yarnrc.yml`, `bunfig.toml`, `.pnpmfile.cjs`) · CI (`.github/workflows/*`, `.gitlab-ci.yml`, `Jenkinsfile`, `azure-pipelines.yml`, `.circleci/config.yml`) · Docker (`Dockerfile`, `docker-compose.yml`, `.dockerignore`) · leaks (`.env*`, `npm-debug.log`, source maps, webpack bundles, `*.bak`/`*~`, exposed `.git/`).

### Secret patterns (if scoping a leaked-token angle)
`npm_[A-Za-z0-9]{36}` · `_authToken=…` · `ghp_[A-Za-z0-9]{36}` (GitHub Packages) · `glpat-[A-Za-z0-9-]{20}` (GitLab)

### Authoritative references
- npm `.npmrc` / scopes / package-lock docs — https://docs.npmjs.com/cli/v10/configuring-npm/npmrc , /using-npm/scope
- Yarn Berry config — https://yarnpkg.com/configuration/yarnrc
- pnpm `.npmrc` — https://pnpm.io/npmrc
- GitHub Packages (npm) — https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-npm-registry
- OWASP A06:2021 Vulnerable & Outdated Components — https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/
- SLSA — https://slsa.dev/
