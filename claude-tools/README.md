# Claude tools for this project

| File | What it is |
|---|---|
| `skills/question-first-analysis/SKILL.md` | A Claude **skill**: instructions that make Claude start from the business question, check the data, measure uncertainty and state limits. |
| `../mcp-server/bank_server.py` | An **MCP server**: lets Claude query the bank's data directly (describe tables, run read-only SQL, bad-loan rates with 95% ranges). Data is loaded into memory and file access is switched off, so queries cannot read other files or change anything. |
| `agents/analysis-reviewer.md` | A **reviewer agent**: a read-only second Claude that audits an analysis for weak reasoning before publication. |

## Set up the MCP server (once)
```bash
cd fintech-bank-clients
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
Claude Code: `claude mcp add berka-bank -- .venv/bin/python mcp-server/bank_server.py`

Claude Desktop: add this to `claude_desktop_config.json` (use full paths):
```json
{ "mcpServers": { "berka-bank": {
    "command": "/full/path/to/fintech-bank-clients/.venv/bin/python",
    "args": ["/full/path/to/fintech-bank-clients/mcp-server/bank_server.py"] } } }
```
Then ask Claude: "Using the bank data, which loan lengths have the highest bad-loan rate, and is the difference real?"

Needs the Berka CSV files in `data/raw/` (not included; see the main README).
