"""Projects + tasks store logic (no Flask imports).

Two operational entities beside the knowledge goals: `projects` anchor a
project (repo, status), `tasks` are its mutable work items (state machine,
assignee — machine-mutated, unlike distilled goals). When a task completes,
its outcome distills into a goal via kb.save; the task row itself may then be
`cancelled`/kept for history.
"""
import db

PROJECT_STATUSES = ("active", "paused", "done")
TASK_STATUSES = ("queued", "in_progress", "done", "blocked", "cancelled")


def _project_id(name):
    row = db.query("SELECT id FROM projects WHERE name=%s", (name,), one=True)
    if not row:
        raise KeyError(name)
    return row["id"]


def list_projects(status=None):
    if status:
        if status not in PROJECT_STATUSES:
            raise ValueError("bad status")
        return db.query("SELECT * FROM projects WHERE status=%s ORDER BY name", (status,))
    return db.query("SELECT * FROM projects ORDER BY name")


def create_project(name, repo_url=None, status="active", notes=None):
    name = (name or "").strip()
    if not name:
        raise ValueError("name required")
    if status not in PROJECT_STATUSES:
        raise ValueError("bad status")
    if db.query("SELECT id FROM projects WHERE name=%s", (name,), one=True):
        raise ValueError("project %s already exists" % name)
    pid = db.execute(
        "INSERT INTO projects (name, repo_url, status, notes) VALUES (%s,%s,%s,%s)",
        (name, repo_url, status, notes),
    )
    return get_project(pid)


def get_project(pid_or_name):
    row = db.query(
        "SELECT * FROM projects WHERE id=%s OR name=%s", (pid_or_name, pid_or_name), one=True)
    return row


def update_project(name, fields):
    pid = _project_id(name)
    allowed = {k: fields[k] for k in ("repo_url", "status", "notes") if k in fields}
    if "status" in allowed and allowed["status"] not in PROJECT_STATUSES:
        raise ValueError("bad status")
    if allowed:
        sets = ", ".join("%s=%%s" % k for k in allowed)
        db.execute("UPDATE projects SET %s WHERE id=%%s" % sets, (*allowed.values(), pid))
    return get_project(pid)


def delete_project(name):
    db.execute("DELETE FROM projects WHERE id=%s", (_project_id(name),))


def list_tasks(project, status=None):
    pid = _project_id(project)
    sql = "SELECT * FROM tasks WHERE project_id=%s"
    args = [pid]
    if status:
        if status not in TASK_STATUSES:
            raise ValueError("bad status")
        sql += " AND status=%s"
        args.append(status)
    return db.query(sql + " ORDER BY status, id", tuple(args))


def create_task(project, title, status="queued", assignee=None, notes=None):
    project = (project or "").strip()
    if not project:
        raise ValueError("project required")
    # auto-create the project anchor: agents shouldn't have to pre-register a
    # project to queue its first task
    if not db.query("SELECT id FROM projects WHERE name=%s", (project,), one=True):
        db.execute("INSERT INTO projects (name) VALUES (%s)", (project,))
    pid = _project_id(project)
    title = (title or "").strip()
    if not title:
        raise ValueError("title required")
    if status not in TASK_STATUSES:
        raise ValueError("bad status")
    tid = db.execute(
        "INSERT INTO tasks (project_id, title, status, assignee, notes) VALUES (%s,%s,%s,%s,%s)",
        (pid, title, status, assignee, notes),
    )
    return get_task(tid)


def get_task(tid):
    row = db.query(
        "SELECT t.*, p.name AS project FROM tasks t "
        "JOIN projects p ON p.id=t.project_id WHERE t.id=%s", (tid,), one=True)
    return row


def update_task(tid, fields):
    row = get_task(tid)
    if not row:
        raise KeyError(tid)
    allowed = {k: fields[k] for k in ("title", "status", "assignee", "notes") if k in fields}
    if "status" in allowed and allowed["status"] not in TASK_STATUSES:
        raise ValueError("bad status")
    if allowed:
        sets = ", ".join("%s=%%s" % k for k in allowed)
        db.execute("UPDATE tasks SET %s WHERE id=%%s" % sets, (*allowed.values(), tid))
    return get_task(tid)


def delete_task(tid):
    db.execute("DELETE FROM tasks WHERE id=%s", (tid,))
