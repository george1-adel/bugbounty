# Go Dependency Analysis & SCA

Guidance for auditing Go applications and modules for known vulnerabilities.

---

## 📄 Manifest & Lockfiles
- `go.mod`
- `go.sum`

## 🔎 Common Auditing Tools
- `govulncheck` / `nancy`

## ⚠️ High Impact Attack Vectors
- Vulnerable third-party Go packages (crypto, web servers, parsing libraries).
- Module path confusion & GOPROXY manipulation.
