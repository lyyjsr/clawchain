from __future__ import annotations

import shutil
from pathlib import Path
from typing import Sequence

BLOCKED_SYSTEM_DIRS = {
    "/etc",
    "/proc",
    "/sys",
    "/dev",
    "/boot",
    "/run",
    "/root",
    "/var/run",
    "/sbin",
    "/usr/sbin",
}

PROTECTED_EXTENSIONS = {
    ".env",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
}


class PathSecurityError(Exception):
    pass


def _check_blocked(target: Path) -> None:
    target_str = str(target)
    for blocked in BLOCKED_SYSTEM_DIRS:
        if target_str == blocked or target_str.startswith(blocked + "/"):
            raise PathSecurityError(f"禁止访问系统目录: {blocked}")


def validate_path(path: str, root_dir: str) -> Path:
    root = Path(root_dir).resolve()
    if not root.exists():
        raise PathSecurityError(f"根目录不存在: {root}")
    target = (root / path).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise PathSecurityError(f"路径 '{path}' 逃逸出了工作区边界 '{root}'")
    _check_blocked(target)
    return target


def validate_path_for_fs(
    path: str,
    root_dir: str,
    readonly_dirs: Sequence[str],
    project_root: Path,
    is_write: bool,
) -> Path:
    if not readonly_dirs:
        if is_write:
            return validate_path_relaxed(path, root_dir)
        return validate_path(path, root_dir)
    clean = path.strip().replace("\\", "/").lstrip("/")
    for rd in readonly_dirs:
        rd_clean = rd.strip().replace("\\", "/").rstrip("/")
        if not rd_clean:
            continue
        if clean == rd_clean or clean.startswith(rd_clean + "/"):
            target = (project_root / clean).resolve()
            try:
                target.relative_to(project_root.resolve())
            except ValueError:
                raise PathSecurityError(f"路径 '{path}' 逃逸出项目根")
            _check_blocked(target)
            if is_write:
                raise PathSecurityError(f"路径 '{path}' 在只读白名单内，禁止写入")
            if not target.exists():
                raise PathSecurityError(f"路径不存在: '{path}'")
            return target
    if is_write:
        return validate_path_relaxed(path, root_dir)
    return validate_path(path, root_dir)


def validate_path_relaxed(path: str, root_dir: str) -> Path:
    root = Path(root_dir).resolve()
    if Path(path).is_absolute():
        target = Path(path).resolve()
    else:
        target = (root / path).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise PathSecurityError(f"路径 '{path}' 逃逸出了工作区边界 '{root}'")
    _check_blocked(target)
    return target


def is_protected_file(path: Path) -> bool:
    return path.suffix.lower() in PROTECTED_EXTENSIONS


def write_atomic(path: Path, content: str, encoding: str = "utf-8") -> None:
    tmp_path = path.with_suffix(path.suffix + ".clw_tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(content, encoding=encoding)
        shutil.move(str(tmp_path), str(path))
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise
