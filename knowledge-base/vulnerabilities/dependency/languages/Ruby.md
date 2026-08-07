# Ruby Dependency Analysis & SCA

Guidance for auditing Ruby and Ruby on Rails applications for dependency vulnerabilities.

---

## 📄 Manifest & Lockfiles
- `Gemfile`
- `Gemfile.lock`

## 🔎 Common Auditing Tools
- `bundler-audit` / `brakeman`

## ⚠️ High Impact Attack Vectors
- Unsafe YAML loading (`YAML.load` vs `YAML.safe_load`).
- ActionPack / ActiveSupport vulnerability chains in Ruby on Rails.
- RubyGems package confusion.
