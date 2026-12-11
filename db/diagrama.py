"""Genera el diagrama físico del modelo en estrella (docs/db/diagrama_modelo_estrella.svg)
leyendo directamente db/sql/01_esquema.sql y 03_restricciones_indices.sql, para que siempre
coincida con el SQL. Solo usa la librería estándar.

Uso:  python db/diagrama.py
"""
import re
from html import escape
from pathlib import Path

DB = Path(__file__).resolve().parent
SALIDA = DB.parent / "docs" / "db" / "diagrama_modelo_estrella.svg"

FILA, CAB = 18, 30
# Posición (x, y, ancho) de cada tabla
POS = {
    "fact_flights":          (560, 90, 400),
    "dim_fecha":             (40, 90, 380),
    "dim_airline":           (40, 470, 380),
    "dim_grupo_distancia":   (40, 680, 380),
    "dim_causa_cancelacion": (40, 790, 380),
    "dim_airport":           (1100, 90, 380),
    "dim_bloque_horario":    (1100, 470, 380),
    "dim_grupo_retraso":     (1100, 580, 380),
}


def leer_tablas():
    ddl = (DB / "sql" / "01_esquema.sql").read_text(encoding="utf-8")
    tablas = {}
    for nombre, cuerpo in re.findall(r"CREATE TABLE dw\.(\w+) \((.*?)\n\)", ddl, re.S):
        cols = []
        for linea in cuerpo.splitlines():
            m = re.match(r"\s+([a-z_0-9]+)\s+([A-Z]+(?:\(\d+(?:,\d+)?\))?)(.*)", linea)
            if m:
                tipo = m.group(2) + (" GEN" if "GENERATED" in m.group(3) else "")
                cols.append((m.group(1), tipo, "PRIMARY KEY" in m.group(3)))
        tablas[nombre] = cols
    restr = (DB / "sql" / "03_restricciones_indices.sql").read_text(encoding="utf-8")
    fks = re.findall(r"FOREIGN KEY \((\w+)\)\s+REFERENCES dw\.(\w+) \((\w+)\)", restr)
    pk_hechos = re.search(r"pk_fact_flights PRIMARY KEY \(([^)]+)\)", restr).group(1).replace(" ", "").split(",")
    tablas["fact_flights"] = [(c, t, c in pk_hechos) for c, t, _ in tablas["fact_flights"]]
    return tablas, fks


def y_col(tabla, col, tablas):
    x, y, w = POS[tabla]
    i = [c for c, _, _ in tablas[tabla]].index(col)
    return y + CAB + i * FILA + FILA / 2


