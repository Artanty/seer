"""Knowledge-base store logic (no Flask imports)."""
import re

import db

LINK_TYPES = ("part_of", "similar", "alternative")
VERDICTS = ("works", "failed", "unknown")


def slugify(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:180] or "goal"


def unique_slug(title):
    base = slugify(title)
    slug, n = base, 1
    while db.query("SELECT id FROM goals WHERE slug=%s", (slug,), one=True):
        n += 1
        slug = f"{base}-{n}"
    return slug


def _goal_row(row):
    return row


def create_goal(title, description=None, status="open", tags=None):
    if not title or not str(title).strip():
        raise ValueError("title required")
    slug = unique_slug(str(title))
    gid = db.execute(
        "INSERT INTO goals (slug, title, description, status) VALUES (%s,%s,%s,%s)",
        (slug, str(title).strip(), description, status or "open"),
    )
    set_tags(gid, tags or [])
    return get_goal(slug)


def update_goal(slug, fields):
    gid = _goal_id(slug)
    allowed = {k: fields[k] for k in ("title", "description", "status") if k in fields}
    if "status" in allowed and allowed["status"] not in ("open", "solved", "archived"):
        raise ValueError("bad status")
    if allowed:
        sets = ", ".join(f"{k}=%s" for k in allowed)
        db.execute(f"UPDATE goals SET {sets} WHERE id=%s", (*allowed.values(), gid))
        db.execute(
            "INSERT INTO updates (entry_type, entry_id, change_note) VALUES ('goal',%s,%s)",
            (gid, "updated: " + ", ".join(allowed)),
        )
    if "tags" in fields:
        set_tags(gid, fields["tags"] or [])
    return get_goal(slug)


def _goal_id(slug):
    row = db.query("SELECT id FROM goals WHERE slug=%s", (slug,), one=True)
    if not row:
        raise KeyError(slug)
    return row["id"]


def get_goal(slug):
    goal = db.query("SELECT * FROM goals WHERE slug=%s", (slug,), one=True)
    if not goal:
        return None
    gid = goal["id"]
    goal["tags"] = [r["name"] for r in db.query(
        "SELECT t.name FROM tags t JOIN goal_tags gt ON gt.tag_id=t.id WHERE gt.goal_id=%s ORDER BY t.name", (gid,))]
    goal["approaches"] = db.query("SELECT * FROM approaches WHERE goal_id=%s ORDER BY id", (gid,))
    for a in goal["approaches"]:
        a["sources"] = db.query("SELECT * FROM sources WHERE approach_id=%s ORDER BY id", (a["id"],))
    goal["sources"] = db.query("SELECT * FROM sources WHERE goal_id=%s ORDER BY id", (gid,))
    goal["links"] = [
        {**r, "related_slug": r["rel_slug"], "related_title": r["rel_title"]}
        for r in db.query(
            "SELECT l.type, l.note, l.related_goal_id, g.slug AS rel_slug, g.title AS rel_title "
            "FROM goal_links l JOIN goals g ON g.id=l.related_goal_id WHERE l.goal_id=%s", (gid,))]
    goal["linked_from"] = db.query(
        "SELECT l.type, l.note, g.slug, g.title FROM goal_links l JOIN goals g ON g.id=l.goal_id "
        "WHERE l.related_goal_id=%s", (gid,))
    return goal


def list_goals(q=None, tag=None, status=None):
    sql = ("SELECT g.*, GROUP_CONCAT(t.name ORDER BY t.name) AS tags "
           "FROM goals g LEFT JOIN goal_tags gt ON gt.goal_id=g.id "
           "LEFT JOIN tags t ON t.id=gt.tag_id")
    where, args = [], []
    if q:
        where.append("(g.title LIKE %s OR g.description LIKE %s)")
        like = f"%{q}%"
        args += [like, like]
    if tag:
        where.append("t.name=%s")
        args.append(tag)
    if status:
        where.append("g.status=%s")
        args.append(status)
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " GROUP BY g.id ORDER BY g.title"
    rows = db.query(sql, tuple(args))
    for r in rows:
        r["tags"] = r.pop("tags").split(",") if r.get("tags") else []
    return rows


def touch_goal(slug, change_note=None):
    gid = _goal_id(slug)
    db.execute("UPDATE goals SET last_verified_at=NOW(), use_count=use_count+1 WHERE id=%s", (gid,))
    db.execute(
        "INSERT INTO updates (entry_type, entry_id, change_note) VALUES ('goal',%s,%s)",
        (gid, change_note or "refresh-on-reuse"))


