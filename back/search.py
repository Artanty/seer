"""Goal search: LIKE match + link-follow expansion (embeddings deferred —
open task in the seer KB). Query is split into terms; EVERY term must match
somewhere (title OR description OR tags) — a whole-phrase substring almost
never appears verbatim in natural-language questions (found live: "dotenv
gotcha" returned [] while both words exist in goal text)."""
import re

import db


def search(query, limit=20):
    terms = [t for t in re.split(r"[^\w-]+", (query or ""), flags=re.UNICODE) if t]
    if not terms:
        return []
    # score per term: title match 3, tag match 2, description/approach match 1
    # (approaches hold much of the knowledge — fix recipes, verdicts — and were
    # invisible to search until "yaml heredoc escape gotcha" missed a goal whose
    # "escape" only existed in an approach name)
    score_parts, where_parts, params = [], [], []
    for t in terms:
        like = f"%{t}%"
        score_parts.append(
            "(CASE WHEN g.title LIKE %s THEN 3 ELSE 0 END"
            " + CASE WHEN g.description LIKE %s THEN 1 ELSE 0 END"
            " + CASE WHEN EXISTS (SELECT 1 FROM goal_tags gt JOIN tags t ON t.id=gt.tag_id"
            "         WHERE gt.goal_id=g.id AND t.name LIKE %s) THEN 2 ELSE 0 END"
            " + CASE WHEN EXISTS (SELECT 1 FROM approaches a"
            "         WHERE a.goal_id=g.id AND (a.name LIKE %s OR a.summary LIKE %s"
            "               OR a.details LIKE %s)) THEN 1 ELSE 0 END)")
        where_parts.append(
            "(g.title LIKE %s OR g.description LIKE %s OR EXISTS ("
            " SELECT 1 FROM goal_tags gt JOIN tags t ON t.id=gt.tag_id"
            " WHERE gt.goal_id=g.id AND t.name LIKE %s)"
            " OR EXISTS (SELECT 1 FROM approaches a WHERE a.goal_id=g.id"
            "     AND (a.name LIKE %s OR a.summary LIKE %s OR a.details LIKE %s)))")
        params += [like] * 12  # 6 in the score CASE-blocks + 6 in the WHERE
    rows = db.query(
        "SELECT g.*, (" + " + ".join(score_parts) + ") AS match_score"
        " FROM goals g WHERE " + " AND ".join(where_parts) +
        " ORDER BY match_score DESC, g.title LIMIT %s",
        (*params, limit))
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
