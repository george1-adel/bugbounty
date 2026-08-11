---
name: cloud_storage_misconfig
description: Cloud storage bucket misconfiguration — AWS S3 (and later GCS / Azure Blob): finding/identifying buckets, then testing misconfigured list/read/download/write permissions, ACLs, missing file-type restrictions, and versioning. Structure ready; methodology to be filled from a provided source.
---

# Cloud Storage Bucket Misconfiguration (AWS S3 / GCS / Azure Blob)

A cloud storage bucket exposes objects, or accepts operations, to principals who shouldn't be
allowed — a missing/loose access policy or ACL turning storage into a data leak or a
write/defacement/supply-chain foothold. Focus for now: **AWS S3**; the same shape applies to GCS and
Azure Blob (add those as sections when their content lands).

> **Skeleton — to be filled from a provided source** (e.g. the Blackbird S3 guide). Replace the
> bracketed sections with the translated methodology. Bucket *discovery* also gets a dork category
> in `dorks-agent` (`reconnaissance/dorking/categories/s3_buckets.txt`).

## Attack Surface

[Where buckets show up and how to find/identify them: S3 references in HTTP responses
(`*.s3.amazonaws.com`, `s3://`), dorking (`site:.s3.amazonaws.com "company"`), brute-forcing bucket
names, subdomain/CNAME hints. Which of these apply and how.]

## Detection Techniques

[The permission tests, in order — the source's 8: (1) misconfigured list, (2) read, (3) download,
(4) write permissions; (5) read + (6) write on ACLs; (7) missing file-type restrictions; (8) S3
versioning. What request/CLI proves each.]

## Exploitation & Validation

[How to prove each misconfig safely with the `aws` CLI / `curl` (authenticated with your own creds
and `--no-sign-request` for anonymous tests), what counts as sufficient evidence, and where to stop
— e.g. never destroy/overwrite real objects; upload a benign marker to prove write, then remove it.]

## False Positives

[Buckets intentionally public (static site assets, public downloads); a 403 that's actually correct;
region/redirect quirks; objects that look sensitive but are public by design.]

## Impact

[Data leak (PII/secrets/backups), write → defacement or supply-chain (poisoning served JS/assets),
versioning exposing deleted-but-retained sensitive objects. Severity by what's exposed/writable.]

## Reporting Notes

[Exact bucket name, the exact permission proven (list/read/write/ACL/version), the CLI/request used,
and a benign proof — no destructive actions.]

---

Supporting files for this class live alongside this README:
- `wordlists/` — bucket-name permutations/wordlists for brute-forcing
- `payloads/` — n/a mostly; any request/policy templates
- `scripts/` — `aws` CLI / `curl` helpers for the 8 permission tests

The tester agent for this class reads this file first, then `../../methodology/agent_tooling.md`.
Heavy brute-forcing of bucket names runs on the VPS (see the VPS rule).
