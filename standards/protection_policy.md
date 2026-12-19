# Protection policy v1.0

See the access classes in AGENTS.md. Existing standards require a dated proposal
with exact paths, rationale, diff, and impact. Apply only the specifically
authorized change in a working branch. Update the version and changelog.
A real author review is required before merge. Changes invalidate affected
draft approvals. Approved versions stay immutable and new versions use
`publications/<ID>-v<N>/`.

The author independently approves the plan and the final package. Each record
binds author, actual UTC timestamp, decision reference, content hash, input
hash and canonical standards hash. Record it only from a real author decision.
A local record is a claim checked against data and policy. Author identity and
authority are established by trusted OS/GitHub access and independent review.
There is no override for required review or approvals.

The local guard checks protected additions, changes, deletions and renames.
A hook is an optional additional check. CI must use base policy when evaluating
a PR, inspect proposed commits for image blobs and protect base-approved
editions. Author review, required status checks, stale approval dismissal,
no bypass and no force-push/delete are GitHub configuration requirements.
Run candidate code under minimal permissions and without secrets. GitHub
configuration and the local hook need actual activation and verification.

Mount input read-only or grant the Editorial account read access only.
Author-owned standards should be writable only by the author in a trusted
environment. A shared Unix account provides no independent identity boundary.
Keep author credentials outside Editorial.

Per-image limit is 1,000,000 bytes inclusive. Check contents and measured
size for all standard, tracked, staged and published images. Ordinary Git
stores final images and references. No LFS or embedding to bypass validation.
Original images stay in ignored work or system temp and are kept intact.
