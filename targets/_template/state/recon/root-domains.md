# <COMPANY> — Root Domains

> One row per apex, and **every row carries its own evidence**. Unproven candidates stay in
> `target.md` under owned brands/acquisitions; an apex reaches this file only once the ownership
> check has actually been run.
>
> A domain is not a root because it has the company's name in it. `example.net` can be owned and
> out of scope, and an unrelated-looking apex can be authorized.

## Ownership and scope are different questions

`SCOPE.md` decides what may be touched. It says nothing about who owns a domain, and ownership says
nothing about authorization. **Answer both, separately, for every row** — an owned apex that is not
on the scope list is still out of scope, and touching it is the same violation as touching a
stranger's.

`evidence` names the source **and the date**. An undated source is not evidence: ownership expires,
and marketing pages lag divestitures by months. Where sources disagree, set `ownership` to
`unresolved`, put the check that would settle it in `notes`, and **do not average two sources or
drop the row**.

| apex | ownership | scope_status | evidence (source + date) | proves | confidence | notes |
|---|---|---|---|---|---|---|
| | | | | | | |

<!-- ownership:    owned | divested | third-party | unresolved
     scope_status: in-scope | out-of-scope | not-listed | unknown
     confidence:   observed (you checked WHOIS/TLS/registry yourself)
                 | reported (a source said so)
                 | inferred (shared infrastructure, naming, certificate reuse)
     proves:       say what the source actually establishes — "authorization, not ownership",
                   "registration control", "ownership as of that date". They are not the same claim. -->

## Unresolved — do not touch

> Every apex where sources conflicted or nothing was found, each with the specific check that would
> settle it. An omitted apex looks examined; an unresolved one is honest.

- <apex · what conflicts · what would settle it>

## Excluded

> Divested, third-party, or named out of scope. **Kept, not deleted** — this is what stops the same
> apex being re-investigated next month, and what explains why an obvious-looking asset was skipped.

- <apex · why · source + date>

## Not listed in scope

> Apexes that are demonstrably owned but do not appear on the program's asset list. These are not
> targets. They are worth recording once, because the right move is to **ask whether scope should
> be updated** — a `SCOPE.md` edit on the user's instruction — not to test them.

- <apex · evidence of ownership · asked? <yes/no/date>>
