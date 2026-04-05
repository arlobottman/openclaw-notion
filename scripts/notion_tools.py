#!/usr/bin/env python3
"""
Arlo Notion Tools — Notion API helper for OpenClaw agents
Usage: python3 notion_tools.py <command> [options]

Commands:
  search          Search pages and databases across the workspace
  page get        Get a page's content as markdown
  page create     Create a new page with markdown content
  page update     Append or replace page content with markdown
  page properties Get a page's properties
  db schema       Get a database's schema (property types)
  db query        Query a database with optional filters and sorts
  db add          Add a new entry (row) to a database
  comments list   List comments on a page
  comments add    Add a comment to a page
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error


def get_token():
    token = os.environ.get("NOTION_TOKEN") or os.environ.get("NOTION_API_KEY")
    if not token:
        print(json.dumps({"error": "No Notion token found. Set NOTION_TOKEN or NOTION_API_KEY env var."}))
        sys.exit(1)
    return token


def notion_request(method, path, body=None, token=None):
    if token is None:
        token = get_token()
    url = f"https://api.notion.com{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        error_body = json.loads(e.read())
        print(json.dumps({"error": error_body.get("message", str(e)), "code": error_body.get("code", ""), "status": e.code}))
        sys.exit(1)


# ── SEARCH ────────────────────────────────────────────────────────────────────

def cmd_search(args):
    body = {"query": args.query, "page_size": args.limit}
    if args.filter:
        body["filter"] = {"value": args.filter, "property": "object"}
    result = notion_request("POST", "/v1/search", body)
    output = []
    for obj in result.get("results", []):
        title = ""
        if obj["object"] == "page":
            props = obj.get("properties", {})
            for prop in props.values():
                if prop.get("type") == "title":
                    title = "".join(t["plain_text"] for t in prop["title"])
                    break
        elif obj["object"] == "database":
            title = "".join(t["plain_text"] for t in obj.get("title", []))
        output.append({
            "id": obj["id"],
            "object": obj["object"],
            "title": title,
            "url": obj.get("url", ""),
            "last_edited": obj.get("last_edited_time", ""),
        })
    print(json.dumps({"results": output, "has_more": result.get("has_more", False)}, indent=2))


# ── PAGE ──────────────────────────────────────────────────────────────────────

def cmd_page_get(args):
    result = notion_request("GET", f"/v1/pages/{args.page_id}/markdown")
    print(json.dumps({
        "page_id": args.page_id,
        "markdown": result.get("markdown", ""),
        "url": result.get("url", ""),
    }, indent=2))


def cmd_page_create(args):
    if not args.parent_id:
        print(json.dumps({"error": "parent_id is required"}))
        sys.exit(1)

    markdown = args.markdown or (sys.stdin.read() if not sys.stdin.isatty() else "")

    # Determine parent type
    parent = {}
    if args.parent_type == "database":
        parent = {"database_id": args.parent_id}
    else:
        parent = {"page_id": args.parent_id}

    body = {
        "parent": parent,
        "markdown": markdown,
    }
    if args.title:
        body["properties"] = {
            "title": {"title": [{"text": {"content": args.title}}]}
        }
    if args.icon:
        body["icon"] = {"type": "emoji", "emoji": args.icon}

    result = notion_request("POST", "/v1/pages", body)
    print(json.dumps({
        "page_id": result["id"],
        "url": result.get("url", ""),
        "created": result.get("created_time", ""),
    }, indent=2))


def cmd_page_update(args):
    markdown = args.markdown or (sys.stdin.read() if not sys.stdin.isatty() else "")
    if args.mode == "append":
        body = {
            "type": "insert_content",
            "insert_content": {
                "content": markdown,
                "insertion_policy": "after_last_block"
            }
        }
    else:  # replace
        body = {
            "type": "replace_content",
            "replace_content": {
                "content": markdown
            }
        }
    result = notion_request("PATCH", f"/v1/pages/{args.page_id}/markdown", body)
    print(json.dumps({
        "page_id": args.page_id,
        "updated": True,
    }, indent=2))


def cmd_page_properties(args):
    result = notion_request("GET", f"/v1/pages/{args.page_id}")
    props = {}
    for name, prop in result.get("properties", {}).items():
        ptype = prop.get("type")
        value = None
        if ptype == "title":
            value = "".join(t["plain_text"] for t in prop["title"])
        elif ptype == "rich_text":
            value = "".join(t["plain_text"] for t in prop["rich_text"])
        elif ptype == "number":
            value = prop["number"]
        elif ptype == "select":
            value = prop["select"]["name"] if prop["select"] else None
        elif ptype == "multi_select":
            value = [s["name"] for s in prop["multi_select"]]
        elif ptype == "date":
            value = prop["date"]
        elif ptype == "checkbox":
            value = prop["checkbox"]
        elif ptype == "url":
            value = prop["url"]
        elif ptype == "email":
            value = prop["email"]
        elif ptype == "status":
            value = prop["status"]["name"] if prop["status"] else None
        elif ptype == "relation":
            value = [r["id"] for r in prop["relation"]]
        else:
            value = f"<{ptype}>"
        props[name] = {"type": ptype, "value": value}
    print(json.dumps({
        "page_id": args.page_id,
        "url": result.get("url", ""),
        "last_edited": result.get("last_edited_time", ""),
        "properties": props,
    }, indent=2))


# ── DATABASE ──────────────────────────────────────────────────────────────────

def cmd_db_schema(args):
    result = notion_request("GET", f"/v1/databases/{args.db_id}")
    schema = {}
    for name, prop in result.get("properties", {}).items():
        ptype = prop.get("type")
        detail = {}
        if ptype == "select":
            detail["options"] = [o["name"] for o in prop["select"].get("options", [])]
        elif ptype == "multi_select":
            detail["options"] = [o["name"] for o in prop["multi_select"].get("options", [])]
        elif ptype == "number":
            detail["format"] = prop["number"].get("format")
        elif ptype == "status":
            detail["options"] = [o["name"] for o in prop["status"].get("options", [])]
        schema[name] = {"type": ptype, **detail}
    title = "".join(t["plain_text"] for t in result.get("title", []))
    print(json.dumps({
        "db_id": args.db_id,
        "title": title,
        "url": result.get("url", ""),
        "schema": schema,
    }, indent=2))


def cmd_db_query(args):
    body = {"page_size": args.limit}
    if args.filter:
        body["filter"] = json.loads(args.filter)
    if args.sorts:
        body["sorts"] = json.loads(args.sorts)

    result = notion_request("POST", f"/v1/databases/{args.db_id}/query", body)
    rows = []
    for page in result.get("results", []):
        row = {"id": page["id"], "url": page.get("url", ""), "properties": {}}
        for name, prop in page.get("properties", {}).items():
            ptype = prop.get("type")
            if ptype == "title":
                row["properties"][name] = "".join(t["plain_text"] for t in prop["title"])
            elif ptype == "rich_text":
                row["properties"][name] = "".join(t["plain_text"] for t in prop["rich_text"])
            elif ptype == "number":
                row["properties"][name] = prop["number"]
            elif ptype == "select":
                row["properties"][name] = prop["select"]["name"] if prop["select"] else None
            elif ptype == "multi_select":
                row["properties"][name] = [s["name"] for s in prop["multi_select"]]
            elif ptype == "date":
                row["properties"][name] = prop["date"]
            elif ptype == "checkbox":
                row["properties"][name] = prop["checkbox"]
            elif ptype == "status":
                row["properties"][name] = prop["status"]["name"] if prop["status"] else None
            elif ptype == "url":
                row["properties"][name] = prop["url"]
            else:
                row["properties"][name] = f"<{ptype}>"
        rows.append(row)
    print(json.dumps({
        "db_id": args.db_id,
        "count": len(rows),
        "has_more": result.get("has_more", False),
        "results": rows,
    }, indent=2))


def cmd_db_add(args):
    properties = json.loads(args.properties)
    body = {
        "parent": {"database_id": args.db_id},
        "properties": properties,
    }
    if args.markdown:
        body["markdown"] = args.markdown
    if args.icon:
        body["icon"] = {"type": "emoji", "emoji": args.icon}
    result = notion_request("POST", "/v1/pages", body)
    print(json.dumps({
        "page_id": result["id"],
        "url": result.get("url", ""),
        "created": result.get("created_time", ""),
    }, indent=2))


# ── COMMENTS ──────────────────────────────────────────────────────────────────

def cmd_db_create(args):
    # Build properties schema from JSON or use a sensible default
    if args.schema:
        properties = json.loads(args.schema)
    else:
        # Default: just a title column
        properties = {
            "Name": {"title": {}}
        }

    # Ensure there's always a title property
    has_title = any(v.get("title") is not None for v in properties.values())
    if not has_title:
        properties["Name"] = {"title": {}}

    body = {
        "parent": {"page_id": args.parent_id},
        "title": [{"type": "text", "text": {"content": args.title}}],
        "properties": properties,
        "is_inline": args.inline,
    }
    if args.icon:
        body["icon"] = {"type": "emoji", "emoji": args.icon}

    result = notion_request("POST", "/v1/databases", body)
    print(json.dumps({
        "db_id": result["id"],
        "title": args.title,
        "url": result.get("url", ""),
        "created": result.get("created_time", ""),
        "properties": list(properties.keys()),
    }, indent=2))


def cmd_comments_list(args):
    result = notion_request("GET", f"/v1/comments?block_id={args.page_id}")
    comments = []
    for c in result.get("results", []):
        text = "".join(t["plain_text"] for t in c.get("rich_text", []))
        comments.append({
            "id": c["id"],
            "text": text,
            "created": c.get("created_time", ""),
            "created_by": c.get("created_by", {}).get("id", ""),
        })
    print(json.dumps({"page_id": args.page_id, "comments": comments}, indent=2))


def cmd_comments_add(args):
    body = {
        "parent": {"page_id": args.page_id},
        "rich_text": [{"type": "text", "text": {"content": args.text}}],
    }
    result = notion_request("POST", "/v1/comments", body)
    print(json.dumps({
        "comment_id": result["id"],
        "created": result.get("created_time", ""),
    }, indent=2))


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Notion API tools for OpenClaw agents")
    sub = parser.add_subparsers(dest="command")

    # search
    p_search = sub.add_parser("search")
    p_search.add_argument("query")
    p_search.add_argument("--filter", choices=["page", "database"], help="Filter by object type")
    p_search.add_argument("--limit", type=int, default=20)

    # page
    p_page = sub.add_parser("page")
    page_sub = p_page.add_subparsers(dest="subcommand")

    p_page_get = page_sub.add_parser("get")
    p_page_get.add_argument("page_id")

    p_page_create = page_sub.add_parser("create")
    p_page_create.add_argument("--parent-id", required=True)
    p_page_create.add_argument("--parent-type", choices=["page", "database"], default="page")
    p_page_create.add_argument("--title")
    p_page_create.add_argument("--markdown", default="")
    p_page_create.add_argument("--icon")

    p_page_update = page_sub.add_parser("update")
    p_page_update.add_argument("page_id")
    p_page_update.add_argument("--markdown", default="")
    p_page_update.add_argument("--mode", choices=["append", "replace"], default="append")

    p_page_props = page_sub.add_parser("properties")
    p_page_props.add_argument("page_id")

    # db
    p_db = sub.add_parser("db")
    db_sub = p_db.add_subparsers(dest="subcommand")

    p_db_schema = db_sub.add_parser("schema")
    p_db_schema.add_argument("db_id")

    p_db_query = db_sub.add_parser("query")
    p_db_query.add_argument("db_id")
    p_db_query.add_argument("--filter", help="JSON filter object")
    p_db_query.add_argument("--sorts", help="JSON sorts array")
    p_db_query.add_argument("--limit", type=int, default=20)

    p_db_add = db_sub.add_parser("add")
    p_db_add.add_argument("db_id")
    p_db_add.add_argument("--properties", required=True, help="JSON properties object")
    p_db_add.add_argument("--markdown", default="")
    p_db_add.add_argument("--icon")

    p_db_create = db_sub.add_parser("create")
    p_db_create.add_argument("--parent-id", required=True, help="Page ID to create the database inside")
    p_db_create.add_argument("--title", required=True)
    p_db_create.add_argument("--icon")
    p_db_create.add_argument("--inline", action="store_true", help="Inline database (embedded in page)")
    p_db_create.add_argument("--schema", help="JSON schema object defining columns")

    # comments
    p_comments = sub.add_parser("comments")
    comments_sub = p_comments.add_subparsers(dest="subcommand")

    p_comments_list = comments_sub.add_parser("list")
    p_comments_list.add_argument("page_id")

    p_comments_add = comments_sub.add_parser("add")
    p_comments_add.add_argument("page_id")
    p_comments_add.add_argument("--text", required=True)

    args = parser.parse_args()

    dispatch = {
        "search": cmd_search,
        ("page", "get"): cmd_page_get,
        ("page", "create"): cmd_page_create,
        ("page", "update"): cmd_page_update,
        ("page", "properties"): cmd_page_properties,
        ("db", "schema"): cmd_db_schema,
        ("db", "query"): cmd_db_query,
        ("db", "add"): cmd_db_add,
        ("db", "create"): cmd_db_create,
        ("comments", "list"): cmd_comments_list,
        ("comments", "add"): cmd_comments_add,
    }

    if args.command == "search":
        key = "search"
    elif args.command in ("page", "db", "comments"):
        key = (args.command, getattr(args, "subcommand", None))
    else:
        parser.print_help()
        sys.exit(1)

    fn = dispatch.get(key)
    if not fn:
        parser.print_help()
        sys.exit(1)
    fn(args)


if __name__ == "__main__":
    main()
