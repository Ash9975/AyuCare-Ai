"""Authentication service with JWT tokens."""
import hashlib
import hmac
import logging
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from backend.models.user import User, UserSession, UserRole
from backend.schemas.auth import UserRegister, UserLogin, TokenResponse, TokenRefresh
from backend.database import SessionLocal


# Configuration
#
# The secret signs every access and refresh token. Falling back to a random
# value keeps local development working with no .env, but it is per-process:
# each restart mints a new one (logging every user out) and each gunicorn
# worker would mint its own (rejecting tokens issued by its siblings). So the
# fallback stays, loudly flagged, and JWT_SECRET_KEY is a hard requirement for
# deployment.
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_urlsafe(32)
    logging.getLogger(__name__).warning(
        "JWT_SECRET_KEY is not set -- using an ephemeral secret. Sessions will "
        "not survive a restart and tokens will not be shared between gunicorn "
        "workers. Set JWT_SECRET_KEY before deploying."
    )
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))
REMEMBER_ME_EXPIRE_DAYS = int(os.getenv("REMEMBER_ME_EXPIRE_DAYS", "90"))

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT refresh token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str, token_type: str = "access") -> Optional[dict]:
    """Verify and decode JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != token_type:
            return None
        return payload
    except JWTError:
        return None


def hash_token(token: str) -> str:
    """Hash a session/refresh token for storage.

    Refresh tokens are JWTs (~184 bytes), which exceed bcrypt's 72-byte input
    limit and make bcrypt the wrong tool anyway: tokens are high-entropy, so a
    fast cryptographic hash (SHA-256) is both correct and sufficient.  Passwords
    remain bcrypt-protected via ``pwd_context`` above, since those are
    low-entropy and benefit from a slow KDF.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_token_hash(token: str, token_hash: str) -> bool:
    """Verify token against the stored SHA-256 hash (constant-time compare)."""
    return hmac.compare_digest(hash_token(token), token_hash or "")


