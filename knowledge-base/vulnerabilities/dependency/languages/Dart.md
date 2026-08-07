# Dart Dependency Analysis & SCA

Guidance for auditing Dart & Flutter applications for package vulnerabilities.

---

## 📄 Manifest & Lockfiles
- `pubspec.yaml`
- `pubspec.lock`

## 🔎 Common Auditing Tools
- `dart pub outdated` / `flutter pub outdated`

## ⚠️ High Impact Attack Vectors
- Outdated Flutter plugins with native Android/iOS security vulnerabilities.
- Insecure HTTP/WebSockets handling in Pub packages.
