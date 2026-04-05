# Notion API Reference

Base URL: `https://api.notion.com`
Auth header: `Authorization: Bearer <token>`
Version header: `Notion-Version: 2022-06-28`

## Endpoints Quick Reference

| Action | Method | Path |
|---|---|---|
| Search | POST | `/v1/search` |
| Get page as markdown | GET | `/v1/pages/:id/markdown` |
| Create page | POST | `/v1/pages` |
| Update page markdown | PATCH | `/v1/pages/:id/markdown` |
| Get page properties | GET | `/v1/pages/:id` |
| Get DB schema | GET | `/v1/databases/:id` |
| Query database | POST | `/v1/databases/:id/query` |
| List comments | GET | `/v1/comments?block_id=:id` |
| Create comment | POST | `/v1/comments` |

## IDs

Extract page/database IDs from Notion URLs:
- `notion.so/My-Page-abc123def456` → `abc123def456`
- Format with dashes: `abc123de-f456-...` (API accepts with or without dashes)

## Database Filter Syntax

```json
{
  "filter": {
    "property": "Status",
    "select": { "equals": "In Progress" }
  }
}
```

**Compound filters:**
```json
{
  "filter": {
    "and": [
      { "property": "Status", "select": { "equals": "Done" } },
      { "property": "Priority", "select": { "equals": "High" } }
    ]
  }
}
```

**Filter operators by property type:**
- `title` / `rich_text`: `equals`, `contains`, `starts_with`, `is_empty`, `is_not_empty`
- `number`: `equals`, `greater_than`, `less_than`, `greater_than_or_equal_to`, `less_than_or_equal_to`
- `select`: `equals`, `does_not_equal`, `is_empty`, `is_not_empty`
- `multi_select`: `contains`, `does_not_contain`, `is_empty`, `is_not_empty`
- `checkbox`: `equals` (true/false)
- `date`: `equals`, `before`, `after`, `on_or_before`, `on_or_after`, `is_empty`, `is_not_empty`, `past_week`, `past_month`, `this_week`, `next_week`, `next_month`
- `status`: `equals`, `does_not_equal`, `is_empty`, `is_not_empty`

## Sort Syntax

```json
{
  "sorts": [
    { "property": "Due Date", "direction": "ascending" },
    { "timestamp": "last_edited_time", "direction": "descending" }
  ]
}
```

## Property Types for db add

When adding a row (`db add --properties`), properties must match the DB schema type:

```json
{
  "Name": { "title": [{ "text": { "content": "My Task" } }] },
  "Status": { "select": { "name": "In Progress" } },
  "Tags": { "multi_select": [{ "name": "urgent" }, { "name": "backend" }] },
  "Priority": { "number": 1 },
  "Done": { "checkbox": false },
  "Due": { "date": { "start": "2026-04-10" } },
  "Notes": { "rich_text": [{ "text": { "content": "Some notes here" } }] },
  "URL": { "url": "https://example.com" }
}
```

## Enhanced Markdown Format

Notion supports Notion-flavored markdown for page create/update:

- Standard: `# H1`, `## H2`, `- list`, `1. ordered`, `> quote`, `code`
- Callout: `<callout>⚠️ Warning text</callout>`
- Toggle: `<details><summary>Title</summary>Content</details>`
- Columns: `<columns><column>Left</column><column>Right</column></columns>`
- To-do: `- [ ] unchecked` / `- [x] checked`
- Divider: `---`
- Table of contents: `<table_of_contents/>`

## Database Schema for db create

When creating a new database (`db create --schema`), define columns using property type objects:

```json
{
  "Name":        {"title": {}},
  "Notes":       {"rich_text": {}},
  "Count":       {"number": {"format": "number"}},
  "Status":      {"select": {"options": [{"name": "Todo", "color": "gray"}, {"name": "Done", "color": "green"}]}},
  "Tags":        {"multi_select": {"options": [{"name": "urgent", "color": "red"}]}},
  "Due Date":    {"date": {}},
  "Done":        {"checkbox": {}},
  "URL":         {"url": {}},
  "Email":       {"email": {}},
  "Phone":       {"phone_number": {}},
  "Priority":    {"select": {"options": [{"name": "High", "color": "red"}, {"name": "Medium", "color": "yellow"}, {"name": "Low", "color": "default"}]}},
  "Created":     {"created_time": {}},
  "Last Edited": {"last_edited_time": {}}
}
```

Valid `color` values: `default`, `gray`, `brown`, `orange`, `yellow`, `green`, `blue`, `purple`, `pink`, `red`.

## Pagination

Endpoints return `has_more: true` when more results exist. Use `start_cursor` param to paginate. The script uses `page_size` (default 20, max 100).

## Integration Setup

1. Go to https://www.notion.so/my-integrations
2. Click "New integration" → give it a name and select workspace
3. Copy the "Internal Integration Token"
4. Share each page/database with the integration: open page → "..." → "Connect to" → select integration
5. Set env var: `NOTION_TOKEN=secret_xxx`

**Capability requirements:**
- Read content: "Read content" capability
- Write pages/comments: "Insert content" capability
- Update pages: "Update content" capability
