#!/bin/bash
# Inicialización de la base (solo corre la primera vez, cuando el volumen pgdata está vacío).
# Crea el modelo en estrella, carga las dimensiones con COPY, declara llaves e índices,
# y crea las vistas de BI y de monitoreo. Los scripts están montados en /sql.
set -euo pipefail
for f in 01_esquema.sql 02_carga_dimensiones.sql 03_restricciones_indices.sql 04_vistas_bi.sql 05_control_monitoreo.sql; do
    echo "== Ejecutando $f"
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -f "/sql/$f"
done
echo "== Base inicializada. Siguiente paso: cargar hechos con  docker compose --profile carga run --rm cargador"
