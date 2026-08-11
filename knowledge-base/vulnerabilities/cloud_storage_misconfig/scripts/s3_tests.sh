#!/usr/bin/env bash
# AWS S3 bucket misconfiguration tests. Source: Blackbird/Intigriti S3 guide.
# --no-sign-request = anonymous (no creds). ALWAYS verify impact — some buckets are public by design.
# Usage: BUCKET=example-bucket ./s3_tests.sh   (set EMAIL/KEY as needed)
set -u
BUCKET="${BUCKET:?set BUCKET=<name>}"
KEY="${KEY:-index.html}"          # an object key to probe
EMAIL="${EMAIL:-attacker@example.com}"
RAND="marker-$(head -c8 /dev/urandom | od -An -tx1 | tr -d ' \n')"

echo "== 1) list =="
aws s3 ls "s3://$BUCKET" --no-sign-request

echo "== 2) read object ($KEY) =="
aws s3api get-object --bucket "$BUCKET" --key "$KEY" ./"$KEY.out" --no-sign-request

echo "== 3) download ($KEY) =="
aws s3 cp "s3://$BUCKET/$KEY" ./ --no-sign-request

echo "== 5) read bucket ACL (check Grants for AllUsers/AuthenticatedUsers) =="
aws s3api get-bucket-acl --bucket "$BUCKET" --no-sign-request
echo "-- object ACL ($KEY) --"
aws s3api get-object-acl --bucket "$BUCKET" --key "$KEY" --no-sign-request

echo "== 8) versioning =="
aws s3api get-bucket-versioning --bucket "$BUCKET" --no-sign-request

# --- WRITE tests: only with a UNIQUE benign name; remove after. Never overwrite real objects. ---
echo "== 4) write (benign unique marker) =="
echo "authorized-test $RAND" > "/tmp/$RAND.txt"
if aws s3 cp "/tmp/$RAND.txt" "s3://$BUCKET/$RAND.txt" --no-sign-request; then
  echo "[+] WRITE succeeded — cleaning up"
  aws s3 rm "s3://$BUCKET/$RAND.txt" --no-sign-request
fi

echo "== 6) write ACL (grant test — prefer reading Grants above instead of running this) =="
echo "# aws s3api put-bucket-acl --bucket $BUCKET --grant-full-control emailaddress=$EMAIL --no-sign-request"

# 7) missing file-type restrictions -> test the app's upload flow (SVG -> stored XSS on public URL);
#    that's exercised against the upload endpoint, not a bucket CLI call.
