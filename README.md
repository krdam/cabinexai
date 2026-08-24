# AI Furniture Editor v1

Local-first furniture design and manufacturing preparation. The **Project Model** is the single source of truth: GUI and MCP both mutate Furniture Core over HTTP; the 3D view is a visualization only.

## Run

```bash
# API  http://127.0.0.1:8001
cd backend
.venv/bin/uvicorn app.main:app --reload --port 8001

# GUI  http://localhost:3000
cd frontend
npm install
npm run dev
```

MCP (stdio, for Cursor / Claude Desktop) — API must be running:

```bash
cd backend
.venv/bin/python -m app.mcp
```

Example Cursor config is in `.cursor/mcp.json`.

## Coordinate system

Millimetres, right-handed.

- Global: **+X** width, **+Y** depth, **+Z** height.
- Part manufacturing CS: origin at Face A lower-left; **+X** length, **+Y** width, **+Z** out of Face A. Independent of assembly placement.

## Layout

```
backend/app/     Furniture Core, validation, nesting, PDF, REST, MCP
frontend/src/    React + R3F editor
data/            project.json + SQLite materials library (created at runtime)
```

Direct CNC / G-code export is out of v1 scope.
