# Archive (ZIP/TAR) attack recipes

## Zip Slip

Craft a ZIP entry whose filename contains a traversal path, so a naive extractor writes outside
the intended directory: an entry named `../../tmp/shell.php` inside an otherwise normal-looking
archive.

## Symlink abuse

```bash
ln -s ../../../etc/passwd symindex.txt
zip --symlinks test.zip symindex.txt
```
If the server extracts and later reads/serves the symlink target, this is a read primitive; if it
extracts and later *writes through* an uploaded symlink, it can be a write primitive.

## Automated ZIP path traversal (evilarc)

```bash
python2 evilarc.py -o unix -d 5 -p /var/www/html/ shell.php
```
`evilarc` builds the traversal-laden archive for you rather than hand-crafting entry names.

## Tar permission abuse

Build a tar where the parent directory is restrictive (`chmod 300`) but a subdirectory is
permissive (`chmod 700`) and contains symlinks — some extraction logic that checks top-level
permissions before recursing can be fooled into extracting the permissive subdirectory's symlinks
without re-checking.

## ZIP NUL-byte filename smuggling

Exploits a validator/extractor disagreement about where a filename ends:

1. Create a file named `shell.php..pdf` and zip it normally.
2. Open the ZIP in a hex editor. Find the byte immediately following `.php` in the filename.
3. Change that byte to `0x00` in **both** the local file header *and* the central directory entry
   (both must be patched — they're independent copies of the filename in the ZIP format).
4. Result: a validator reading the filename as a C-string sees `shell.php` truncated at the NUL —
   actually it depends on which side reads which copy; in practice the goal is that the
   *validator* sees the safe-looking `shell.php...pdf`-ish name while the *extractor* writes
   `shell.php`. Verify empirically against the specific target's ZIP library, this is
   library-dependent.

## Stacked/concatenated ZIPs

```bash
cat benign.zip evil.zip > combined.zip
```
Exploits the fact that ZIP central directories are read from the *end* of the file, so different
parsers can legitimately disagree about which archive's contents are authoritative. If the
validator inspects one archive's central directory and the extractor honors the other's, a
malicious payload can ride through validation hidden in the archive the validator never actually
looked at.

## LFI via the `zip://` wrapper

Once *any* file (even indirectly, inside a ZIP) lands somewhere the app can reference, some
LFI-vulnerable endpoints can pull a specific entry directly out of it without a separate
extraction step:
```
page=zip://path/to/uploaded/file.zip%23shell.php
```
(`%23` is a URL-encoded `#`, which the wrapper uses to separate the archive path from the
in-archive entry path.)
