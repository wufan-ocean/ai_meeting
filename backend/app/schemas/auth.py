from pydantic import BaseModel, ConfigDict


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "token_type": "Bearer",
                        "expires_in": 86400,
                        "user": {
                            "id": 1,
                            "username": "admin",
                            "role": "admin",
                            "display_name": "管理员"
                        }
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: "UserInfo"


class RefreshRequest(BaseModel):
    access_token: str


class RefreshResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "code": 200,
                    "message": "success",
                    "data": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "expires_in": 86400
                    },
                    "timestamp": "2026-05-07T15:54:25.531196+08:00",
                    "request_id": "a411303c-5324-4275-bb11-c6753e39a131"
                }
            ]
        }
    )

    access_token: str
    expires_in: int


class UserInfo(BaseModel):
    id: int
    username: str
    role: str
    display_name: str
