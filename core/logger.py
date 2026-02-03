"""Logging setup"""
import logging

def get_logger(name, log_file=None):
    """Get configured logger instance"""
    logger = logging.getLogger(name)
    return logger
