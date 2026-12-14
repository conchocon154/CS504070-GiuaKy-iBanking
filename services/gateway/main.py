"""API Gateway: điểm vào duy nhất của client.

- Xác thực JWT, gắn X-User-Id cho service phía sau.
- Gắn X-Internal-Key, nên client không gọi thẳng được service nghiệp vụ.
- Chỉ mở các đường dẫn công khai; /internal/* của service không đi qua đây được.
- Phục vụ giao diện React đã build (frontend/dist).
"""

import asyncio
from contextlib import asynccontextmanager

import httpx
import jwt
from fastapi import Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from services.common.app import create_app
from services.common.config import ROOT, get_settings
from services.common.errors import ApiError

settings = get_settings()
SERVICES = {
    "identity": settings.identity_url,
    "account": settings.account_url,
    "tuition": settings.tuition_url,
    "payment": settings.payment_url,
    "notification": settings.notification_url,
}
clients: dict[str, httpx.AsyncClient] = {}


@asynccontextmanager
async def lifespan(_app):
    for name, url in SERVICES.items():
        clients[name] = httpx.AsyncClient(
            base_url=url, timeout=60,
            headers={"X-Internal-Key": settings.internal_api_key},
        )
    yield
    for c in clients.values():
        await c.aclose()


app = create_app("api-gateway", "Cổng API của phân hệ thanh toán học phí iBanking",
                 internal_only=False, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def authenticated_user(authorization: str = Header(default="")) -> int:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise ApiError(401, "UNAUTHENTICATED", "Chưa đăng nhập")
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "TOKEN_EXPIRED", "Phiên đăng nhập đã hết hạn")
    except jwt.InvalidTokenError:
        raise ApiError(401, "UNAUTHENTICATED", "Token không hợp lệ")
    return int(claims["sub"])


async def forward(service: str, request: Request, path: str, user_id: int | None = None):
    headers = {"Content-Type": "application/json"}
    if user_id is not None:
        headers["X-User-Id"] = str(user_id)
    try:
        resp = await clients[service].request(
            request.method, path, params=request.query_params,
            content=await request.body(), headers=headers,
        )
    except httpx.HTTPError:
        raise ApiError(503, "SERVICE_UNAVAILABLE", f"Không kết nối được {service}-service")
    return relay(resp, service)


def relay(resp: httpx.Response, service: str) -> JSONResponse:
    try:
        content = resp.json() if resp.content else None
    except ValueError:
        # Service lỗi 500 trả về text thay vì JSON.
        raise ApiError(502, "UPSTREAM_ERROR", f"{service}-service gặp lỗi khi xử lý yêu cầu")
    return JSONResponse(status_code=resp.status_code, content=content)


@app.post("/api/auth/login", tags=["auth"])
async def login(request: Request):
    return await forward("identity", request, "/auth/login")


@app.get("/api/me", tags=["users"])
async def me(user_id: int = Depends(authenticated_user)):
    """Gộp hồ sơ (identity) và số dư (account) cho màn hình người nộp tiền."""
    headers = {"X-User-Id": str(user_id)}
    try:
        profile, account = await asyncio.gather(
            clients["identity"].get("/users/me", headers=headers),
            clients["account"].get("/accounts/me", headers=headers),
        )
    except httpx.HTTPError:
        raise ApiError(503, "SERVICE_UNAVAILABLE", "Không lấy được thông tin tài khoản")
    for name, r in (("identity", profile), ("account", account)):
        if r.status_code != 200:
            return relay(r, name)
    acc = account.json()
    return {**profile.json(), "account_number": acc["account_number"],
            "balance": acc["balance"]}


@app.get("/api/tuitions/{student_id}", tags=["tuitions"])
async def tuition_lookup(student_id: str, request: Request,
                         user_id: int = Depends(authenticated_user)):
    return await forward("tuition", request, f"/tuitions/{student_id}", user_id)


@app.api_route("/api/payments", methods=["GET", "POST"], tags=["payments"])
async def payments_root(request: Request, user_id: int = Depends(authenticated_user)):
    return await forward("payment", request, "/payments", user_id)


@app.api_route("/api/payments/{rest:path}", methods=["GET", "POST"], tags=["payments"])
async def payments(rest: str, request: Request, user_id: int = Depends(authenticated_user)):
    if ".." in rest or "//" in rest:
        raise ApiError(404, "NOT_FOUND", "Không có API này")
    return await forward("payment", request, f"/payments/{rest}", user_id)


@app.get("/api/health", tags=["health"])
async def health_all():
    async def check(name):
        try:
            r = await clients[name].get("/health", timeout=3)
            return name, "ok" if r.status_code == 200 else f"HTTP {r.status_code}"
        except httpx.HTTPError:
            return name, "down"

    results = dict(await asyncio.gather(*(check(n) for n in SERVICES)))
    healthy = all(v == "ok" for v in results.values())
    return JSONResponse(status_code=200 if healthy else 503,
                        content={"gateway": "ok", "services": results})


DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            raise ApiError(404, "NOT_FOUND", "Không có API này")
        file = DIST / full_path
        if full_path and file.is_file() and DIST in file.resolve().parents:
            return FileResponse(file)
        # index.html không được cache: build lại giao diện thì trình duyệt lấy ngay bundle mới
        # (các file trong /assets có hash trong tên nên cache thoải mái).
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
