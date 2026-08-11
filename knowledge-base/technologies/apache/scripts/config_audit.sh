#!/usr/bin/env bash
# White-box Apache config audit (when config/source is available). Source: HackTricks recent-notes.
D="${1:-/etc/apache2 /usr/local/apache2/conf}"
echo "== PHP handler mappings (AddType is the risky legacy one; prefer SetHandler) =="
grep -RInE 'AddType\s+application/x-httpd-php|AddType\s+.*x-httpd|AddHandler|SetHandler' $D 2>/dev/null
echo "== reverse-proxy captures reflected into backend (request splitting / SSRF) =="
grep -RInE 'RewriteRule.*\[.*P.*\]|ProxyPassMatch|SetHandler\s+"?proxy:' $D 2>/dev/null
echo "== re-enabled dangerous rewrite flags (2.4.60+) =="
grep -RInE 'UnsafeAllow3F|UnsafePrefixStat' $D 2>/dev/null
echo "== RewriteCond expr (all-true bug on exactly 2.4.64) =="
grep -RIn 'RewriteCond expr' $D 2>/dev/null
echo "== AllowOverride / AllowEncodedSlashes / MergeSlashes (.htaccess & Windows UNC) =="
grep -RInE 'AllowOverride|AllowEncodedSlashes|MergeSlashes' $D 2>/dev/null
echo "== which PHP handler/module is enabled =="
grep -R -B1 "httpd-php" $D 2>/dev/null
