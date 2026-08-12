# <COMPANY> — Cloud Assets

> Buckets, blobs, containers, and functions, with their **observed** access state — what a request
> actually returned, never what the configuration implies.
>
> Candidates come from `dorks-agent` (the `s3_buckets` category), from S3/GCS/Azure references
> recon spots in HTTP responses and JS bundles, and from `cloud-storage-agent`'s own enumeration.
> Testing is `cloud-storage-agent`
> (`knowledge-base/vulnerabilities/cloud_storage_misconfig/`).

| asset | type | provider | access (observed) | evidence_ptr | notes | source |
|---|---|---|---|---|---|---|
| | | | | | | |

`access (observed)` = `list` · `read` · `write` · `acl-read` · `acl-write` · `denied` · `not-checked`
— each one separately. A bucket that lists but does not read is a different finding from one that
writes, and collapsing them into "misconfigured" loses the severity.

## Confirm the bucket is the target's before testing it

**A bucket name containing the company's name is not proof the company owns it.** Bucket namespaces
are global and squatting on a brand name is trivial. Establish ownership — content that is
unmistakably the target's, a reference from an in-scope host, a CNAME from an in-scope domain —
before sending anything at it. Testing someone else's bucket is testing a stranger's
infrastructure, and it is not covered by this program's authorization.

Record the ownership basis for every row:

| asset | ownership basis | confident? |
|---|---|---|
| | | |

## Write access — stop and ask

A writable bucket is high severity and demonstrating it means **modifying someone else's storage**.
The rules of engagement say do not manipulate or destroy data. The proof is a single
uniquely-named, harmless, immediately-removed object — and on most programs it is worth asking the
user before doing even that. Never overwrite an existing object to prove write access.

## Metadata / SSRF pivot

> If an SSRF primitive turns up anywhere, the cloud provider here decides which metadata endpoint
> is worth trying, and whether IMDSv2 blocks the simple version.

- **Provider(s) in use:** <>
- **Metadata endpoint:** <>
- **Noted for:** <which SSRF candidate in `hypotheses.md`>

## Functions / serverless

| asset | trigger | publicly invocable? | notes |
|---|---|---|---|
| | | | |
