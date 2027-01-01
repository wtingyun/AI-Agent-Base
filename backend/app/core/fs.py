from pathlib import Path

from app.core.config import settings


def ensure_dirs() -> list[Path]:
    """幂等地确保运行期目录存在。返回实际创建的目录（便于日志）。"""
    created: list[Path] = []
    for d in (settings.upload_dir, settings.upload_dir / "raw"):
        if not d.exists():
            d.mkdir(parents=True, exist_ok=True)
            created.append(d)
    return created


def check_writable() -> tuple[bool, str]:
    """启动自检：目录可写吗？返回 (ok, 说明)。"""
    d = settings.upload_dir
    try:
        probe = d / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return True, str(d)
    except Exception as exc:  # noqa: BLE001
        return False, f"{d} 不可写: {exc}"
