#!/usr/bin/env python3
"""
Federal docket monitor (dashboard edition).

Each run searches CourtListener's RECAP archive for every query in
queries.json, merges new matches into docs/data.json (deduplicated by
document ID, history preserved), and exits. The dashboard in docs/index.html
reads that file.

Usage:
  python monitor.py              # search and update docs/data.json
  python monitor.py --dry-run    # print matches, write nothing

Environment:
  CL_TOKEN        CourtListener API token
  LOOKBACK_DAYS   how far back to search (default 7)
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time

import requests

BASE = "https://www.courtlistener.com"
SEARCH_URL = BASE + "/api/rest/v4/search/"
MAX_PAGES_PER_QUERY = 5
LOOKBACK_DAYS = int(os.getenv("LOOKBACK_DAYS", "7"))
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "docs", "data.json")


def clean_snippet(s):
    """Keep only <mark> highlights; drop every other tag; decode entities."""
    s = re.sub(r"<(?!/?mark>)[^>]+>", "", s or "")
    return html.unescape(s).strip()


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def cl_get(url, params, token):
    headers = {"Authorization": f"Token {token}"} if token else {}
    for attempt in range(5):
        r = requests.get(url, params=params, headers=headers, timeout=60)
        if r.status_code == 429:
            wait = int(r.headers.get("Retry-After", 30 * (attempt + 1)))
            print(f"  rate limited; sleeping {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("CourtListener kept rate-limiting us")


def search(query, since, token):
    params = {
        "type": "rd",  # flat list of RECAP documents
        "q": query,
        "entry_date_filed_after": since.strftime("%m/%d/%Y"),
        "highlight": "on",
    }
    url, pages = SEARCH_URL, 0
    while url and pages < MAX_PAGES_PER_QUERY:
        data = cl_get(url, params if pages == 0 else None, token)
        yield from data.get("results", [])
        url = data.get("next")
        pages += 1
        time.sleep(1)


def normalise(res, label):
    def absolute(u):
        return BASE + u if u and u.startswith("/") else (u or "")

    return {
        "doc_id": str(res.get("id", "")),
        "docket_id": str(res.get("docket_id", "")),
        "date_filed": res.get("entry_date_filed") or "",
        "keywords": [label],
        "case": res.get("caseName") or res.get("case_name") or "",
        "court": res.get("court") or res.get("court_id") or "",
        "docket": res.get("docketNumber") or res.get("docket_number") or "",
        "entry": res.get("entry_number") or res.get("document_number") or "",
        "description": plain(res.get("short_description") or res.get("description"))[:600],
        "snippet": clean_snippet(res.get("snippet"))[:700],
        "link": absolute(res.get("absolute_url")),
        "docket_link": absolute(res.get("docket_absolute_url")),
    }


def load_existing():
    try:
        with open(DATA_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"items": []}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    token = os.getenv("CL_TOKEN")
    if not token:
        print("Warning: CL_TOKEN not set; anonymous requests are heavily limited.", file=sys.stderr)

    with open(os.path.join(HERE, "queries.json"), encoding="utf-8") as f:
        queries = json.load(f)

    existing = load_existing()
    by_id = {i["doc_id"]: i for i in existing.get("items", [])}
    since = dt.date.today() - dt.timedelta(days=LOOKBACK_DAYS)
    today = dt.date.today().isoformat()
    print(f"Searching for filings entered since {since} ...")

    added = 0
    for label, q in queries.items():
        n = 0
        for res in search(q, since, token):
            item = normalise(res, label)
            if not item["doc_id"]:
                continue
            n += 1
            if item["doc_id"] in by_id:
                kws = by_id[item["doc_id"]]["keywords"]
                if label not in kws:
                    kws.append(label)
            else:
                item["first_seen"] = today
                by_id[item["doc_id"]] = item
                added += 1
        print(f"  {label}: {n} result(s)")

    items = sorted(by_id.values(), key=lambda i: (i["date_filed"], i["doc_id"]), reverse=True)
    print(f"{added} new item(s); {len(items)} total.")

    if args.dry_run:
        for i in items[:added]:
            print(f"- [{i['date_filed']}] {i['case']} ({i['court']}) {i['docket']} :: {', '.join(i['keywords'])}")
        return

    out = {
        "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "queries": list(queries.keys()),
        "items": items,
    }
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {DATA_PATH}")


if __name__ == "__main__":
    main()
