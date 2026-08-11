---
name: cloud_storage_misconfig
description: Cloud storage bucket misconfiguration — AWS S3 (GCS/Azure similar): find/identify buckets, then test misconfigured list/read/download/write permissions, ACL read/write, missing file-type restrictions, and versioning with the aws CLI. Includes a compact "into the AWS account" escalation section (authorized only).
---

# Cloud Storage Bucket Misconfiguration (AWS S3 · GCS/Azure similar)

A bucket exposes objects, or accepts operations, from principals who shouldn't be allowed — a
missing/loose policy or ACL turning storage into a data leak, or a writable bucket into
defacement / supply-chain / permanent data loss. Primary focus: **AWS S3**; `cloud_enum` covers the
same tests on GCS and Azure. Organized from a provided source (Blackbird/Intigriti S3 guide +
HackTricks AWS).

**Prereq:** an active AWS account + the official `aws` CLI **configured**. Anonymous tests use
`--no-sign-request` (no creds sent). **Always verify impact before reporting — some buckets are
public by design.**

## Find & identify buckets

- **HTTP responses** (proxy history / JS): grep for `\.s3\.amazonaws\.com\/?` and the response
  headers `x-amz-bucket-region`, `x-amz-request-id`, `x-amz-id-2`.
- **Dorking**: `site:.s3.amazonaws.com "<company>"` — handled by `dorks-agent`
  (`reconnaissance/dorking/categories/s3_buckets.txt`).
- **Brute-forcing** bucket names from company keywords with `S3enum` / `cloud_enum` / `LazyS3`.
  Wordlist in `wordlists/bucket_keywords.txt`. **Heavy brute runs on the VPS** (see the VPS rule in
  `../../methodology/agent_tooling.md`).

## The 8 permission tests (aws CLI)

Replace `{BUCKET}` / keys; `--no-sign-request` = anonymous. Full commands in `scripts/s3_tests.sh`.

1. **List** — `aws s3 ls s3://{BUCKET} --no-sign-request`. (Newer buckets default list-*off*; a
   listing = misconfig.)
2. **Read object** — `aws s3api get-object --bucket {BUCKET} --key archive.zip ./OUT --no-sign-request`
   (per-object ACLs differ from the bucket — an object may be readable even if list is off).
3. **Download** — `aws s3 cp s3://{BUCKET}/file.txt ./ --no-sign-request`.
4. **Write** — `aws s3 cp marker.txt s3://{BUCKET}/marker-<random>.txt --no-sign-request`. **Use a
   non-trivial unique name** so you never overwrite a real object — write can overwrite (= delete)
   an existing file, and with versioning off that's **permanent data loss**. Prove write with the
   benign marker, then remove it.
5. **Read ACL** — `aws s3api get-bucket-acl --bucket {BUCKET} --no-sign-request` and
   `get-object-acl --bucket {BUCKET} --key index.html --no-sign-request`.
6. **Write ACL** — `aws s3api put-bucket-acl --bucket {BUCKET} --grant-full-control emailaddress={EMAIL} --no-sign-request`
   (grants an attacker full control). **Tip:** you often don't need to *change* the ACL — a read-ACL
   response's `Grants` shows if `AllUsers`/`AuthenticatedUsers` already have write, no destructive test needed.
7. **Missing file-type restrictions** — direct-to-S3 uploads frequently skip `s3:PutObject` content
   restrictions, so you can upload e.g. an **SVG → stored XSS** on the returned public URL. Test what
   content types the upload flow accepts.
8. **Versioning** — `aws s3api get-bucket-versioning --bucket {BUCKET} --no-sign-request`. Versioning
   *off* means any write/delete you (or an attacker) do is unrecoverable.

## Exploitation & Validation

- Confirm the bucket isn't **meant** to be public before reporting.
- Prove write with a **uniquely-named benign marker, then delete it** — never overwrite/destroy real
  objects (permanent loss if versioning is off).
- File-type: SVG/HTML upload → fetch the public URL → stored XSS proof.

## False Positives

- Buckets intentionally public (static-site assets, public downloads, CDNs).
- A correct `403`/`AccessDenied` (control working); region redirects / `PermanentRedirect`.
- Objects that look sensitive by name but are public by design — verify content + intent.

## Impact

Data leak (PII, secrets, backups, source); **write** → defacement or **supply-chain** (poisoning
served JS/assets), and permanent data loss when versioning is off; **stored XSS** via unrestricted
uploads; versioning/ACL leaks exposing deleted-but-retained objects. Severity by what's readable/
writable and how sensitive.

## Beyond the bucket — into the AWS account (authorized only)

A bucket/app foothold can lead into the AWS account. **This needs valid credentials and explicit
authorization — it's cloud-pentest scope, well beyond anonymous external bucket testing. Only with
permission.** Bug-bounty-relevant entry points and first steps:

- **Credential entry points**: leaked keys via GitHub/OSINT dorking; **SSRF → IMDSv2 metadata**
  (`169.254.169.254`, token flow) yielding role creds (cross-ref `../ssrf/`); LFI of
  `~/.aws/credentials`; Cognito.
- **Know what you hold**: `aws sts get-caller-identity` (account/ARN/user id); IMDSv2 token +
  instance-identity document on EC2. **Canary-token caution** — stolen keys may be tripwires; check
  before use.
- **Account tooling** (creds + auth required): `pacu` (exploitation framework), `ScoutSuite`/
  `prowler`/`CloudFox` (posture + attack paths), `PMapper`/`cloudsplaining` (IAM privesc graph),
  `cloudmapper`. Org takeover via the default `OrganizationAccountAccessRole` + `sts:AssumeRole`.
- (If we decide to grow this into a full AWS-account skill, it gets its own home — for now this is a
  pointer so the escalation path isn't lost.)

## Tools

- **Discovery/test**: `S3enum`, `cloud_enum` (S3 + GCS + Azure), `LazyS3`, `AWS Extender` (Burp),
  `nuclei` S3 templates. Heavy enumeration → VPS.
- **Proxy the aws CLI** (to inspect/replay via Caido/Burp): `export HTTPS_PROXY=http://localhost:8080`
  + trust the proxy cert via `AWS_CA_BUNDLE` (convert the DER cert to PEM); `--no-verify-ssl` only for
  controlled debugging.

## Reporting Notes

Exact **bucket name**, the exact **permission proven** (list/read/write/ACL/versioning), the CLI
command used, and a **benign proof** (uniquely-named marker you then removed) — never a destructive
action. Note whether the bucket is anonymous-accessible (`--no-sign-request`) or needs any auth.

---

Supporting files:
- `scripts/s3_tests.sh` — the 8 permission tests, parameterized (`aws` CLI)
- `wordlists/bucket_keywords.txt` — seed keywords for bucket-name brute-forcing

The tester agent reads this file first, then `../../methodology/agent_tooling.md`. Heavy bucket-name
brute-forcing runs on the VPS.
