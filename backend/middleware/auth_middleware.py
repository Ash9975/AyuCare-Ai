"""Authentication middleware for Flask."""
from functools import wraps
from flask import request, jsonify, g
from typing import Optional, Callable

from backend.services.auth_service import verify_token, get_auth_service
from backend.database import SessionLocal
from backend.models.user import User


def get_current_user() -> Optional[User]:
    """Get current authenticated user from request.

    The session that loads the user is kept alive for the whole request
    (stored on ``g`` and closed by the app-context teardown hook) instead of
    being closed here.  Closing it eagerly returned a detached instance, so
    any later lazy relationship load -- e.g. ``user.conditions`` -- raised
    ``DetachedInstanceError``.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ")[1]
    payload = verify_token(token, "access")
    if not payload:
        return None

    user_id = int(payload.get("sub", 0))
    if not user_id:
        return None

    db = getattr(g, "auth_session", None)
    if db is None:
        db = SessionLocal()
        g.auth_session = db
    return db.query(User).filter(User.id == user_id, User.is_active == True).first()


def require_auth(f: Callable) -> Callable:
    """Decorator to require authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({
                "error": "unauthorized",
                "message": "Authentication required",
                "details": {"code": "AUTH_REQUIRED"}
            }), 401
        g.current_user = user
        return f(*args, **kwargs)
    return decorated_function


def optional_auth(f: Callable) -> Callable:
    """Decorator for optional authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        g.current_user = user
        return f(*args, **kwargs)
    return decorated_function


def require_role(*roles: str) -> Callable:
    """Decorator to require specific role(s)."""
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = get_current_user()
            if not user:
                return jsonify({
                    "error": "unauthorized",
                    "message": "Authentication required",
                }), 401
            if user.role.value not in roles:
                return jsonify({
                    "error": "forbidden",
                    "message": "Insufficient permissions",
                    "details": {"required_roles": roles, "current_role": user.role.value}
                }), 403
            g.current_user = user
            return f(*args, **kwargs)
        return decorated_function
    return decorator