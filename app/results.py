from app import db


def results_for(user_id, conn=None):
    """The user's own results, oldest first: (subject, score, taken_on)."""
    conn = conn or db.connect()
    rows = conn.execute(
        "SELECT subject, score, taken_on FROM results WHERE taken_by = ? ORDER BY taken_on, id",
        (user_id,),
    )
    return [tuple(row) for row in rows]
