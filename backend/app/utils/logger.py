from loguru import logger
import sys

def setup_logger(level: str = "DEBUG", is_prod: bool = False):
    logger.remove()
    fmt = "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {name}:{function}:{line} | {message}"
    if is_prod:
        logger.add(sys.stdout, level=level, format=fmt, backtrace=False, diagnose=False)
    else:
        logger.add(sys.stderr, level=level, format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | <cyan>{message}</cyan>", backtrace=True, diagnose=True)
    return logger
