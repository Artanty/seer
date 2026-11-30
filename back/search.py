"""Goal search: LIKE match + link-follow expansion (embeddings deferred —
harness/tasks/embeddings.md)."""
import db


def search(query, limit=20):
    q = (query or "").strip()
    if not q:
        return []
    like = f"%{q}%"
    # score: title match 3, tag match 2, description match 1
    rows = db.query(
        "SELECT g.*, "
        " ((CASE WHEN g.title LIKE %s THEN 3 ELSE 0 END)"
        " + (CASE WHEN g.description LIKE %s THEN 1 ELSE 0 END)"
        " + (CASE WHEN EXISTS (SELECT 1 FROM goal_tags gt JOIN tags t ON t.id=gt.tag_id"
        "         WHERE gt.goal_id=g.id AND t.name LIKE %s) THEN 2 ELSE 0 END)) AS match_score"
        " FROM goals g"
        " WHERE g.title LIKE %s OR g.description LIKE %s OR EXISTS ("
        "   SELECT 1 FROM goal_tags gt JOIN tags t ON t.id=gt.tag_id"
        "   WHERE gt.goal_id=g.id AND t.name LIKE %s)"
        " ORDER BY match_score DESC, g.title LIMIT %s",
        (like, like, like, like, like, like, limit))
    for r in rows:
        r["match"] = "direct"
        r["tags"] = [t["name"] for t in db.query(
            "SELECT t.name FROM tags t JOIN goal_tags gt ON gt.tag_id=t.id WHERE gt.goal_id=%s", (r["id"],))]
    # link-follow: similar neighbors of direct hits surface as candidates
    if rows:
        ids = [r["id"] for r in rows]
        marks = ",".join(["%s"] * len(ids))
        for n in db.query(
                "SELECT DISTINCT g.*, l.type AS via_link FROM goal_links l "
                "JOIN goals g ON g.id=l.related_goal_id "
                f"WHERE l.goal_id IN ({marks}) AND l.type='similar' AND g.id NOT IN ({marks})",
                (*ids, *ids)):
            n["match_score"] = 0
            n["match"] = "similar-neighbor"
            n["tags"] = [t["name"] for t in db.query(
                "SELECT t.name FROM tags t JOIN goal_tags gt ON gt.tag_id=t.id WHERE gt.goal_id=%s", (n["id"],))]
            rows.append(n)
    return rows[:limit + 10]
