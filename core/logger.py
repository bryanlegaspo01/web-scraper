"""Logging setup"""

import logging
import os


def get_logger(name, log_file=None):
    """Get configured logger instance"""
    logger = logging.getLogger(name)

    if logger.hasHandlers():  # avoid duplicate handlers
        return logger

    logger.setLevel(logging.INFO)  # set minimum level

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)

    # Formatter
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    ch.setFormatter(formatter)

    logger.addHandler(ch)

    # File handler (optional)
    if log_file:
        try:
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            fh = logging.FileHandler(log_file)
            fh.setLevel(logging.INFO)
            fh.setFormatter(formatter)
            logger.addHandler(fh)
        except OSError as e:
            logger.warning("Could not create log file %s: %s", log_file, e)

    return logger
