## Summary

- What changed and why?

## SDK ↔ CLI ↔ MCP ↔ Skill Parity Checklist

- [ ] `quafu-sdk` underlying API & `operations.py` updated (if adding/changing capability)
- [ ] `src/quafu/capabilities.json` updated with schema, `cli_path`, `mcp_tool`, and `skill_ref`
- [ ] `quafu <subcommand> --json` verified
- [ ] `quafu-mcp` tool/resource/prompt verified (`quafu-mcp --list-tools` + pytest)
- [ ] `skills/quafu/SKILL.md` and `skills/quafu/references/*.md` updated
- [ ] `python3 tools/check_parity.py` passes with 0 errors
- [ ] Version synced across `.claude-plugin/plugin.json`, `pyproject.toml`, `src/quafu_mcp/__init__.py` (if releasing) and `tools/build_workbuddy.py` passed
- [ ] No credentials, tokens, or private repository internals leaked
