"""Gọi và bảo vệ API nội bộ giữa các service."""

import hmac

import httpx
from fastapi import Header

from .config import get_settings
from .errors import ApiError


def require_internal(x_internal_key: str = Header(default="")) -> None:
    """Chỉ gateway và các service khác (biết INTERNAL_API_KEY) mới gọi được."""
    if not hmac.compare_digest(x_internal_key, get_settings().internal_api_key):
        raise ApiError(403, "FORBIDDEN", "Không có quyền gọi API nội bộ")


def current_user_id(x_user_id: str = Header(default="")) -> int:
    """Gateway đã xác thực JWT và chuyển id người dùng qua header X-User-Id."""
    if not x_user_id.isdigit():
        raise ApiError(401, "UNAUTHENTICATED", "Chưa đăng nhập")
    return int(x_user_id)


class ServiceClient:
    def __init__(self, base_url: str, name: str, timeout: float = 10.0):
        self.name = name
        self._client = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={"X-Internal-Key": get_settings().internal_api_key},
        )

    def call(self, method: str, path: str, **kwargs) -> dict:
        """Trả về JSON khi 2xx. Lỗi nghiệp vụ của service kia được ném lại nguyên mã,
        lỗi mạng thành ServiceUnavailable để bên gọi biết là chưa rõ kết quả."""
        try:
            resp = self._client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise ServiceUnavailable(self.name, str(exc)) from exc
        if resp.status_code >= 500:
            raise ServiceUnavailable(self.name, f"HTTP {resp.status_code}")
        data = resp.json() if resp.content else {}
        if resp.status_code >= 400:
            err = data.get("error", {})
            raise ApiError(
                resp.status_code,
                err.get("code", "UPSTREAM_ERROR"),
                err.get("message", f"{self.name} trả lỗi {resp.status_code}"),
            )
        return data


class ServiceUnavailable(ApiError):
    def __init__(self, service: str, detail: str):
        super().__init__(503, "SERVICE_UNAVAILABLE", f"Không kết nối được {service}")
        self.service = service
        self.detail = detail
