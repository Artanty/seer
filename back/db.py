"""MySQL connection + schema bootstrap (utf8mb4/InnoDB, auto-create)."""
import threading

import pymysql

import config

_conn = None
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS goals (
  id INT AUTO_INCREMENT PRIMARY KEY,
  slug VARCHAR(190) NOT NULL UNIQUE,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  status ENUM('open','solved','archived') NOT NULL DEFAULT 'open',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_verified_at TIMESTAMP NULL,
  embedding BLOB,
  use_count INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS approaches (
  id INT AUTO_INCREMENT PRIMARY KEY,
  goal_id INT NOT NULL,
  name VARCHAR(255) NOT NULL,
  summary TEXT,
  details TEXT,
  verdict ENUM('works','failed','unknown') NOT NULL DEFAULT 'unknown',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_verified_at TIMESTAMP NULL,
  FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
  UNIQUE KEY uq_goal_name (goal_id, name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS goal_links (
  goal_id INT NOT NULL,
  related_goal_id INT NOT NULL,
  type ENUM('part_of','similar','alternative') NOT NULL,
  note VARCHAR(500),
  PRIMARY KEY (goal_id, related_goal_id, type),
  FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
  FOREIGN KEY (related_goal_id) REFERENCES goals(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tags (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS goal_tags (
  goal_id INT NOT NULL,
  tag_id INT NOT NULL,
  PRIMARY KEY (goal_id, tag_id),
  FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
  FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sources (
  id INT AUTO_INCREMENT PRIMARY KEY,
  goal_id INT NULL,
  approach_id INT NULL,
  url VARCHAR(500) NOT NULL,
  title VARCHAR(255),
  retrieved_at TIMESTAMP NULL,
  last_checked_at TIMESTAMP NULL,
  snapshot_note TEXT,
  FOREIGN KEY (goal_id) REFERENCES goals(id) ON DELETE CASCADE,
  FOREIGN KEY (approach_id) REFERENCES approaches(id) ON DELETE CASCADE,
  CHECK (goal_id IS NOT NULL OR approach_id IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS updates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  entry_type ENUM('goal','approach','source','link') NOT NULL,
  entry_id INT NOT NULL,
  change_note TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS projects (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  repo_url VARCHAR(500),
  status ENUM('active','paused','done') NOT NULL DEFAULT 'active',
  notes TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tasks (
  id INT AUTO_INCREMENT PRIMARY KEY,
  project_id INT NOT NULL,
  title VARCHAR(255) NOT NULL,
  status ENUM('queued','in_progress','done','blocked','cancelled') NOT NULL DEFAULT 'queued',
  assignee VARCHAR(100),
  notes TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""


def connect():
    """Module-level shared connection with reconnect-on-error (remote host:
    keep queries few, never connect per request)."""
    global _conn
    with _lock:
        if _conn is None:
            _conn = pymysql.connect(
                host=config.DB_HOST, user=config.DB_USERNAME,
                password=config.DB_PASSWORD, database=config.DB_DATABASE,
                charset="utf8mb4", autocommit=True,
                cursorclass=pymysql.cursors.DictCursor,
            )
        else:
            _conn.ping(reconnect=True)
        return _conn


def query(sql, args=None, one=False):
    with connect().cursor() as cur:
        cur.execute(sql, args or ())
        rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=None):
    with connect().cursor() as cur:
        cur.execute(sql, args or ())
        return cur.lastrowid


def init_schema():
    # split: pymysql executes one statement at a time
    for stmt in SCHEMA.split(";"):
        if stmt.strip():
            execute(stmt)
