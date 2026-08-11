---
name: wordpress
description: WordPress (CMS). technology-agent is pointed here when recon fingerprints WordPress. Covers version/plugin/theme/user enumeration, XML-RPC abuse (brute + 2FA bypass + pingback SSRF), REST/oEmbed SSRF, the recurring plugin/theme vulnerability PATTERNS (unauth wp_ajax_nopriv, permission_callback __return_true, nonce≠authz, trusted-header/cookie identity, unsanitized SQL/path sinks) with real CVE PoCs, and RCE paths (theme editor, plugin upload, XSS→RCE).
---

# WordPress (CMS)

WordPress runs a huge fraction of the web, and **most WordPress bugs are in plugins/themes**, not
core — they're application-specific auth/logic bugs that look like benign traffic to a generic WAF.
So the highest-yield work is: fingerprint core + **every plugin/theme and its version**, then map each
plugin's `admin-ajax.php` / REST / direct-PHP surface against the **recurring vulnerability patterns**
below. Organized from HackTricks. **Check capabilities, not role names** (plugins redefine them).

## Fingerprint / version

- **Core version**: `/readme.html`, `/license.txt`, the `<meta name="generator" content="WordPress x.y">`
  tag, and `?ver=` query strings on enqueued CSS/JS. `/wp-sitemap.xml` (≥5.5) lists public content.
- **Plugins/themes + versions**: grep the homepage for `wp-content/plugins/<name>/...?ver=` and
  `wp-content/themes/<name>/...?ver=`; confirm with `readme.txt` under each plugin dir. **Version gates
  every plugin CVE** — pin it.
- Login paths: `/wp-login.php`, `/wp-admin/`, `/xmlrpc.php`, REST at `/wp-json/`.

## Enumeration