def set_tags(gid, names):
    names = sorted({n.strip() for n in names if n and n.strip()})
    db.execute("DELETE FROM goal_tags WHERE goal_id=%s", (gid,))
    for n in names:
        db.execute("INSERT IGNORE INTO tags (name) VALUES (%s)", (n,))
        tid = db.query("SELECT id FROM tags WHERE name=%s", (n,), one=True)["id"]
        db.execute("INSERT IGNORE INTO goal_tags (goal_id, tag_id) VALUES (%s,%s)", (gid, tid))


def add_approach(slug, name, summary=None, details=None, verdict="unknown"):
    gid = _goal_id(slug)
    if not name or not str(name).strip():
        raise ValueError("name required")
    if verdict not in VERDICTS:
        raise ValueError("bad verdict")
    existing = db.query("SELECT id FROM approaches WHERE goal_id=%s AND name=%s", (gid, name), one=True)
    if existing:
        db.execute(
            "UPDATE approaches SET summary=%s, details=%s, verdict=%s, last_verified_at=NOW() WHERE id=%s",
            (summary, details, verdict, existing["id"]))
        aid = existing["id"]
    else:
        aid = db.execute(
            "INSERT INTO approaches (goal_id, name, summary, details, verdict) VALUES (%s,%s,%s,%s,%s)",
            (gid, name, summary, details, verdict))
    return aid


def update_approach(slug, aid, fields):
    _goal_id(slug)
    allowed = {k: fields[k] for k in ("name", "summary", "details", "verdict") if k in fields}
    if "verdict" in allowed and allowed["verdict"] not in VERDICTS:
        raise ValueError("bad verdict")
    if allowed:
        sets = ", ".join(f"{k}=%s" for k in allowed)
        db.execute(f"UPDATE approaches SET {sets} WHERE id=%s", (*allowed.values(), aid))
    return aid


def delete_approach(slug, aid):
    _goal_id(slug)
    db.execute("DELETE FROM approaches WHERE id=%s", (aid,))


def add_source(url, title=None, goal_slug=None, approach_id=None, snapshot_note=None):
    if not url or not str(url).startswith(("http://", "https://")):
        raise ValueError("url required (http/https)")
    if not goal_slug and not approach_id:
        raise ValueError("goal_slug or approach_id required")
    gid = _goal_id(goal_slug) if goal_slug else None
    return db.execute(
        "INSERT INTO sources (goal_id, approach_id, url, title, retrieved_at, snapshot_note) "
        "VALUES (%s,%s,%s,%s,NOW(),%s)",
        (gid, approach_id, url, title, snapshot_note))


def add_link(slug, related_slug, type_, note=None):
    if type_ not in LINK_TYPES:
        raise ValueError("bad link type")
    if slug == related_slug:
        raise ValueError("self-link")
    gid, rid = _goal_id(slug), _goal_id(related_slug)
    db.execute(
        "INSERT IGNORE INTO goal_links (goal_id, related_goal_id, type, note) VALUES (%s,%s,%s,%s)",
        (gid, rid, type_, note))


def delete_link(slug, related_slug, type_):
    db.execute("DELETE FROM goal_links WHERE goal_id=%s AND related_goal_id=%s AND type=%s",
               (_goal_id(slug), _goal_id(related_slug), type_))


def save(goal, approaches=None, sources=None, tags=None, links=None):
    """Idempotent upsert (MCP entry point): find-or-create the goal by title,
    then merge approaches (by name), sources, tags, links."""
    title = goal.get("title", "").strip()
    if not title:
        raise ValueError("title required")
    existing = db.query(
        "SELECT slug FROM goals WHERE title=%s ORDER BY id LIMIT 1", (title,), one=True)
    if existing:
        g = update_goal(existing["slug"], {
            **({"description": goal["description"]} if goal.get("description") else {}),
            **({"status": goal["status"]} if goal.get("status") else {}),
        })
    else:
        g = create_goal(title, goal.get("description"), goal.get("status", "open"))
    slug = g["slug"]
    for a in approaches or []:
        add_approach(slug, a.get("name", ""), a.get("summary"), a.get("details"), a.get("verdict", "unknown"))
        if a.get("sources"):
            aid = db.query("SELECT id FROM approaches WHERE goal_id=%s AND name=%s",
                           (_goal_id(slug), a["name"]), one=True)["id"]
            for s in a["sources"]:
                add_source(s.get("url", ""), s.get("title"), approach_id=aid)
    for s in sources or []:
        add_source(s.get("url", ""), s.get("title"), goal_slug=slug)
    if tags:
        current = set(g["tags"])
        set_tags(_goal_id(slug), sorted(current | {t.strip() for t in tags if t and t.strip()}))
    for l in links or []:
        add_link(slug, l.get("related", ""), l.get("type", "similar"), l.get("note"))
    return get_goal(slug)
