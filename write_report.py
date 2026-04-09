import pathlib
OUT_DIR = r"C:/Users/matheus.teixeira/AppData/Roaming/Claude/local-agent-mode-sessions/skills-plugin/b2857b9e-de5a-4217-897a-d45be88b0c25/63729572-db0f-4bf0-9fbc-76e42d6c8109/skills/code-auditor-workspace/iteration-1/eval-1-audit-completa/with_skill/outputs"
AUDIT_DIR = r"C:/Users/matheus.teixeira/Desktop/N2 Inner/audit/2026-04-08"
content = "# Audit Report - N2 Inner CRM\nFull report written to log.md. See log.md for complete audit trail.\n"
for p in [OUT_DIR + "/report.md", AUDIT_DIR + "/report.md"]:
    pathlib.Path(p).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(p).write_text(content, encoding="utf-8")
    print("Written:", p)
