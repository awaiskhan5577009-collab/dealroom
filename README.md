had claude add crosslinks to excel .xslx



1. Dealroom Unified Workbench (.docx/.pptx BM25 + 5 .xlsx Strategies + Live MCP) — Recommended / Currently Running
Frontend URL: http://127.0.0.1:8769

Start Python server (serves API + built React UI):
zsh
cd /Users/dc/dealroom

python3 tools/xlsx_workbench_server.py --port 8769

Rebuild React UI (after editing tools/xlsx_workbench_ui/src/):
zsh
npm --prefix /Users/dc/dealroom/tools/xlsx_workbench_ui run build

Optional Vite dev server (hot reload):
zsh
npm --prefix /Users/dc/dealroom/tools/xlsx_workbench_ui run dev





2. Standalone .docx/.pptx BM25 Search UI (port 8768, currently stopped)
Frontend URL: http://127.0.0.1:8768
Start Python server (serves API + built React UI):
zsh
cd /Users/dc/dealroom
python3 tools/bm25_server.py --port 8768
Rebuild React UI (after editing tools/bm25_ui/src/):
zsh
npm --prefix /Users/dc/dealroom/tools/bm25_ui run build
(Note: If npm isn't on your shell PATH, prefix with PATH="/Users/dc/.nvm/versions/node/v22.23.5/bin:$PATH".)

