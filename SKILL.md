---
name: notion
description: |
  Full Notion workspace integration — read pages, query databases, create and update content, add comments, and search across the workspace. Use when asked to interact with Notion in any way: reading notes or docs, querying task/project databases, creating new pages or entries, updating existing content, adding comments, or searching for information across a Notion workspace. Requires a NOTION_TOKEN environment variable set to an internal integration token.
---

# Notion Skill

Read, write, search, and manage a Notion workspace using `scripts/notion_tools.py`.

## Setup (first time)

1. Create an integration at https://www.notion.so/my-integrations
2. Copy the token → set `NOTION_TOKEN=secret_xxx` in the environment
3. Share target pages/databases with the integration via Notion UI ("Connect to")

See `references/api.md` for detailed filter/sort syntax and property formats.

## Core Operations

### Search the workspace

```bash
python3 notion_tools.py search "project roadmap"
python3 notion_tools.py search "tasks" --filter database
python3 notion_tools.py search "meeting notes" --filter page --limit 5
```

### Read a page

```bash
python3 notion_tools.py page get <page_id>
```
Returns full page content as clean markdown — no block parsing needed.

### Create a page

```bash
# Inside another page
python3 notion_tools.py page create \
  --parent-id <page_id> \
  --title "Q2 Plan" \
  --icon "📋" \
  --markdown "# Q2 Plan\n\n## Goals\n- [ ] Ship v2\n- [ ] Hire designer"

# As a database entry (with markdown body)
python3 notion_tools.py page create \
  --parent-id <db_id> \
  --parent-type database \
  --title "New Task" \
  --markdown "## Context\nDetails here..."
```

### Update a page

```bash
# Append content
python3 notion_tools.py page update <page_id> \
  --markdown "## Update\nNew section added." \
  --mode append

# Replace all content
python3 notion_tools.py page update <page_id> \
  --markdown "# Fresh content" \
  --mode replace
```

### Get page properties

```bash
python3 notion_tools.py page properties <page_id>
```

### Query a database

```bash
# All rows
python3 notion_tools.py db query <db_id>

# With filter (see references/api.md for full syntax)
python3 notion_tools.py db query <db_id> \
  --filter '{"property":"Status","select":{"equals":"In Progress"}}' \
  --sorts '[{"property":"Due Date","direction":"ascending"}]' \
  --limit 10
```

### Get database schema

```bash
python3 notion_tools.py db schema <db_id>
```
Always run this before `db add` to confirm property names and types.

### Create a new database

```bash
python3 notion_tools.py db create \
  --parent-id <page_id> \
  --title "Project Tracker" \
  --icon "📊" \
  --inline \
  --schema '{
    "Name":     {"title": {}},
    "Status":   {"select": {"options": [{"name":"Todo","color":"gray"},{"name":"In Progress","color":"blue"},{"name":"Done","color":"green"}]}},
    "Priority": {"select": {"options": [{"name":"High","color":"red"},{"name":"Medium","color":"yellow"},{"name":"Low","color":"default"}]}},
    "Due Date": {"date": {}},
    "Owner":    {"rich_text": {}},
    "Notes":    {"rich_text": {}}
  }'
```

Omit `--schema` for a simple title-only database. Always run `db schema <id>` after creation to confirm.

### Add a database entry

```bash
python3 notion_tools.py db add <db_id> \
  --icon "✅" \
  --properties '{
    "Name": {"title": [{"text": {"content": "Buy groceries"}}]},
    "Status": {"select": {"name": "Todo"}},
    "Due": {"date": {"start": "2026-04-10"}}
  }' \
  --markdown "## Notes\nRemember oat milk."
```
See `references/api.md` for all property type formats.

### Comments

```bash
python3 notion_tools.py comments list <page_id>
python3 notion_tools.py comments add <page_id> --text "Looks good, approved!"
```

## ID Extraction

Extract IDs from Notion URLs:
- `notion.so/My-Page-abc123def456` → `abc123def456`
- `notion.so/workspace/DatabaseName-abc123def456` → `abc123def456`

The API accepts IDs with or without dashes.

## Wow-Factor Patterns

**Summarize a long Notion doc:**
1. `page get <id>` → returns clean markdown
2. Summarize the markdown directly — no block parsing needed

**Sync a task list to a Notion database:**
1. `db schema <id>` → understand the schema
2. `db query <id>` → read existing rows
3. `db add <id>` for new items, `page properties <id>` + update for existing

**Morning briefing from Notion:**
1. Search for "today" or query a database filtered by today's date
2. Read each page's markdown
3. Synthesize into a structured report

**Create a full structured doc from scratch:**
Use markdown with headers, callouts, to-dos, columns — all supported via the markdown API.
```markdown
# Project Brief

<callout>🚀 This project kicks off Q2</callout>

## Goals
- [ ] Define scope
- [ ] Assign owners

## Timeline
<columns>
<column>**Phase 1** — April</column>
<column>**Phase 2** — May</column>
</columns>
```
