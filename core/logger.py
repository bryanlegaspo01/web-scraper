"""Logging setup"""
import logging


def get_logger(name, log_file=None):
    """Get configured logger instance"""
    logger = logging.getLogger(name)

    if logger.hasHandlers():  # avoid duplicate handlers
        return logger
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
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.INFO)
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    return logger