def main():
    tablas, fks = leer_tablas()
    fk_cols = {c for c, _, _ in fks}
    alto = max(y + CAB + len(tablas[t]) * FILA for t, (x, y, w) in POS.items()) + 60
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1520" height="{alto}" viewBox="0 0 1520 {alto}" '
         'font-family="Segoe UI, Arial, sans-serif">',
         '<rect width="100%" height="100%" fill="#ffffff"/>',
         '<text x="40" y="40" font-size="22" font-weight="700" fill="#1f2937">Modelo en estrella · '
         'PostgreSQL (esquema dw) · Grupo 8</text>',
         '<text x="40" y="64" font-size="13" fill="#4b5563">Diagrama físico generado desde db/sql/01_esquema.sql '
         'y 03_restricciones_indices.sql · fact_flights particionada por año (RANGE fecha_id, 2016-2026)</text>']

    # Relaciones (debajo de las tablas)
    fx, _, fw = POS["fact_flights"]
    for col, dim, pk in fks:
        y1 = y_col("fact_flights", col, tablas)
        dx, _, dw = POS[dim]
        y2 = y_col(dim, pk, tablas)
        if dx < fx:
            x1, x2 = fx, dx + dw
            s.append(f'<text x="{x1 - 14}" y="{y1 - 3}" font-size="11" fill="#6b7280">N</text>')
            s.append(f'<text x="{x2 + 5}" y="{y2 - 3}" font-size="11" fill="#6b7280">1</text>')
        else:
            x1, x2 = fx + fw, dx
            s.append(f'<text x="{x1 + 5}" y="{y1 - 3}" font-size="11" fill="#6b7280">N</text>')
            s.append(f'<text x="{x2 - 12}" y="{y2 - 3}" font-size="11" fill="#6b7280">1</text>')
        mx = (x1 + x2) / 2
        s.append(f'<path d="M{x1},{y1} C{mx},{y1} {mx},{y2} {x2},{y2}" fill="none" stroke="#94a3b8" '
                 'stroke-width="1.4"/>')
        s.append(f'<circle cx="{x2}" cy="{y2}" r="3" fill="#475569"/>')

    # Tablas
    for t, (x, y, w) in POS.items():
        cols = tablas[t]
        hecho = t.startswith("fact")
        color = "#1e3a8a" if hecho else "#0f766e"
        h = CAB + len(cols) * FILA
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{color}" '
                 'stroke-width="1.5"/>')
        s.append(f'<path d="M{x},{y + CAB} v-{CAB - 6} a6,6 0 0 1 6,-6 h{w - 12} a6,6 0 0 1 6,6 v{CAB - 6} z" '
                 f'fill="{color}"/>')
        s.append(f'<text x="{x + 10}" y="{y + 20}" font-size="14" font-weight="700" fill="#ffffff">dw.{t}</text>')
        if hecho:
            s.append(f'<text x="{x + w - 10}" y="{y + 20}" font-size="11" fill="#dbeafe" text-anchor="end">'
                     'HECHOS · 1 fila = 1 vuelo</text>')
        for i, (c, tipo, pk) in enumerate(cols):
            yy = y + CAB + i * FILA
            if i % 2:
                s.append(f'<rect x="{x + 1}" y="{yy}" width="{w - 2}" height="{FILA}" fill="#f8fafc"/>')
            etiqueta = "PK" if pk else ("FK" if hecho and c in fk_cols else "")
            if etiqueta:
                fondo = "#fde68a" if etiqueta == "PK" else "#bfdbfe"
                s.append(f'<rect x="{x + 6}" y="{yy + 3}" width="22" height="12" rx="2" fill="{fondo}"/>')
                s.append(f'<text x="{x + 17}" y="{yy + 13}" font-size="9" font-weight="700" fill="#1f2937" '
                         f'text-anchor="middle">{etiqueta}</text>')
            peso = ' font-weight="600"' if etiqueta else ""
            s.append(f'<text x="{x + 34}" y="{yy + 13}" font-size="12" fill="#111827"{peso}>{escape(c)}</text>')
            s.append(f'<text x="{x + w - 10}" y="{yy + 13}" font-size="11" fill="#6b7280" '
                     f'text-anchor="end">{escape(tipo)}</text>')

    # Leyenda
    ly = alto - 30
    s.append(f'<rect x="40" y="{ly - 10}" width="22" height="12" rx="2" fill="#fde68a"/>'
             f'<text x="68" y="{ly}" font-size="12" fill="#374151">Llave primaria</text>'
             f'<rect x="170" y="{ly - 10}" width="22" height="12" rx="2" fill="#bfdbfe"/>'
             f'<text x="198" y="{ly}" font-size="12" fill="#374151">Llave foránea</text>'
             f'<text x="300" y="{ly}" font-size="12" fill="#374151">N ─● 1 : muchos vuelos → una fila de la '
             'dimensión · dim_airport, dim_bloque_horario y dim_grupo_retraso son dimensiones de rol '
             '(se usan dos veces)</text>')
    s.append("</svg>")
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text("\n".join(s), encoding="utf-8")
    print(f"Diagrama: {SALIDA}  ({len(tablas)} tablas, {len(fks)} relaciones)")


if __name__ == "__main__":
    main()
