# Rust Dependency Analysis & SCA

Guidance for auditing Rust crates and Cargo dependencies.

---

## 📄 Manifest & Lockfiles
- `Cargo.toml`
- `Cargo.lock`

## 🔎 Common Auditing Tools
- `cargo audit` / `cargo-deny`

## ⚠️ High Impact Attack Vectors
- Memory safety bugs in `unsafe` blocks within third-party crates.
- C bindings (`-sys` crates) containing unpatched C/C++ CVEs.
