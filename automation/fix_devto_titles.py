"""One-shot repair script: fix published Dev.to articles whose title was set to '---'
due to unparsed YAML frontmatter. Extracts the real title/description/tags/body from
the existing body_markdown and updates each affected article via PUT /api/articles/{id}.
"""

import os
import re
import time
import requests

from publish_devto import sanitize_tags

API_KEY = os.getenv("DEVTO_API_KEY", "").strip()
HEADERS = {"api-key": API_KEY, "Content-Type": "application/json"}


def fetch_all_my_articles() -> list[dict]:
    articles: list[dict] = []
    page = 1
    while True:
        resp = requests.get(
            "https://dev.to/api/articles/me/published",
            headers=HEADERS,
            params={"page": page, "per_page": 100},
            timeout=30,
        )
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        articles.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return articles


def extract_leaked_frontmatter(body_md: str) -> tuple[str, str, str, list[str]] | None:
    """When line 0 ('---') was stripped, body_markdown begins with:
       title: ...
       published: true
       description: ...
       tags: ...
       ---
       <actual body>
    """
    lines = body_md.lstrip("\ufeff").splitlines()
    end_idx = None
    for idx, line in enumerate(lines[:20]):
        if line.strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None

    meta: dict[str, str] = {}
    for line in lines[:end_idx]:
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")

    title = meta.get("title", "").strip()
    if not title or title == "---":
        return None
    description = meta.get("description", "").strip()
    tags = sanitize_tags(meta.get("tags", ""))
    clean_body = "\n".join(lines[end_idx + 1 :]).strip()
    return title, clean_body, description, tags


def main():
    if not API_KEY:
        raise SystemExit("[ERR] DEVTO_API_KEY not set.")

    articles = fetch_all_my_articles()
    print(f"[INFO] Fetched {len(articles)} published Dev.to articles.")

    broken = [a for a in articles if (a.get("title") or "").strip() == "---"]
    print(f"[INFO] Found {len(broken)} articles with title '---'.")

    fixed = 0
    for art in broken:
        aid = art["id"]
        body_md = art.get("body_markdown") or ""
        parsed = extract_leaked_frontmatter(body_md)
        if not parsed:
            print(f"[WARN] Could not parse frontmatter for article {aid} ({art.get('url')})")
            continue
        title, clean_body, description, tags = parsed
        payload = {
            "article": {
                "title": title,
                "body_markdown": clean_body,
                "tags": tags,
            }
        }
        if description:
            payload["article"]["description"] = description

        resp = requests.put(
            f"https://dev.to/api/articles/{aid}",
            headers=HEADERS,
            json=payload,
            timeout=30,
        )
        if resp.status_code == 429:
            print("[INFO] Rate limited (429), sleeping 35s...")
            time.sleep(35)
            resp = requests.put(
                f"https://dev.to/api/articles/{aid}",
                headers=HEADERS,
                json=payload,
                timeout=30,
            )

        if resp.status_code in (200, 201):
            fixed += 1
            print(f"[OK] Fixed #{aid} -> {title[:65]} ({resp.json().get('url', '')})")
        else:
            print(f"[ERR] Failed updating #{aid} ({resp.status_code}): {resp.text[:200]}")

        time.sleep(2.5)

    print(f"[DONE] Repaired {fixed}/{len(broken)} Dev.to articles.")


if __name__ == "__main__":
    main()