class AuthService:
    """Authentication service."""

    def __init__(self, db: Session):
        self.db = db

    def register(self, data: UserRegister, ip_address: str = None, user_agent: str = None) -> Tuple[User, TokenResponse]:
        """Register new user."""
        # Check if email exists
        existing = self.db.query(User).filter(User.email == data.email).first()
        if existing:
            raise ValueError("Email already registered")

        # Create user
        user = User(
            email=data.email,
            name=data.name,
            role=UserRole.PATIENT,
        )
        user.set_password(data.password)

        # Handle consents
        if data.consent_terms:
            from backend.models.consent import Consent, ConsentType, ConsentStatus
            consent = Consent(
                user=user,
                consent_type=ConsentType.TERMS_OF_SERVICE,
                status=ConsentStatus.GRANTED,
                version="1.0",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            consent.grant(ip_address, user_agent)
            self.db.add(consent)

        if data.consent_privacy:
            from backend.models.consent import Consent, ConsentType, ConsentStatus
            consent = Consent(
                user=user,
                consent_type=ConsentType.PRIVACY_POLICY,
                status=ConsentStatus.GRANTED,
                version="1.0",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            consent.grant(ip_address, user_agent)
            self.db.add(consent)

        if data.consent_medical:
            from backend.models.consent import Consent, ConsentType, ConsentStatus
            consent = Consent(
                user=user,
                consent_type=ConsentType.MEDICAL_DISCLAIMER,
                status=ConsentStatus.GRANTED,
                version="1.0",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            consent.grant(ip_address, user_agent)
            self.db.add(consent)

        if data.consent_data_processing:
            from backend.models.consent import Consent, ConsentType, ConsentStatus
            consent = Consent(
                user=user,
                consent_type=ConsentType.DATA_PROCESSING,
                status=ConsentStatus.GRANTED,
                version="1.0",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            consent.grant(ip_address, user_agent)
            self.db.add(consent)

        # Set language preference
        from backend.models.preference import Preference, Language
        preference = Preference(
            user=user,
            language=Language(data.language) if data.language in [l.value for l in Language] else Language.ENGLISH,
        )

        self.db.add(user)
        self.db.add(preference)
        self.db.commit()
        self.db.refresh(user)

        # Create tokens
        tokens = self.create_tokens(user, remember_me=False)

        return user, tokens

    def login(self, data: UserLogin, ip_address: str = None, user_agent: str = None) -> Tuple[User, TokenResponse]:
        """Authenticate user and create tokens."""
        user = self.db.query(User).filter(User.email == data.email).first()
        if not user:
            raise ValueError("Invalid credentials")

        if not user.verify_password(data.password):
            raise ValueError("Invalid credentials")

        if not user.is_active:
            raise ValueError("Account is deactivated")

        # Update login info
        user.last_login = datetime.utcnow()
        user.login_count += 1

        # Create tokens
        tokens = self.create_tokens(user, remember_me=data.remember_me, ip_address=ip_address, user_agent=user_agent)

        self.db.commit()
        self.db.refresh(user)

        return user, tokens

    def create_tokens(self, user: User, remember_me: bool = False, ip_address: str = None, user_agent: str = None) -> TokenResponse:
        """Create access and refresh tokens."""
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        if remember_me:
            refresh_token_expires = timedelta(days=REMEMBER_ME_EXPIRE_DAYS)
        else:
            refresh_token_expires = timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value,
        }

        access_token = create_access_token(token_data, access_token_expires)
        refresh_token = create_refresh_token(token_data, refresh_token_expires)

        # Store refresh token hash
        session = UserSession(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            device_info=user_agent,
            ip_address=ip_address,
            expires_at=datetime.utcnow() + refresh_token_expires,
        )
        self.db.add(session)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=user.to_dict(),
        )

    def refresh_tokens(self, data: TokenRefresh, ip_address: str = None, user_agent: str = None) -> TokenResponse:
        """Refresh access token using refresh token."""
        payload = verify_token(data.refresh_token, "refresh")
        if not payload:
            raise ValueError("Invalid refresh token")

        user_id = int(payload.get("sub"))
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise ValueError("User not found or inactive")

        # Verify session exists and is valid
        session = self.db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.revoked == False,
        ).first()

        if not session or not verify_token_hash(data.refresh_token, session.token_hash):
            raise ValueError("Invalid refresh token")

        if not session.is_valid():
            raise ValueError("Refresh token expired")

        # Revoke old session
        session.revoke()

        # Create new tokens
        tokens = self.create_tokens(user, remember_me=False, ip_address=ip_address, user_agent=user_agent)

        return tokens

    def logout(self, user_id: int, refresh_token: str = None) -> bool:
        """Logout user - revoke session."""
        if refresh_token:
            session = self.db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.revoked == False,
            ).first()
            if session and verify_token_hash(refresh_token, session.token_hash):
                session.revoke()
                self.db.commit()
                return True
        else:
            # Revoke all sessions
            sessions = self.db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.revoked == False,
            ).all()
            for session in sessions:
                session.revoke()
            self.db.commit()
            return True
        return False

    def verify_email(self, user_id: int, token: str) -> bool:
        """Verify email with token."""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return False

        if user.verify_email_token(token):
            user.email_verified = True
            user.email_verification_token = None
            user.email_verification_expires = None
            self.db.commit()
            return True
        return False

    def request_password_reset(self, email: str) -> Optional[str]:
        """Request password reset token."""
        user = self.db.query(User).filter(User.email == email).first()
        if not user:
            return None  # Don't reveal if email exists

        token = user.generate_password_reset_token()
        self.db.commit()
        return token

    def reset_password(self, token: str, new_password: str) -> bool:
        """Reset password with token."""
        # Find user with this reset token
        users = self.db.query(User).filter(User.password_reset_token == token).all()
        for user in users:
            if user.verify_reset_token(token):
                user.set_password(new_password)
                user.password_reset_token = None
                user.password_reset_expires = None
                # Revoke all sessions for security
                sessions = self.db.query(UserSession).filter(
                    UserSession.user_id == user.id,
                    UserSession.revoked == False,
                ).all()
                for session in sessions:
                    session.revoke()
                self.db.commit()
                return True
        return False

    def get_current_user(self, token: str) -> Optional[User]:
        """Get user from access token."""
        payload = verify_token(token, "access")
        if not payload:
            return None

        user_id = int(payload.get("sub"))
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            return None
        return user


def get_auth_service() -> AuthService:
    """Dependency to get auth service with DB session."""
    db = SessionLocal()
    try:
        yield AuthService(db)
    finally:
        db.close()