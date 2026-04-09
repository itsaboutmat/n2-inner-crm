# Testes CI/CD — N2 Inner CRM

## Status dos Testes

Documentação centralizada dos testes automatizados do projeto.

---

## Testes Backend (FastAPI)

**Localização:** `backend/tests/`

### Rodando todos os testes:
```bash
cd "C:\Users\matheus.teixeira\Desktop\N2 Inner"
backend\.venv\Scripts\python -m pytest backend/tests/ -v
```

### Rodando por arquivo:
```bash
# Modelos
python -m pytest backend/tests/test_01_models.py -v

# Regras de negócio
python -m pytest backend/tests/test_02_business_rules.py -v

# API - Tickets
python -m pytest backend/tests/test_03_api_tickets.py -v

# API - Settings
python -m pytest backend/tests/test_04_api_settings.py -v

# Integração Slack
python -m pytest backend/tests/test_05_slack_integration.py -v

# Sync Service
python -m pytest backend/tests/test_06_sync_service.py -v
```

### Banco de dados
- **Test DB:** SQLite em memória (`:memory:`)
- **Setup:** `backend/tests/conftest.py`
- **Config:** `pytest.ini` (asyncio_mode = auto)

---

## Testes Frontend (React)

**Localização:** `frontend/` (a configurar)

Placeholder para testes com vitest + @testing-library/react.

---

## Audit Reports

**Localização:** `audit/<YYYY-MM-DD>/`

Relatórios de auditoria automática, bugs corrigidos e vulnerabilidades encontradas.

---

## Requisitos

- **Backend:** Python 3.10+ com venv ativado
- **Testes:** pytest, pytest-asyncio (em `backend/requirements.txt`)

---

## CI/CD Integration

Os testes podem ser integrados a um pipeline (GitHub Actions, GitLab CI, etc.):

```yaml
# GitHub Actions example
- name: Run pytest
  run: |
    cd backend
    python -m pytest tests/ -v --tb=short
```
