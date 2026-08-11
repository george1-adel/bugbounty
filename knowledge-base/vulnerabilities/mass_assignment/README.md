---
name: mass_assignment
description: Mass Assignment / over-posting / insecure object binding (CWE-915, OWASP API3:2023 BOPLA) — a create/update endpoint binds user JSON straight onto a model with no field allow-list, so you can set privileged properties (roles/isAdmin, ownerId/tenantId, price/credit, backend processing options). Detection via schema-diff + hidden-field recon, exploitation, tenant/business/downstream chaining. Organized from HackTricks.
---

# Mass Assignment (BOPLA / over-posting)

An API/controller takes user-supplied JSON and binds it directly to a server-side model **without an
explicit allow-list of fields**. If privileged properties are bindable — `roles`/`isAdmin`,
ownership/tenant ids, business knobs (price/credit), or backend-only options — any authenticated user
can escalate privilege, move objects across tenants, tamper with business flows, or steer downstream
code. It's Broken Access Control (A01) → **OWASP API3:2023 BOPLA**. Common in autobinding frameworks:
Rails, Laravel/Eloquent, Django, Spring/Jackson, ASP.NET model binding, Express/Mongoose, Sequelize,
Go structs, FastAPI/Pydantic.

## 1. Finding it

Look at **self-service create/update** endpoints: `PUT/PATCH /api/users/{id}`, `PATCH /me`,
`PUT /profile`, `PUT /api/orders/{id}`, `POST /api/checkout`, `POST /register`/invite flows, and
GraphQL mutations (`updateProfile`, `editUser`, `saveCart`). Heuristics that it's bindable:
- the **response echoes server-managed fields** you didn't send (`roles`, `status`, `isAdmin`,
  `ownerId`, `tenantId`);
- the JS bundle / API docs contain role names/IDs and privileged attribute names;
- serializers **accept unknown fields** without rejecting; validation errors reveal hidden prop names/types;
- the **same object** is returned by a read route and an update route, but the UI edits only a subset.

**Quick test flow:** (1) do a normal update with only safe fields and read the **full response schema**
(it leaks the model); (2) repeat the update including a crafted **privileged field**; if the response
persists it → mass assignment; (3) if rejected, retry with **nested objects, arrays, alternate casing,
or partial-update verbs** (PATCH, JSON Merge Patch, GraphQL mutation). Schema-diff from the CLI:
```bash
curl -s https://t/api/users/12934 -H "Authorization: Bearer $TOKEN" \
  | jq -r 'paths(scalars) | map(tostring) | join(".")' | sort -u   # full property list
```
High-value property classes to try (full list in `payloads/privileged_fields.txt`):
- **Privilege/trust**: `role roles isAdmin permissions verified emailVerified kycStatus`
- **Ownership/tenant**: `ownerId organizationId tenantId accountId userId`
- **Business knobs**: `price discount credit balance limit refundAmount status approved coupon`
- **Backend processing**: `templateId conversionParams exportFormat webhookUrl filePath`

## 2. Exploitation

Include the privileged property in the **same** write request once you know the shape, e.g. set
`"roles":[{"id":1,"name":"ADMIN"}]` on your own user. If it persists, **re-authenticate / refresh the
token** so the app issues an admin-context session (JWT-claim roles need a fresh login to take effect).
**Test create flows too** (`/register`, `/users`, invite, ticket creation) — some apps reject a role
change on edit but accept it on **object creation**. The `isadmin` classic variants:
`"isadmin":true` / `"isadmin":"true"` / `"admin":1` / `"admin":true`.

## 3. Hidden-field recon (find props the frontend never sends)

- **Minified JS**: `strings app.*.js | grep -iE "role|admin|isAdmin|permission|status|tenant|owner|discount|credit"`;
  source maps reveal DTO shapes. (See the JS-mining stack — `jsluice` — in
  `../../reconnaissance/attack_surface_mapping.md`.)
- **Compare GET vs write bodies** — a field in the read object (`discount`, `role`, nested internals)
  not in the write request is a prime candidate to replay into the write.
- **API docs / schemas**: `/swagger.json`, `/v2/api-docs`, `/openapi.json` — hidden fields appear in
  schemas even when the UI never sends them.
- **GraphQL introspection** — the **input type** usually has more fields than the frontend populates
  (route via `../../protocols/graphql/`):
  ```graphql
  { __type(name:"UpdateUserInput"){ inputFields{ name } } }
  ```
- **Error oracles**: send an unknown key with the wrong type — the error tells you if the server tried
  to bind it. **Param mining** = `arjun` (the Param-Miner equivalent — see `../../methodology/agent_tooling.md`;
  heavy mining runs on the VPS).

## 4. High-value abuse patterns (don't stop at `role=admin`)

- **Nested relation / tenant hijack** — reassigning `organizationId`/`accountId`/`ownerId` moves your
  session/cart/invoice/API-key/ticket into **another tenant** — often higher impact than admin.
  Nested shapes: `{"profile":{"organizationId":7}}`, `{"order":{"owner":{"id":7}}}`. This is the
  **write-side of IDOR/BOLA** → pivot to `../idor/` immediately.
- **Business-flow tampering** — if checkout/billing echoes `credit`/`discount`/`price`/`refundAmount`/
  `approved`, replaying them in the write can yield free purchases, over-refunds, or approval bypass.
  Hammer alternate JSON/API handlers (devs protect the main UI form but forget partial-update routes).
- **Downstream chaining** — a backend-only option (transcoding flags, template selector, **`webhookUrl`**,
  `filePath`) can become **SSRF / command injection / arbitrary workflow** when the object is later
  processed (classic: a video object's internal conversion param reaching a shell command). Route the
  chained bug to the matching specialist (ssrf/rce).

## Validation & false positives

- Prove the change **persisted** (re-read the object) *and* actually grants the privilege / moves the
  tenant / alters the flow — a field being *accepted* isn't impact until it does something.
- Prove **benignly**: don't grant yourself real admin on a live app destructively, don't over-refund
  real money — a minimal proof (role set + a single privileged read, or a benign tenant move on your
  own test objects) is enough; get go-ahead before anything that changes real state at scale.
- A field echoed in the response may be **read-only display**, not persisted — confirm with a re-read.

## Reporting Notes

State the exact endpoint + verb, the **injected property** (and nesting/casing that worked), evidence
it **persisted**, and the **impact** (privilege escalation / cross-tenant / business / downstream
chain). Classify as OWASP API3:2023 BOPLA / CWE-915.

---

Supporting files:
- `payloads/privileged_fields.txt` — privileged property names + `isadmin` variants + nested shapes (also the `arjun` mining list)
- `scripts/schema_diff.sh` — jq schema-diff + JS-bundle grep helpers

`mass-assignment-agent` reads this file first; if the surface is GraphQL, also
`../../protocols/graphql/README.md`. Heavy param mining runs on the VPS.
