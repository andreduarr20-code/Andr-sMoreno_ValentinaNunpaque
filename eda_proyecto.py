"""
Proyecto Integrador - Analítica y Visualización de Datos
Sistema de Inventario de Activos IT - Fiscalía General de la Nación (datos sintéticos)

Qué hace este script:
  1. Carga las 3 hojas de datos_prueba_completo.xlsx
  2. Limpia y valida los datos (y deja un reporte de calidad)
  3. Crea variables derivadas
  4. Genera 9 visualizaciones EDA (Matplotlib + Seaborn)
  5. Exporta el modelo en estrella (CSV) que se conecta a Power BI / Tableau

Uso:   python eda_proyecto.py [ruta/datos_prueba_completo.xlsx]
Salida: carpeta  salida/  (datos procesados, figuras y reporte)
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

RUTA = Path(sys.argv[1] if len(sys.argv) > 1 else "datos_prueba_completo.xlsx")
OUT = Path("salida"); FIG = OUT / "figuras"; PROC = OUT / "datos_procesados"
for p in (FIG, PROC): p.mkdir(parents=True, exist_ok=True)
HOY = pd.Timestamp("2026-11-20")          # fecha de corte de los datos

# Paleta con significado (la misma en todo el proyecto y en el dashboard)
C_ESTADO = {"Bueno": "#2E8B57", "Regular": "#E8A317", "Malo": "#C0392B"}
C_ACTA = {"Garantia": "#1F4E8C", "Bolsa de repuestos": "#7F8C8D"}
ORDEN_ESTADO = ["Bueno", "Regular", "Malo"]
sns.set_theme(style="whitegrid", context="notebook", font_scale=1.0)
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 110, "axes.titleweight": "bold", "axes.titlesize": 12})

def guardar(fig, nombre):
    fig.tight_layout(); fig.savefig(FIG / f"{nombre}.png", dpi=200, bbox_inches="tight"); plt.close(fig)
    print("  figura:", nombre)

# ------------------------------------------------------------------ 1. CARGA
print("1. Cargando datos...")
el = pd.read_excel(RUTA, sheet_name="Elementos", dtype={"cedula_responsable": str, "codigo_barras": str, "placa": str})
rs = pd.read_excel(RUTA, sheet_name="Responsables", dtype={"cedula": str})
ac = pd.read_excel(RUTA, sheet_name="Actas_Mantenimiento")

# ---------------------------------------------------------------- 2. LIMPIEZA
print("2. Limpiando y validando...")
for df in (el, rs, ac):
    for c in df.select_dtypes(include=["object", "string"]):
        df[c] = df[c].astype("string").str.strip()
el["fecha_remesa"] = pd.to_datetime(el["fecha_remesa"])
ac["fecha"] = pd.to_datetime(ac["fecha"])
ac = ac.rename(columns={"codigo_unico_elemento": "codigo_unico", "tipo": "tipo_acta"})
el["cedula_responsable"] = el["cedula_responsable"].fillna("")

calidad = []
calidad.append(f"Elementos: {len(el)} filas, {el['codigo_unico'].nunique()} códigos únicos")
calidad.append(f"Responsables: {len(rs)} filas | Actas: {len(ac)} filas")
calidad.append(f"Duplicados en codigo_unico: {el['codigo_unico'].duplicated().sum()}")
calidad.append(f"Códigos de barras duplicados: {el['codigo_barras'].dropna().duplicated().sum()}")
calidad.append(f"Equipos sin código de barras: {el['codigo_barras'].isna().sum()} ({el['codigo_barras'].isna().mean():.1%})")
calidad.append(f"Actas con equipo inexistente: {(~ac['codigo_unico'].isin(el['codigo_unico'])).sum()}")
calidad.append(f"Cédulas de elementos sin responsable registrado: {(~el.loc[el['cedula_responsable']!='','cedula_responsable'].isin(rs['cedula'])).sum()}")
rem = ac.merge(el[["codigo_unico", "fecha_remesa"]], on="codigo_unico")
calidad.append(f"Actas anteriores a la remesa del equipo: {(rem['fecha'] < rem['fecha_remesa']).sum()}")
calidad.append("Valores nulos por columna (Elementos):\n" + el.isna().sum()[lambda s: s > 0].to_string())
assert el["codigo_unico"].is_unique and ac["codigo_unico"].isin(el["codigo_unico"]).all()

# ------------------------------------------------- 3. VARIABLES DERIVADAS
print("3. Creando variables derivadas...")
el["antiguedad_anios"] = ((HOY - el["fecha_remesa"]).dt.days / 365.25).round(2)
el["rango_antiguedad"] = pd.cut(el["antiguedad_anios"], [0, 2, 5, 10], labels=["0-2 años", "2-5 años", "5+ años"], right=False).astype("string")
el["anio_remesa"] = el["fecha_remesa"].dt.year
el["marca"] = el["descripcion"].str.split().str[0]
el["modelo"] = el["descripcion"]
el["tiene_responsable"] = np.where(el["cedula_responsable"] != "", "Sí", "No")
el["estado_orden"] = el["estado"].map({"Bueno": 1, "Regular": 2, "Malo": 3})
g = ac.groupby("codigo_unico")
resumen = pd.DataFrame({
    "n_actas": g.size(),
    "n_garantia": g["tipo_acta"].apply(lambda s: (s == "Garantia").sum()),
    "n_bolsa": g["tipo_acta"].apply(lambda s: (s == "Bolsa de repuestos").sum()),
    "primera_acta": g["fecha"].min(), "ultima_acta": g["fecha"].max()})
el = el.merge(resumen, left_on="codigo_unico", right_index=True, how="left")
for c in ("n_actas", "n_garantia", "n_bolsa"): el[c] = el[c].fillna(0).astype(int)
el["dias_a_primera_acta"] = (el["primera_acta"] - el["fecha_remesa"]).dt.days
el["requiere_atencion"] = np.where((el["estado"] == "Malo") | ((el["estado"] == "Regular") & (el["n_actas"] >= 2)), "Sí", "No")

ac = ac.merge(el[["codigo_unico", "fecha_remesa"]], on="codigo_unico")
ac["antiguedad_equipo_al_acta"] = ((ac["fecha"] - ac["fecha_remesa"]).dt.days / 365.25).round(2)
ac = ac.drop(columns="fecha_remesa")
meses = {1:"Ene",2:"Feb",3:"Mar",4:"Abr",5:"May",6:"Jun",7:"Jul",8:"Ago",9:"Sep",10:"Oct",11:"Nov",12:"Dic"}
def cal(df, c):
    df["anio"] = df[c].dt.year; df["trimestre"] = "T" + df[c].dt.quarter.astype(str)
    df["mes_num"] = df[c].dt.month; df["mes_nombre"] = df["mes_num"].map(meses)
    df["anio_mes"] = df[c].dt.strftime("%Y-%m"); return df
ac = cal(ac, "fecha")
n_eq = el[el["cedula_responsable"] != ""].groupby("cedula_responsable").size()
rs["n_equipos"] = rs["cedula"].map(n_eq).fillna(0).astype(int)
calendario = pd.DataFrame({"fecha": pd.date_range("2025-01-01", "2026-12-31")})
calendario = cal(calendario, "fecha"); calendario["dia_semana"] = calendario["fecha"].dt.day_name()

# --------------------------------------------------- 4. REPORTE ESTADÍSTICO
with open(OUT / "reporte_eda.txt", "w", encoding="utf-8") as f:
    f.write("CALIDAD DE DATOS\n" + "\n".join(calidad) + "\n\n")
    f.write("DESCRIBE (numéricas)\n" + el[["antiguedad_anios", "n_actas", "dias_a_primera_acta", "piso"]].astype(float).describe().round(2).to_string() + "\n\n")
    for c in ["tipo_elemento", "estado", "origen", "procedencia", "municipio"]:
        f.write(f"Frecuencias {c}\n" + el[c].value_counts().to_string() + "\n\n")
    f.write("Estado por rango de antigüedad (%)\n" + (pd.crosstab(el["rango_antiguedad"], el["estado"], normalize="index") * 100).round(1).to_string() + "\n")
print("\n".join(calidad))

# ------------------------------------------------------ 5. VISUALIZACIONES
print("4. Generando visualizaciones...")
# 1. Estado por tipo
t = pd.crosstab(el["tipo_elemento"], el["estado"])[ORDEN_ESTADO]
t = t.loc[t.sum(axis=1).sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(8, 4.5))
t.plot(kind="bar", stacked=True, ax=ax, color=[C_ESTADO[e] for e in ORDEN_ESTADO], width=.7)
ax.set_title("Distribución del estado de los equipos por tipo"); ax.set_xlabel(""); ax.set_ylabel("Equipos"); plt.setp(ax.get_xticklabels(), rotation=0)
ax.legend(title="Estado", frameon=False)
guardar(fig, "fig01_estado_por_tipo")
# 2. Histograma de antigüedad
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.histplot(el["antiguedad_anios"], bins=18, color="#1F4E8C", kde=True, ax=ax)
ax.axvline(el["antiguedad_anios"].median(), color="#C0392B", ls="--"); ax.text(el["antiguedad_anios"].median() + .1, ax.get_ylim()[1] * .92, f"Mediana: {el['antiguedad_anios'].median():.1f} años", color="#C0392B")
ax.set_title("Antigüedad del parque tecnológico"); ax.set_xlabel("Años desde la remesa"); ax.set_ylabel("Equipos")
guardar(fig, "fig02_hist_antiguedad")
# 3. Boxplot de actas por tipo
fig, ax = plt.subplots(figsize=(8, 4.5))
orden = el.groupby("tipo_elemento")["n_actas"].median().sort_values(ascending=False).index
sns.boxplot(data=el, x="tipo_elemento", y="n_actas", order=orden, color="#9DB7D5", ax=ax, fliersize=2)
sns.stripplot(data=el, x="tipo_elemento", y="n_actas", order=orden, color="#1F4E8C", alpha=.25, size=2.5, ax=ax)
ax.set_title("Actas de mantenimiento por equipo, según tipo"); ax.set_xlabel(""); ax.set_ylabel("N.º de actas por equipo")
guardar(fig, "fig03_boxplot_actas_tipo")
# 4. Serie de tiempo
m = ac.groupby(["anio_mes", "tipo_acta"]).size().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(9, 4.5))
for c in m.columns: ax.plot(m.index, m[c], marker="o", ms=4, lw=2, color=C_ACTA[c], label=c)
ax.set_title("Actas de mantenimiento por mes"); ax.set_xlabel(""); ax.set_ylabel("Actas"); plt.setp(ax.get_xticklabels(), rotation=60, ha="right")
ax.legend(title="Tipo de acta", frameon=False)
guardar(fig, "fig04_actas_por_mes")
# 5. Heatmap de correlación (Spearman)
# Nota: no se incluye dias_a_primera_acta porque es casi una copia de la antigüedad (los datos de actas cubren solo 2025-2026)
num = el[["antiguedad_anios", "n_actas", "estado_orden", "piso"]].astype(float)
num.columns = ["Antigüedad", "N.º actas", "Estado (1-3)", "Piso"]
fig, ax = plt.subplots(figsize=(5.8, 4.6))
sns.heatmap(num.corr(method="spearman"), annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, square=True, linewidths=.5, ax=ax)
ax.set_title("Correlación de Spearman entre variables")
guardar(fig, "fig05_heatmap_correlacion")
# 6. Carga por técnico
tc = ac["tecnico"].value_counts().sort_values()
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(tc.index, tc.values, color=["#1F4E8C" if v == tc.max() else "#9DB7D5" for v in tc.values])
for i, v in enumerate(tc.values): ax.text(v + 1, i, str(v), va="center")
ax.set_title("Actas atendidas por técnico"); ax.set_xlabel("Actas")
guardar(fig, "fig06_actas_por_tecnico")
# 7. Scatter antigüedad vs actas
fig, ax = plt.subplots(figsize=(8, 4.8))
j = el.assign(n_j=el["n_actas"] + np.random.default_rng(1).uniform(-.18, .18, len(el)))
sns.scatterplot(data=j, x="antiguedad_anios", y="n_j", hue="estado", hue_order=ORDEN_ESTADO, palette=C_ESTADO, alpha=.55, s=28, ax=ax)
sns.regplot(data=el, x="antiguedad_anios", y="n_actas", scatter=False, order=2, ci=None, color="black", line_kws={"lw": 1.8}, ax=ax)
ax.set_title("A mayor antigüedad, más mantenimiento"); ax.set_xlabel("Antigüedad (años)"); ax.set_ylabel("N.º de actas (con dispersión)")
ax.legend(title="Estado", frameon=False)
guardar(fig, "fig07_scatter_antiguedad_actas")
# 8. Pairplot
pp = el[["antiguedad_anios", "n_actas", "piso", "estado"]].rename(columns={"antiguedad_anios": "Antigüedad", "n_actas": "N.º actas", "piso": "Piso"})
pp["Piso"] = pp["Piso"].astype(float)
gp = sns.pairplot(pp, hue="estado", hue_order=ORDEN_ESTADO, palette=C_ESTADO, plot_kws={"alpha": .45, "s": 18}, corner=True, height=2.2)
gp.figure.suptitle("Relaciones entre variables numéricas, por estado", y=1.02, fontweight="bold")
gp.figure.savefig(FIG / "fig08_pairplot.png", dpi=170, bbox_inches="tight"); plt.close(gp.figure); print("  figura: fig08_pairplot")
# 9. Municipios
mt = pd.crosstab(el["municipio"], el["estado"])[ORDEN_ESTADO]
mt = mt.loc[mt.sum(axis=1).sort_values(ascending=False).index].head(12).iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 5.5))
mt.plot(kind="barh", stacked=True, ax=ax, color=[C_ESTADO[e] for e in ORDEN_ESTADO], width=.75)
ax.set_title("Equipos por municipio y estado (12 municipios con más equipos)"); ax.set_xlabel("Equipos"); ax.set_ylabel(""); ax.legend(title="Estado", frameon=False)
guardar(fig, "fig09_equipos_por_municipio")

# ------------------------------------------------ 6. EXPORTAR MODELO EN ESTRELLA
print("5. Exportando datos procesados...")
cols_el = ["codigo_unico", "placa", "serial", "codigo_barras", "tipo_elemento", "marca", "modelo", "estado", "estado_orden", "origen", "procedencia",
           "codigo_remesa", "fecha_remesa", "anio_remesa", "antiguedad_anios", "rango_antiguedad", "cedula_responsable", "nombre_responsable",
           "cargo_responsable", "tiene_responsable", "sede", "municipio", "piso", "despacho", "n_actas", "n_garantia", "n_bolsa",
           "primera_acta", "ultima_acta", "dias_a_primera_acta", "requiere_atencion"]
el[cols_el].to_csv(PROC / "dim_elementos.csv", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
rs.to_csv(PROC / "dim_responsables.csv", index=False, encoding="utf-8-sig")
ac[["serial_documento", "numero_acta", "codigo_unico", "tipo_acta", "fecha", "numero_caso", "tecnico", "descripcion", "anio", "trimestre", "mes_num",
    "mes_nombre", "anio_mes", "antiguedad_equipo_al_acta"]].to_csv(PROC / "fact_actas.csv", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
calendario.to_csv(PROC / "dim_calendario.csv", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
print("Listo. Resultados en:", OUT.resolve())
