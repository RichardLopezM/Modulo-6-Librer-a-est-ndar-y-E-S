from pathlib import Path

from logger_config import configurar_logger
from procesador_csv import calcular_metricas, exportar_json, ingerir_csv


def crear_csv_muestra(ruta: Path) -> None:
    """Crea un archivo CSV de prueba con casos válidos y errores controlados."""
    contenido = "id,categoria,monto,estado\n1,Electrónica,1250.50,completado\n2,Hogar,340.00,completado\n3,Electrónica,899.99,pendiente\n4,Oficina,-50.00,completado\n5,Hogar,abc,completado\n6,,120.00,completado\n7,Oficina,450.75,completado"
    ruta.write_text(contenido, encoding="utf-8")


def ejecutar_laboratorio() -> None:
    logger = configurar_logger()
    ruta_csv = Path("ventas_entrada.csv")
    ruta_json = Path("reporte_metricas.json")

    crear_csv_muestra(ruta_csv)

    try:
        registros, descartadas = ingerir_csv(ruta_csv, logger)
        metricas = calcular_metricas(registros, descartadas, logger)
        exportar_json(metricas, ruta_json, logger)
    except Exception as error:
        logger.critical("Ejecución abortada por error no recuperable: %s", error)
        raise


if __name__ == "__main__":
    ejecutar_laboratorio()
