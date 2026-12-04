import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_nutrition_refresh_logger() -> logging.Logger:
    """Write nutrition refresh diagnostics to a workspace log file."""
    logger = logging.getLogger("alma.nutrition_refresh")
    logger.setLevel(logging.INFO)
    if not any(getattr(handler, "_alma_nutrition_refresh", False) for handler in logger.handlers):
        log_dir = Path(__file__).resolve().parents[2] / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            log_dir / "nutrition_refresh.log",
            maxBytes=2_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        handler._alma_nutrition_refresh = True
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        logger.addHandler(handler)
    return logger


def setup_logger(name: str) -> logging.Logger:
    """
    Sets up structured logger.
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