- **Users** — `?author=1..N` (200/30x = valid → redirects to `/author/<login>/`; 400 = invalid);
  `GET /wp-json/wp/v2/users` (unauth user list on many sites); `GET /wp-json/oembed/1.0/embed?url=<post>`
  (users who've posted); `/wp-json/wp/v2/pages` can leak IPs; `/wp-login.php` gives a **different error**
  for a valid vs invalid username. Script in `scripts/enum.sh`.
- **Plugins/themes** — passive grep first, then active with `wpscan`/wordlists (respect rate limits).

## XML-RPC (`/xmlrpc.php`) — if enabled

```xml
<methodCall><methodName>system.listMethods</methodName><params></params></methodCall>
```
- **Credential brute** via `wp.getUsersBlogs` / `wp.getCategories` / `metaWeblog.getUsersBlogs`
  (`"Incorrect username or password"` in a 200 = invalid). **`system.multicall`** packs many guesses
  in one request → fast brute (and evades naive rate limits).
- **2FA bypass** — XML-RPC is machine-oriented and doesn't do 2FA; valid creds behind a 2FA'd
  `/wp-login.php` can often still log in via XML-RPC (and reach RCE).
- **`pingback.ping` → SSRF / port-scan / reflected-DDoS** — make the server fetch an attacker URL
  (`faultCode` deltas hint open ports; compare controlled open/closed to avoid FPs).
- **`wp.uploadFile`** — with creds + capability, upload media (returns the path).
- Payloads in `payloads/xmlrpc.txt`.

## SSRF (REST/oEmbed)

- **`/wp-json/oembed/1.0/proxy?url=<collab>`** — server-side fetch (modern core routes through
  `wp_safe_remote_get()` with validation; reachability depends on version/nonce/allowlist).
- **`pingback.ping`** (above). Confirm OOB with `interactsh`.

## The recurring plugin/theme vulnerability patterns (the core value)

Most WP bounties are one of these. For each: find the handler, hit it **unauth first**, clean payloads.

1. **`wp_ajax_nopriv_*` = unauthenticated** — a plugin registers
   `add_action('wp_ajax_nopriv_<x>', ...)` and forgets `current_user_can()`/`check_ajax_referer()` →
   any visitor reaches it at `/wp-admin/admin-ajax.php?action=<x>`. *(e.g. Litho theme unauth
   **arbitrary file deletion** — `fontfamily=../../../wp-config.php` → deletes wp-config.)*
2. **REST `permission_callback => '__return_true'`** — a `register_rest_route` with no auth →
   privileged action for anyone at `/wp-json/<ns>/<route>`.
3. **Nonce ≠ authorization** — code treats a passing nonce as permission and skips
   `current_user_can()`. Nonces are CSRF tokens only; they're often **leaked in a public page's HTML**
   (shortcode pages, admin pages a Subscriber can open). *(e.g. FunnelKit unauth **plugin install→RCE**;
   Motors theme Subscriber-nonce → **plugin install→RCE**; WP Job Portal nonce from `[wpjobportal_my_resumes]`
   → unauth **SQLi** & **arbitrary file download** of wp-config.)*
4. **Trusted-header / client identity → impersonation** — a plugin sets the current user from a
   client-controlled header/cookie/param. *(WooCommerce Payments ≤5.6.1: `X-Wcpay-Platform-Checkout-User: 1`
   → `POST /wp-json/wp/v2/users {"roles":["administrator"]}` creates an admin; Service Finder ≤6.1:
   `GET /?switch_back=1` + `Cookie: original_user_id=1` → `wp_set_auth_cookie` as UID 1; Jobmonster
   social-login fallback: `action=<x>&using=bogus&id=admin@site` → auth cookie as that email;
   OttoKit/SureTriggers: mint a REST connection-key from a username → create admin.)*
5. **Direct PHP file access** — a plugin file that does sensitive work when requested directly
   (`/wp-content/plugins/<p>/<file>.php`) without bootstrapping WP authz.
6. **Unsanitized input → sink** — user input concatenated into SQL (`$wpdb->query` w/o `prepare`),
   a filesystem path (LFI/traversal/delete), or `include()`. *(Depicter ≤3.6.1 unauth SQLi via `s`;
   WP Job Portal SQLi via `parentid`; Kubio ≤2.5.1 unauth **LFI** via `__kubio-site-edit-iframe-classic-template=../../wp-config.php`.)*
7. **Stale-role restoration / broken authz** — "view as role" restores saved roles from
   `$_REQUEST['reset-for']` without a capability check → privilege escalation *(ASE ≤7.6.2.1)*.

Concrete PoCs for all of these in `payloads/plugin_cve_patterns.txt`. **Detection heuristics** (when
source is available): grep for `wp_ajax_nopriv_`, `permission_callback' => '__return_true'`,
`wp_set_auth_cookie`/`wp_set_current_user` fed by request data, `$wpdb->query`/`get_results` with
concatenated `$_GET/$_POST/$_REQUEST`, and filesystem helpers (`unlink`/`$wp_filesystem->delete`) after
a nopriv hook.

## RCE paths

- **Theme/Plugin editor** (admin creds) — Appearance→Theme Editor→`404.php`, paste a PHP shell, request
  `/wp-content/themes/<theme>/404.php`.
- **Malicious plugin upload** (admin) — upload a PHP-backdoor plugin ZIP; or a known-vuln plugin (MSF
  `exploit/unix/webapp/wp_admin_shell_upload`).
- **XML-RPC + valid creds** (2FA bypass) → admin → editor/plugin RCE.
- **XSS → RCE** — `WPXStrike` (create user / edit plugin/theme). **XSS2Shell** (core ≤ the Aug-2026
  backport, fixed **7.0.3**): a pre-auth `wp-login.php` **parser-differential XSS** (`< area ...` —
  whitespace after `<` significant) chained via DOM-clobbering (`ajaxurl`) + SOME + Application-Password
  approval → authenticated REST → plugin ZIP upload → PHP. Version string alone is insufficient — verify
  the backport is installed. PoC form in `payloads/plugin_cve_patterns.txt`.

## Post-exploitation (authenticated / DB access)

```bash
mysql -u <u> -p<p> -h localhost -e "use wordpress;select concat_ws(':',user_login,user_pass) from wp_users;"
mysql -u <u> -p<p> -h localhost -e "use wordpress;UPDATE wp_users SET user_pass=MD5('x') WHERE ID=1;"
```

## Tools

- **`wpscan`** (on the VPS) — core/plugin/theme/user enumeration + vuln DB (needs a free API token for
  vuln data; store it like other creds): `wpscan --url https://t --rua -e ap,at,tt,u --api-token <T>`;
  add `-U <user> -P <wordlist>` for authorized password tests (respect rate limits → VPS).
- `nuclei` WordPress templates; `cmsmap`. **Heavy enumeration/brute runs on the VPS, low-and-slow.**

## WAF / false positives / scope

- WP plugin logic bugs look benign — target **plugin-specific endpoints with clean payloads**
  (`admin-ajax.php?action=`, `wp-json/<ns>/<route>`, direct file handlers), **unauth paths first**.
- A `?author=N` redirect or a `wp-json/users` list is enumeration, not a vuln by itself. XML-RPC
  pingback/wp-cron **DoS** and password brute: authorized + rate-limited only; never run a real DoS.

---

Supporting files:
- `wordlists/paths.txt` — login paths, key files, wp-json endpoints
- `payloads/xmlrpc.txt` — system.listMethods / getUsersBlogs brute / multicall / pingback / uploadFile
- `payloads/plugin_cve_patterns.txt` — concrete PoCs for the recurring patterns (real plugin/theme CVEs)
- `scripts/enum.sh` — user (`?author`/`wp-json`) + version + plugin/theme enumeration

`technology-agent` reads this file first (recon fingerprints WordPress → dispatch). Heavy runs on the VPS.
