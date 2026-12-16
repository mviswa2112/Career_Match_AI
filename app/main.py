from fastapi.exceptions import RequestValidationError
import os
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from app.services.auth_service import Action, AuthService, Forbidden, Role, Unauthorized


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: SecretStr = Field(min_length=12, max_length=256)


def bearer(credentials=Depends(HTTPBearer(auto_error=False))):
    if not credentials:
        raise Unauthorized
    return credentials.credentials


def create_app(auth):
    app = FastAPI(title="Job platform access demo")

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Provide only email and password (12 to 256 characters)"}, 422)

    @app.exception_handler(Unauthorized)
    async def unauthorized(request, exc):
        return JSONResponse({"detail": "Invalid credentials or session"}, 401,
                            headers={"WWW-Authenticate": "Bearer"})

    @app.exception_handler(Forbidden)
    async def forbidden(request, exc):
        return JSONResponse({"detail": "Permission denied"}, 403)

    @app.post("/auth/register", status_code=201)
    def register(data: Credentials):
        try:
            return auth.register(data.email, data.password.get_secret_value())
        except ValueError as error:
            raise HTTPException(409, str(error)) from error

    @app.post("/auth/login")
    def login(data: Credentials, response: Response):
        response.headers["Cache-Control"] = "no-store"
        token = auth.login(data.email, data.password.get_secret_value())
        return {"access_token": token, "token_type": "bearer", "expires_in": 1800}

    @app.get("/auth/me")
    def me(token=Depends(bearer)):
        return auth.authenticate(token)

    @app.post("/auth/logout", status_code=204)
    def logout(token=Depends(bearer)):
        auth.logout(token)

    @app.get("/admin/users")
    def users(token=Depends(bearer)):
        return auth.list_users(token)

    @app.get("/checks/apply")
    def apply(token=Depends(bearer)):
        return auth.authorize(token, Action.APPLY)

    @app.get("/checks/import-jobs")
    def import_jobs(token=Depends(bearer)):
        return auth.authorize(token, Action.IMPORT_JOBS)

    return app


def demo():
    auth = AuthService()
    for role in (Role.ADMIN, Role.RECRUITER):
        password = os.getenv(role.name + "_PASSWORD")
        if password:
            auth.provision(f"{role.value}@example.com", password, role)
    return create_app(auth)
