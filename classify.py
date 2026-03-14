"""
Kenya Land Use Classifier
=========================
Classifies land use types from a point dataset (CSV or GeoJSON),
assigns colour-coded categories, and outputs:
  - A static map (PNG) using matplotlib
  - An interactive map (HTML) using folium
  - A classified GeoJSON file
  - A summary statistics Excel report

Install:
    pip install pandas matplotlib folium openpyxl geopandas shapely

Input : data/land_use_points.csv
Output: outputs/land_use_map.png
        outputs/land_use_interactive.html
        outputs/classified_points.geojson
        outputs/land_use_report.xlsx
"""

import pandas as pd
import numpy as np
import json
import os
import warnings
warnings.filterwarnings("ignore")

try:
    import geopandas as gpd
    from shapely.geometry import Point
    HAS_GEO = True
except ImportError:
    HAS_GEO = False
    print("⚠️  geopandas not installed — spatial ops disabled")
    print("   Install: pip install geopandas shapely")

try:
    import folium
    from folium.plugins import MarkerCluster, HeatMap
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False
    print("⚠️  folium not installed — skipping interactive map")
    print("   Install: pip install folium")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ── CONFIG ───────────────────────────────────────────────────────────────
INPUT_FILE = "data/land_use_points.csv"
OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

LAND_USE_COLORS = {
    "Agricultural" : "#FFC107",
    "Urban"        : "#E53935",
    "Forest"       : "#2E7D32",
    "Wetland"      : "#0288D1",
    "Grassland"    : "#8BC34A",
    "Barren"       : "#9E9E9E",
    "Shrubland"    : "#FF8F00",
    "Water Body"   : "#1565C0",
    "Settlement"   : "#D84315",
    "Unknown"      : "#BDBDBD",
}

# ── CLASSIFIER ───────────────────────────────────────────────────────────
def classify_land_use(row):
    """Rule-based classifier using observed field attributes."""
    canopy = float(row.get("canopy_pct") or 0)
    water  = str(row.get("water_presence") or "").lower()
    veg    = str(row.get("vegetation_cover") or "").lower()
    slope  = str(row.get("slope") or "").lower()
    raw_lu = str(row.get("land_use_field") or "").strip().title()

    if raw_lu in LAND_USE_COLORS:
        return raw_lu
    if water in ["yes", "seasonal"] and canopy < 20:
        return "Wetland"
    if canopy >= 60:
        return "Forest"
    if canopy >= 30:
        return "Shrubland"
    if water == "no" and veg == "none" and slope in ["flat", "gentle"]:
        return "Barren"
    if veg in ["dense", "moderate"] and canopy < 30:
        return "Grassland"
    return raw_lu if raw_lu else "Unknown"

def confidence_score(row):
    """Data completeness + GPS accuracy score (0–100)."""
    fields = ["canopy_pct","water_presence","vegetation_cover",
              "slope","soil_type","accuracy_m"]
    filled = sum(1 for f in fields
                 if str(row.get(f) or "").strip() not in ["","nan","None"])
    acc = float(row.get("accuracy_m") or 99)
    acc_score = 100 if acc < 5 else (80 if acc < 10 else 50)
    return round((filled / len(fields)) * 70 + acc_score * 0.3)

# ── 1. LOAD ───────────────────────────────────────────────────────────────
print("📂 Loading data...")
if INPUT_FILE.endswith(".geojson"):
    with open(INPUT_FILE) as f:
        fc = json.load(f)
    rows = []
    for feat in fc["features"]:
        r = feat["properties"].copy()
        r["longitude"] = feat["geometry"]["coordinates"][0]
        r["latitude"]  = feat["geometry"]["coordinates"][1]
        rows.append(r)
    df = pd.DataFrame(rows)
else:
    df = pd.read_csv(INPUT_FILE)

df["latitude"]  = pd.to_numeric(df["latitude"],  errors="coerce")
df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
df["accuracy_m"]= pd.to_numeric(df.get("accuracy_m", pd.Series()), errors="coerce")
df = df.dropna(subset=["latitude","longitude"])
print(f"   {len(df)} points loaded")

# ── 2. CLASSIFY ───────────────────────────────────────────────────────────
print("🏷️  Classifying...")
df["classified_lu"] = df.apply(classify_land_use, axis=1)
df["confidence"]    = df.apply(confidence_score, axis=1)
df["color"]         = df["classified_lu"].map(LAND_USE_COLORS).fillna("#BDBDBD")

lu_counts = df["classified_lu"].value_counts()
total = len(df)
print(f"\n   Results:")
for lu, cnt in lu_counts.items():
    print(f"      {lu:<15} {cnt:>4}  ({round(cnt/total*100,1)}%)")

