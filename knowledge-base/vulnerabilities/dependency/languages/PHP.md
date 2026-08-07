# PHP Dependency Analysis & SCA

Guidance for auditing PHP applications and Composer ecosystems for known CVEs.

---

## 📄 Manifest & Lockfiles
- `composer.json`
- `composer.lock`

## 🔎 Common Auditing Tools
- `local-php-security-checker` / `composer audit`

## ⚠️ High Impact Attack Vectors
- PHP Object Injection via insecure `unserialize()` in vendor packages.
- RCE / File Read in popular frameworks (`Laravel`, `Symfony`).
- Packagist typosquatting and compromised maintainer accounts.
