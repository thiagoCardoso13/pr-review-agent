"""Deliberately flawed example, used to demonstrate the reviewer. Not part of the package."""


def search(db, term):
    return db.execute(f"SELECT * FROM users WHERE name LIKE '%{term}%'").fetchall()


def export(path, rows):
    handle = open(path, "w")
    for row in rows:
        handle.write(f"{row}\n")
