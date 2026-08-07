# Python Dependency Analysis & SCA

Guidance for auditing Python applications and environments for known CVEs and supply chain risks.

---

## 📄 Manifest & Lockfiles
- `requirements.txt` / `setup.py` / `pyproject.toml`
- `Pipfile.lock` / `poetry.lock`

## 🔎 Common Auditing Tools
- `pip-audit` / `safety` / `bandit`

## ⚠️ High Impact Attack Vectors
- Insecure deserialization (`pickle`, `yaml.unsafe_load`, `shelve`).
- Remote Code Execution in web frameworks (`Django`, `Flask`, `FastAPI`).
- Dependency Confusion via custom PyPI repositories.
