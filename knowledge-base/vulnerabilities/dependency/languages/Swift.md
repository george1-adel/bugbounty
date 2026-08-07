# Swift Dependency Analysis & SCA

Guidance for auditing Swift (iOS / macOS / Server-side Swift) dependencies.

---

## 📄 Manifest & Lockfiles
- `Package.swift` / `Package.resolved` (Swift Package Manager)
- `Podfile` / `Podfile.lock` (CocoaPods)
- `Cartfile` / `Cartfile.resolved` (Carthage)

## 🔎 Common Auditing Tools
- `swift package audit` / `CocoaPods-Keys`

## ⚠️ High Impact Attack Vectors
- Outdated networking/crypto libraries (`Alamofire`, `Starscream`).
- Dependency confusion in enterprise private CocoaPods specs repositories.
