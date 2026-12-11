# Who is logged in. Two made-up users; a session token maps to a user id.
_USERS = {
    "anna": {"name": "Anna Example", "role": "admin"},
    "bram": {"name": "Bram Example", "role": "member"},
}

_SESSIONS = {
    "token-anna": "anna",
    "token-bram": "bram",
}


def current_user(token):
    """The logged-in user's id, or None for an unknown token."""
    return _SESSIONS.get(token)
