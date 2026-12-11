import csv
import json
import logging
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RegistroVenta:
    """Representa una fila limpia y validada del archivo CSV."""

    id_venta: int
    categoria: str
    monto: Decimal
    estado: str


def ingerir_csv(
    ruta_csv: Path, logger: logging.Logger
) -> tuple[list[RegistroVenta], int]:
    """Lee un archivo CSV, valida cada fila y registra eventos según su severidad."""
    if not ruta_csv.exists():
        logger.critical("Archivo CSV no encontrado en la ruta: %s", ruta_csv)
        raise FileNotFoundError(f"No existe el archivo: {ruta_csv}")

    logger.info("Iniciando ingesta desde '%s'", ruta_csv.name)
    registros_validos: list[RegistroVenta] = []
    filas_descartadas = 0

    with ruta_csv.open(mode="r", encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)

        for num_fila, fila in enumerate(lector, start=2):  # Fila 1 es el encabezado
            logger.debug("Analizando fila #%d: %s", num_fila, fila)
            try:
                id_raw = (fila.get("id") or "").strip()
                categoria = (fila.get("categoria") or "").strip()
                monto_raw = (fila.get("monto") or "").strip()
                estado = (fila.get("estado") or "").strip().lower()

                if not id_raw or not categoria or not monto_raw or not estado:
                    raise ValueError("Campos obligatorios vacíos")

                id_venta = int(id_raw)
                monto = Decimal(monto_raw)

                if monto <= Decimal(0):
                    raise ValueError(f"Monto no positivo ({monto})")

                registros_validos.append(
                    RegistroVenta(
                        id_venta=id_venta,
                        categoria=categoria,
                        monto=monto,
                        estado=estado,
                    )
                )
            except (ValueError, InvalidOperation) as error:
                filas_descartadas += 1
                logger.warning(
                    "Fila #%d omitida por datos inválidos: %s", num_fila, error
                )

    logger.info(
        "Ingesta finalizada: %d registros válidos, %d filas descartadas.",
        len(registros_validos),
        filas_descartadas,
    )
    return registros_validos, filas_descartadas


def calcular_metricas(
    registros: list[RegistroVenta],
    filas_descartadas: int,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Calcula métricas financieras y operativas a partir de los registros válidos."""
    logger.debug("Calculando métricas sobre %d registros válidos", len(registros))

    completadas = [r for r in registros if r.estado == "completado"]
    pendientes = [r for r in registros if r.estado != "completado"]

    ingreso_total = sum((r.monto for r in completadas), Decimal("0.00"))
    ticket_promedio = (
        (ingreso_total / len(completadas)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if completadas
        else Decimal("0.00")
    )

    ingresos_por_categoria: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for reg in completadas:
        ingresos_por_categoria[reg.categoria] += reg.monto

    if not completadas:
        logger.error(
            "No se encontraron ventas en estado 'completado' para calcular ingresos."
        )

    return {
        "generado_en": datetime.now().isoformat(timespec="seconds"),
        "resumen_ingesta": {
            "registros_validos": len(registros),
            "filas_descartadas": filas_descartadas,
            "ventas_completadas": len(completadas),
            "ventas_no_completadas": len(pendientes),
        },
        "metricas_financieras": {
            "ingreso_total_completado": float(ingreso_total),
            "ticket_promedio": float(ticket_promedio),
            "desglose_por_categoria": {
                cat: float(total)
                for cat, total in sorted(ingresos_por_categoria.items())
            },
        },
        "detalle_ventas_validas": [
            {**asdict(r), "monto": float(r.monto)} for r in registros
        ],
    }


def exportar_json(
    reporte: dict[str, Any], ruta_salida: Path, logger: logging.Logger
) -> None:
    """Exporta el diccionario de métricas a un archivo JSON formateado."""
    try:
        with ruta_salida.open(mode="w", encoding="utf-8") as archivo:
            json.dump(reporte, archivo, indent=2, ensure_ascii=False)
        logger.info("Reporte exportado exitosamente a '%s'", ruta_salida)
    except OSError as error:
        logger.error(
            "Fallo de escritura al exportar JSON en '%s': %s", ruta_salida, error
        )
        raise