# ── 3. STATIC MAP ─────────────────────────────────────────────────────────
print("\n🗺️  Static map...")
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
fig.patch.set_facecolor("#1a1a2e")

ax1.set_facecolor("#16213e")
for lu, grp in df.groupby("classified_lu"):
    ax1.scatter(grp["longitude"], grp["latitude"],
                c=LAND_USE_COLORS.get(lu,"#BDBDBD"), s=45,
                alpha=0.85, label=f"{lu} ({len(grp)})",
                edgecolors="white", linewidths=0.3, zorder=3)
ax1.set_title("Kenya Land Use Classification", color="white",
              fontsize=13, fontweight="bold")
ax1.set_xlabel("Longitude", color="#aaa", fontsize=9)
ax1.set_ylabel("Latitude",  color="#aaa", fontsize=9)
ax1.tick_params(colors="#aaa", labelsize=8)
for sp in ax1.spines.values():
    sp.set_edgecolor("#444")
ax1.grid(True, alpha=0.15, color="white", linestyle="--")
leg = ax1.legend(loc="lower left", framealpha=0.3, facecolor="#000",
                 edgecolor="#444", labelcolor="white", fontsize=8,
                 title="Land Use", title_fontsize=9)
leg.get_title().set_color("white")

ax2.set_facecolor("#16213e")
pie_colors = [LAND_USE_COLORS.get(lu,"#BDBDBD") for lu in lu_counts.index]
wedges, texts, autotexts = ax2.pie(
    lu_counts.values, labels=lu_counts.index, colors=pie_colors,
    autopct="%1.1f%%", startangle=140, pctdistance=0.78,
    wedgeprops=dict(edgecolor="white", linewidth=0.8))
for t in texts:     t.set_color("white"); t.set_fontsize(9)
for at in autotexts: at.set_color("white"); at.set_fontsize(8); at.set_fontweight("bold")
ax2.set_title("Land Use Distribution", color="white",
              fontsize=13, fontweight="bold")

plt.tight_layout(pad=2)
out_png = os.path.join(OUTPUT_DIR, "land_use_map.png")
plt.savefig(out_png, dpi=150, bbox_inches="tight",
            facecolor=fig.get_facecolor())
plt.close()
print(f"   ✅ {out_png}")

# ── 4. INTERACTIVE MAP ────────────────────────────────────────────────────
out_html = None
if HAS_FOLIUM:
    print("🌐 Interactive map...")
    m = folium.Map(location=[df["latitude"].mean(), df["longitude"].mean()],
                   zoom_start=8, tiles="CartoDB dark_matter")

    for lu, grp in df.groupby("classified_lu"):
        col = LAND_USE_COLORS.get(lu, "#BDBDBD")
        fg  = folium.FeatureGroup(name=f"{lu} ({len(grp)})")
        cl  = MarkerCluster().add_to(fg)
        for _, row in grp.iterrows():
            folium.CircleMarker(
                location=[row["latitude"], row["longitude"]],
                radius=6, color=col, fill=True,
                fill_color=col, fill_opacity=0.85,
                tooltip=(f"<b>{lu}</b><br>"
                         f"Confidence: {row['confidence']}%<br>"
                         f"Canopy: {row.get('canopy_pct','-')}%<br>"
                         f"Water: {row.get('water_presence','-')}<br>"
                         f"Vegetation: {row.get('vegetation_cover','-')}")
            ).add_to(cl)
        fg.add_to(m)

    heat_fg = folium.FeatureGroup(name="Density Heatmap", show=False)
    HeatMap(df[["latitude","longitude"]].values.tolist(),
            radius=20, blur=15).add_to(heat_fg)
    heat_fg.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)

    legend = ("<div style='position:fixed;bottom:20px;left:20px;z-index:9999;"
              "background:rgba(0,0,0,0.8);padding:12px;border-radius:8px;"
              "border:1px solid #444;'>"
              "<b style='color:white;font-size:12px'>Land Use</b><br><br>")
    for lu, col in LAND_USE_COLORS.items():
        if lu in df["classified_lu"].values:
            n = (df["classified_lu"]==lu).sum()
            legend += (f"<span style='background:{col};display:inline-block;"
                       f"width:12px;height:12px;border-radius:50%;margin-right:5px'></span>"
                       f"<span style='color:white;font-size:10px'>{lu} ({n})</span><br>")
    legend += "</div>"
    m.get_root().html.add_child(folium.Element(legend))

    out_html = os.path.join(OUTPUT_DIR, "land_use_interactive.html")
    m.save(out_html)
    print(f"   ✅ {out_html}")

