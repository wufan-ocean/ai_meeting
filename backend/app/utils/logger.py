"""全局日志配置 — 按天 + 按大小自动轮转"""

import logging
import sys
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler, RotatingFileHandler
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = PROJECT_ROOT / "logs"

# Default level, can be overridden per logger
_DEFAULT_LEVEL = logging.INFO


def set_default_level(level: int) -> None:
    """Set the default log level for all subsequently created loggers."""
    global _DEFAULT_LEVEL
    _DEFAULT_LEVEL = level


def _get_or_create_logger(name: str, level: int | None = None) -> logging.Logger:
    """Create a logger with file rotation + console output. Idempotent."""
    if level is None:
        level = _DEFAULT_LEVEL

    # Use a dedicated namespace to avoid polluting the root logger hierarchy
    internal_name = f"meeting.{name}"
    logger = logging.getLogger(internal_name)
    if logger.handlers:
        return logger

    logger.setLevel(level)
    logger.propagate = False  # don't bubble to root

    year_month = datetime.now().strftime("%Y-%m")
    log_subdir = LOG_DIR / year_month
    log_subdir.mkdir(parents=True, exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-5s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 1) Daily rotation (keep 30 days)
    day_handler = TimedRotatingFileHandler(
        str(log_subdir / f"{name}.log"),
        when="midnight",
        interval=1,
        backupCount=30,
        encoding="utf-8",
    )
    day_handler.setFormatter(fmt)
    logger.addHandler(day_handler)

    # 2) Size rotation (100MB × 10)
    size_handler = RotatingFileHandler(
        str(log_subdir / f"{name}_size.log"),
        maxBytes=100 * 1024 * 1024,
        backupCount=10,
        encoding="utf-8",
    )
    size_handler.setFormatter(fmt)
    logger.addHandler(size_handler)

    # 3) Console
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)

    return logger


# ── Public factory functions ──────────────────────────────────────────


def setup_logger(name: str = "app", level: int | None = None) -> logging.Logger:
    """Legacy: kept for backward compatibility with old callers."""
    return _get_or_create_logger(name, level)


def get_api_logger(level: int | None = None) -> logging.Logger:
    """API request/response logger → logs/YYYY-MM/api.log"""
    return _get_or_create_logger("api", level)


def get_api_error_logger(level: int | None = None) -> logging.Logger:
    """API error (4xx/5xx) logger → logs/YYYY-MM/api_error.log"""
    return _get_or_create_logger("api_error", level)


def get_engine_logger(level: int | None = None) -> logging.Logger:
    """Transcription / voiceprint pipeline → logs/YYYY-MM/engine.log"""
    return _get_or_create_logger("engine", level)


def get_system_logger(level: int | None = None) -> logging.Logger:
    """System lifecycle (startup, shutdown, recovery) → logs/YYYY-MM/system.log"""
    return _get_or_create_logger("system", level)
