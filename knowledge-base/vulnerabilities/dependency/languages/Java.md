# Java Dependency Analysis & SCA

Guidance for auditing Java (JVM) applications for known CVEs and supply chain risks.

---

## 📄 Manifest & Lockfiles
- `pom.xml` (Maven)
- `build.gradle` / `build.gradle.kts` (Gradle)

## 🔎 Common Auditing Tools
- `OWASP Dependency-Check` / `Snyk` / `Dependency-Track`

## ⚠️ High Impact Attack Vectors
- Remote Code Execution via Logging / Parsing Libraries (`Log4j` Log4Shell, `Jackson-databind`, `Fastjson`).
- Expression Language Injection (`Spring Expression Language (SpEL)`, `OGNL` in Struts).
- JNDI / RMI Insecure Lookups.
