# Shared-file owners

One writer per shared file. Others ask the owner with `uak msg ID --kind request`. Patterns are relative, with no spaces; directories end in `/`.
An owner is not a prerequisite for everyone: consumers work on published contracts and mocks. To transfer ownership, open a PR to main.

| Pattern | Owner task |
|---|---|
| pyproject.toml | PU-001 |
| uv.lock | PU-001 |
| web/package.json | PU-001 |
| web/package-lock.json | PU-001 |
| app/main.py | PU-001 |
| app/config.py | PU-001 |
| .github/workflows/ | PU-001 |
| .uak/PROJECT.md | PU-001 |
| app/schemas/ | PU-002 |
| docs/CONTRATO.md | PU-002 |
| web/DESIGN.md | PU-009 |
| web/src/lib/ui/ | PU-009 |
| web/src/lib/datos/ | PU-019 |
| app/services/almacen.py | PU-014 |
| pulso/config.py | PU-004 |
