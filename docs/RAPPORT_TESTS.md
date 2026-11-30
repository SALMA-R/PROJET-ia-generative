# Rapport de tests — 25 novembre 2026

Commandes :

```powershell
& .\.venv\Scripts\python.exe -m ruff check src scripts tests
& .\.venv\Scripts\python.exe -m ruff format --check src scripts tests
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m pytest -q
```

Résultat observé :

- **183 tests réussis**, **0 échec**, **7 ignorés**, **10 sous-tests réussis**.
- Ruff : conforme après correction d'imports.
- `pip check` : aucune incompatibilité signalée.
- Tests ignorés : Qdrant distant, BGE-M3, Ollama, CLIP réel, VLM réel,
  PostgreSQL, MinIO.

Ces tests n'exécutent pas d'inférence multimodale réelle et ne valident pas
Qwen2.5-VL-7B. Les 150 scénarios de `evaluation/scenarios_template.json` restent
des **fiches synthétiques non relues** (`synthetic: true`, `reviewed: false`).
