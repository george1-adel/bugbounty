# Attack Surface — `*.seagroup.com` (Sea / HackerOne "Sea")

Scope: `*.seagroup.com` ONLY. Recon date: 2026-08-10. Sources: dnsx (399 hosts), httpx
(first-hop, no redirect follow for classification), Wayback CDX + waybackurls (2014 historical
URLs). Full deduped raw corpus: `state/recon/paths_dedup.txt` (1962 host/paths). Per-function
splits under `state/attack-surface/<function>/urls.txt`.

## KEY STRUCTURAL FACT — read first
`*.seagroup.com` is a **redirect / edge tier**, not where the apps live. Every live host
first-hop **301/302/307-redirects to an OFF-SCOPE origin** (`*.sea.com`, `seatalk.io`,
`*.workatsea.com`, `shopee.com`, Google SSO). The redirect target is chosen by **Host-header
routing** at the edge. Almost no application HTML is served directly on an in-scope hostname.
So "endpoints" below are: (a) the in-scope edge/redirect hosts themselves, (b) hosts returning
errors/behind-auth directly on seagroup.com, and (c) historical paths that were once served on
in-scope hostnames (many hosts now NXDOMAIN = decommissioned).

Legend: [LIVE]=responds now · [REDIR→offscope]=redirects out of scope · [DEAD]=NXDOMAIN now
(archive-only) · [RESOLVE/NO-HTTP]=DNS resolves to Sea IP but no public HTTP (internal/VPN).

---

## auth-sso  (login / OAuth / `next=` redirect surface)
- keystats.seagroup.com/login/login/            [REDIR→offscope] (Django login, `?next=`)
- shopee.keystats.seagroup.com/login/google-oauth2/  [REDIR→offscope] (`?next=/admin/`)
- people.seagroup.com/login/google-oauth2/       [REDIR→offscope] (`?next=`)
- leaveapp.seagroup.com/login/google-oauth2/     [REDIR→offscope] (`?next=`)
- dinner.seagroup.com/login/google-oauth2/       [DEAD] (`?next=`)
- labstats.seagroup.com/login/login/             [DEAD] (`?next=`)
- rvpn.seagroup.com/login  ,  /login/google      [RESOLVE/NO-HTTP] (remote-VPN portal)
- intranet.seagroup.com/                         [LIVE→Google SSO] (302 accounts.google.com)
- career.seagroup.com/login , /th/login          [DEAD]
- test.portal.hris.seagroup.com/admin/login      [RESOLVE/NO-HTTP]
Pattern: Python-social-auth `login/google-oauth2/?next=` recurs on many hosts → open-redirect /
OAuth-return-URL surface (see leads).

## app-downloads  (signed download / IDOR API)
- app.seagroup.com/                                                    [REDIR→app.sea.com]
- app.seagroup.com/app/download/{id}          e.g. /app/download/17    (numeric id → IDOR shape)
- app.seagroup.com/api/v1/download/appsea/live/package/{uuid}.apk?crid=&exp=&pid=&signature=
- app.seagroup.com/downloads/{token}/{file}.apk
- app.seagroup.com/robots.txt
Signed-URL params: `signature`, `exp`, `pid`, `crid` → signature-bypass / expiry / IDOR shape.

## transify  (i18n resource API — IDOR / path traversal)
- transify.seagroup.com/                                               [REDIR→transify.sea.com]
- transify.seagroup.com/api/resources
- transify.seagroup.com/api/resources/{id}/languagestoken/{n}/export/json   e.g. 1862/…/4/…
- transify.seagroup.com/resources/{id}/@REGIONjson/download?prefix=    e.g. 840  (`prefix=` → traversal)
- transify.seagroup.com/robots.txt

## keystats  (analytics dashboards — all now redirect off-scope; one dead test API)
- keystats.seagroup.com/                          [REDIR→keystats.sea.com]
- {airpay,foody,games,money,shopee,ultimate}.keystats.seagroup.com/   [REDIR→*.keystats.sea.com]
- ocha.keystats.seagroup.com/                      [LIVE 502 earlier / now REDIR]
- shopee.keystats.seagroup.com/admin               [REDIR→offscope]
- test.games.keystats.seagroup.com:8888/api/{daily,dashboard,meta/{id},realtime/{id}/{id}}  [DEAD]
- test.games.keystats.seagroup.com:8888/api-docs   [DEAD]

## career-legacy  (careers portal — DECOMMISSIONED, archive-only)
- career.seagroup.com/search?keyword=&level=&location_id=&team_id=     [DEAD] (search params)
- career.seagroup.com/sg/partial/job/?param=                          [DEAD]
- career.seagroup.com/sg/about-garena?param= , /sg/programs?param=     [DEAD]
- career.seagroup.com/th/ajax-application                             [DEAD] (application submit)
- career.seagroup.com/teams                                           [DEAD]
- imap.career.seagroup.com/admin                                      [DEAD]
(422 mostly-static entries in career-legacy/urls.txt; host is NXDOMAIN now.)

## cdn-assets  (investor-relations / media static — public)
- cdn.seagroup.com/                                [REDIR→cdn.sea.com]
- cdn.seagroup.com/webmain/static/resource/seagroup/{governance,press,infographic,presentation,mediaresource}/*.pdf|*.zip
(66 entries in cdn-assets/urls.txt — public IR documents, low security value.)

## admin-monitor  (monitoring / admin — mostly dead or no-HTTP)
- admin.seatalk.seagroup.com/ , /robots.txt        [DEAD]
- api-docscdnportal.monitor.seagroup.com/robots.txt   [RESOLVE/NO-HTTP]
- {isc.15,support.yong1840.1,web18933.12}.monitor.seagroup.com/robots.txt   [DEAD]

## error-hosts  (serve directly on seagroup.com — behind-auth / misconfig)
- oa.qa.seatalk.seagroup.com/        302 (redirect)         [LIVE]
- sos.seatalk.seagroup.com/          301/403               [LIVE]
- seatalk.hris.seagroup.com/         404 (OpenResty)        [LIVE]
- email.mg2.seagroup.com/            404 (Mailgun CNAME)    [LIVE]
- email.smtp.cit.seagroup.com/       404 (Mailgun CNAME)    [LIVE]
- ocha.keystats.seagroup.com/        502 Bad Gateway        [LIVE]
- tracking.mg.seagroup.com/          503 (Infobip CNAME)    [LIVE]
- portal.hris.seagroup.com/          cert-mismatch → Shopee [LIVE]

## takeover
- ithelpcenter.seagroup.com  → CNAME ithelpcenter.seagroup.com.00d2w000007pzufeao.live.siteforce.com
  → target NXDOMAIN (Salesforce Experience/Site unprovisioned) → SUBDOMAIN TAKEOVER candidate.

## redirect-edge (the live app faces — all redirect to OFF-SCOPE origins)
app, appraisal, attendance, expense, finportal, it-center, learning, leaveapp, money.keystats,
oa.seatalk, people, project, purchase, review, seamap, seatalk, transify, updatepay, www,
+ the keystats.* family → each 30x to its `*.sea.com` / `seatalk.io` / `workatsea.com` counterpart.
The in-scope testable behavior here is the EDGE (Host-based redirect routing), not the app.
