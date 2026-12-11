import logging
import sys
from pathlib import Path


def configurar_logger(
    nombre: str = "ingesta_csv",
    archivo_log: Path = Path("proceso_ingesta.log"),
) -> logging.Logger:
    """Configura un logger con salida dual: consola (INFO+) y archivo (DEBUG+)."""
    logger = logging.getLogger(nombre)
    logger.setLevel(logging.DEBUG)

    # Evita duplicar handlers si se llama varias veces
    if logger.handlers:
        return logger

    formato = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 1. Handler de Consola: muestra INFO, WARNING, ERROR y CRITICAL
    consola_handler = logging.StreamHandler(sys.stdout)
    consola_handler.setLevel(logging.INFO)
    consola_handler.setFormatter(formato)

    # 2. Handler de Archivo: registra absolutamente todo desde DEBUG
    archivo_handler = logging.FileHandler(archivo_log, mode="w", encoding="utf-8")
    archivo_handler.setLevel(logging.DEBUG)
    archivo_handler.setFormatter(formato)

    logger.addHandler(consola_handler)
    logger.addHandler(archivo_handler)

    return logger
