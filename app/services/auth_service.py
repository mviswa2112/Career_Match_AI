
from dataclasses import dataclass
from enum import StrEnum
from hashlib import scrypt, sha256
from secrets import token_urlsafe, token_bytes, compare_digest
from threading import RLock
from time import monotonic
from uuid import uuid4


class Role(StrEnum):
    CANDIDATE = "candidate"
    RECRUITER = "recruiter"
    ADMIN = "admin"


class Action(StrEnum):
    APPLY = "apply"
    IMPORT_JOBS = "import_jobs"
    EDIT_JOB = "edit_job"
    LIST_USERS = "list_users"


GRANTS = {
    Role.CANDIDATE: {Action.APPLY},
    Role.RECRUITER: {Action.IMPORT_JOBS, Action.EDIT_JOB},
    Role.ADMIN: {Action.LIST_USERS, Action.EDIT_JOB},
}


class Unauthorized(Exception):
    pass


class Forbidden(Exception):
    pass


@dataclass(frozen=True)
class User:
    id: str
    email: str
    role: Role


def derive(password, salt):
    return scrypt(password.encode(), salt=salt, n=2**15, r=8, p=3,
                  maxmem=64*1024*1024)


def digest(token):
    return sha256(token.encode()).digest()


class AuthService:
    def __init__(self, clock=monotonic):
        self.clock = clock
        self._accounts = {}
        self._sessions = {}
        self._lock = RLock()
        self._dummy = (None, token_bytes(16), token_bytes(64))

    def register(self, email, password):
        return self.provision(email, password, Role.CANDIDATE)

    def provision(self, email, password, role):
        email = email.strip().lower()
        if not 12 <= len(password) <= 256 or not email:
            raise ValueError("Invalid credentials format")
        user = User(str(uuid4()), email, Role(role))
        salt = token_bytes(16)
        hashed = derive(password, salt)
        with self._lock:
            if email in self._accounts:
                raise ValueError("Email already registered")
            self._accounts[email] = (user, salt, hashed)
        return user

    def login(self, email, password):
        with self._lock:
            user, salt, expected = self._accounts.get(email.strip().lower(), self._dummy)
        if not compare_digest(derive(password, salt), expected) or user is None:
            raise Unauthorized
        token = token_urlsafe(32)
        with self._lock:
            now = self.clock()
            self._sessions = {k: v for k, v in self._sessions.items() if v[1] > now}
            self._sessions[digest(token)] = (user, now + 1800)
        return token

    def authenticate(self, token):
        with self._lock:
            session = self._sessions.get(digest(token))
            if not session or self.clock() >= session[1]:
                raise Unauthorized
            return session[0]

    def logout(self, token):
        with self._lock:
            self._sessions.pop(digest(token), None)

    def authorize(self, token, action, *, owner_id=None):
        user = self.authenticate(token)
        if action not in GRANTS[user.role]:
            raise Forbidden
        # Future job service must load owner_id from the stored job.
        if action == Action.EDIT_JOB and user.role != Role.ADMIN and owner_id != user.id:
            raise Forbidden
        return user

    def list_users(self, token):
        self.authorize(token, Action.LIST_USERS)
        with self._lock:
            return [record[0] for record in self._accounts.values()]
