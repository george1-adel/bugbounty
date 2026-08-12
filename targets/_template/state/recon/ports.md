# <COMPANY> — Open Ports / Services

> One row per open port. Sourced from `shodan-agent` (passive) wherever possible.
> Raw output: VPS `~/hunt/<company>/raw/ports/`.

| host | ip | port | proto | service | version | notes | source |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## Passive first

Shodan already knows what is listening. Prefer its data over an active sweep: it is free of
traffic, free of rate-limit risk, and free of the "no automated scanners" clause most programs
carry (`SCOPE.md` → Rules of engagement).

If an active check is genuinely needed, it runs **on the VPS**, low-and-slow, against in-scope
hosts only, and never as a broad sweep.

## Non-standard HTTP ports

> An application on `:8080`, `:8443`, or `:9000` is often a management interface, a staging copy,
> or something that predates the current edge — and it is frequently not behind the WAF that
> protects `:443`. These are worth more than the rest of this file.

| host:port | what it serves | behind the edge? | in scope? |
|---|---|---|---|
| | | | |

## Services worth a second look

- **Management / admin interfaces** exposed to the internet → `bfla-agent`,
  `auth-bypass-agent`, and `technology-agent` if the product has a knowledge folder
- **Databases, caches, message queues** answering unauthenticated → high impact, but check
  `SCOPE.md` first: many web programs exclude infrastructure entirely
- **Dev/debug ports** — anything that looks like a debugger, a metrics endpoint, or a build agent

| host:port | service | why it is interesting | routed to |
|---|---|---|---|
| | | | |

## Do not

- Do not port-scan a netblock because a host in it is in scope — scope lists hosts.
- Do not probe a service into instability. **No DoS** is a hard limit, and a fragile service
  reached carelessly is the fastest way to end an engagement.
- Do not report an open port on its own. Almost every program excludes "open ports without an
  exploitable PoC".
