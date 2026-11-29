import logging


def setup_logging(level: str = "INFO") -> None:
    """Configure logging: time | level | module name | message."""
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
