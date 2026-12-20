# Dealroom Spreadsheet Tools (`tools/`)

Four stdlib-only `.xlsx` tools for M&A due-diligence agents:

1. `search_sheets(query, k=8, root=None)` — BM25 discovery over sheet names (`×10`), headers (`×5`), and `"Header: Value"` rows (`×1`).
2. `list_sheets(workbook)` — workbook catalog: sheet names, SQL table names, dimensions, headers, formula counts, and cross-sheet links.
3. `query_sql(workbook, sql, max_rows=200)` — read-only in-memory SQLite over workbook sheets for exact aggregations and joins.
4. `read_range(workbook, sheet, start_row=1, end_row=50, show_formulas=True)` — cell-coordinate grid preserving cached values, formulas, and footnote rows.

## Three ways an agent can access these tools

### 1. MCP Server (`mcp_server.py`) — for Antigravity, Claude Desktop, Cursor, etc.
Add to your MCP client config:
```json
{
  "mcpServers": {
    "dealroom-xlsx": {
      "command": "python3",
      "args": ["/Users/dc/dealroom/tools/mcp_server.py"]
    }
  }
}
```
The MCP server automatically serves `schemas/*.json` on `tools/list` and executes `xlsx_tools.dispatch()` on `tools/call`.

### 2. JSON Schemas + Python `dispatch()` — for your own agent loop
Load `tools/schemas/*.json` into your LLM API's `tools=[...]` parameter, and execute tool calls with:
```python
from tools.xlsx_tools import dispatch
result = dispatch(tool_call.name, tool_call.arguments)
```

### 3. Direct CLI
```bash
python3 tools/xlsx_tools.py list_sheets '{"workbook": "dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/qoe-data-request-response.xlsx"}'
```