# ── 5. GEOJSON ────────────────────────────────────────────────────────────
print("📦 GeoJSON export...")
features = []
for _, row in df.iterrows():
    features.append({
        "type": "Feature",
        "geometry": {"type":"Point",
                     "coordinates":[float(row["longitude"]),float(row["latitude"])]},
        "properties": {
            "classified_lu" : str(row["classified_lu"]),
            "confidence"    : int(row["confidence"]),
            "color"         : str(row["color"]),
            "canopy_pct"    : float(row.get("canopy_pct") or 0),
            "vegetation"    : str(row.get("vegetation_cover","")),
            "water"         : str(row.get("water_presence","")),
            "soil_type"     : str(row.get("soil_type","")),
            "accuracy_m"    : float(row.get("accuracy_m") or 0),
            "worker_id"     : str(row.get("worker_id","")),
            "date"          : str(row.get("date","")),
        }
    })
out_geo = os.path.join(OUTPUT_DIR, "classified_points.geojson")
with open(out_geo, "w") as f:
    json.dump({"type":"FeatureCollection","features":features}, f, indent=2)
print(f"   ✅ {out_geo}")

# ── 6. EXCEL REPORT ───────────────────────────────────────────────────────
print("📊 Excel report...")
wb = Workbook()

def thin():
    s = Side(style="thin")
    return Border(left=s, right=s, top=s, bottom=s)

def hc(cell, bg="1F4E79"):
    cell.font = Font(bold=True, color="FFFFFF", name="Calibri", size=10)
    cell.fill = PatternFill("solid", start_color=bg)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = thin()

ws1 = wb.active
ws1.title = "Summary"
ws1.merge_cells("A1:E1")
t = ws1["A1"]
t.value = "Kenya Land Use Classification — Summary Report"
t.font  = Font(bold=True, size=14, name="Calibri", color="1F4E79")
t.alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[1].height = 32

for col, h in enumerate(["Land Use Type","Point Count","Percentage (%)","Avg Confidence (%)","Avg Accuracy (m)"], 1):
    hc(ws1.cell(row=2, column=col, value=h))

for i, (lu, cnt) in enumerate(lu_counts.items(), 3):
    sub   = df[df["classified_lu"] == lu]
    hx    = LAND_USE_COLORS.get(lu,"#BDBDBD").lstrip("#")
    pct   = round(cnt/total*100, 1)
    conf  = round(sub["confidence"].mean(), 1)
    acc   = round(pd.to_numeric(sub.get("accuracy_m", pd.Series(dtype=float)), errors="coerce").mean(), 1)
    for col, val in enumerate([lu, cnt, pct, conf, acc], 1):
        cell = ws1.cell(row=i, column=col, value=val)
        cell.fill = PatternFill("solid", start_color=hx if col==1 else ("EBF5FB" if i%2==0 else "FFFFFF"))
        cell.font = Font(name="Calibri", size=10, bold=(col==1), color="FFFFFF" if col==1 else "000000")
        cell.border = thin()
        cell.alignment = Alignment(horizontal="center")

for i, w in enumerate([22,13,16,18,18], 1):
    ws1.column_dimensions[get_column_letter(i)].width = w
ws1.freeze_panes = "A3"

ws2 = wb.create_sheet("All Points")
cols2 = ["worker_id","date","latitude","longitude","accuracy_m",
         "land_use_field","classified_lu","confidence",
         "canopy_pct","vegetation_cover","water_presence","soil_type","slope"]
for col, h in enumerate(cols2, 1):
    hc(ws2.cell(row=1, column=col, value=h), bg="2E4057")
for i, (_, row) in enumerate(df.iterrows(), 2):
    for col, key in enumerate(cols2, 1):
        val = row.get(key, "")
        cell = ws2.cell(row=i, column=col,
                        value="" if str(val) in ["nan","None"] else val)
        hx = LAND_USE_COLORS.get(str(val),"").lstrip("#")
        if key == "classified_lu" and hx:
            cell.fill = PatternFill("solid", start_color=hx)
            cell.font = Font(name="Calibri", size=9, color="FFFFFF", bold=True)
        else:
            cell.fill = PatternFill("solid", start_color="EBF5FB" if i%2==0 else "FFFFFF")
            cell.font = Font(name="Calibri", size=9)
        cell.border = thin()
        cell.alignment = Alignment(horizontal="center")
for i, w in enumerate([10,12,12,12,13,16,16,12,11,16,15,12,10], 1):
    ws2.column_dimensions[get_column_letter(i)].width = w
ws2.row_dimensions[1].height = 30
ws2.freeze_panes = "A2"

out_xl = os.path.join(OUTPUT_DIR, "land_use_report.xlsx")
wb.save(out_xl)
print(f"   ✅ {out_xl}")

print(f"""
✅ DONE — {total} points classified
   📊 {out_png}
   🌐 {out_html or 'skipped (install folium)'}
   📦 {out_geo}
   📈 {out_xl}

💡 Load classified_points.geojson directly in QGIS for further analysis
""")
