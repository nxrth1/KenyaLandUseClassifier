# Kenya Land Use Classifier

A Python tool for classifying and visualising land use types from GPS field survey data.

## Features
- Rule-based land use classifier (Agricultural, Forest, Wetland, Urban, Grassland, Barren, Shrubland, Water Body, Settlement)
- Confidence scoring per point based on data completeness and GPS accuracy
- Static dark-themed map (PNG) with scatter plot and pie chart
- Interactive Leaflet map with per-category layers, cluster markers, and heatmap toggle
- GeoJSON export for QGIS and ArcGIS
- Excel report with summary statistics and colour-coded point table

## Project Structure

    KenyaLandUseClassifier/
    classify.py              <- Main script
    data/
        land_use_points.csv  <- Sample input (60 field points, ready to run)
    outputs/                 <- All outputs saved here
    README.md

## Installation

    pip install pandas matplotlib folium openpyxl geopandas shapely

## Quick Start

    git clone https://github.com/nxrth1/KenyaLandUseClassifier.git
    cd KenyaLandUseClassifier
    pip install pandas matplotlib folium openpyxl geopandas shapely
    python classify.py

Open outputs/land_use_interactive.html in any browser.

## Input Format (CSV)

Column            | Type   | Description
latitude          | float  | GPS latitude
longitude         | float  | GPS longitude
accuracy_m        | float  | GPS accuracy in metres
land_use_field    | string | Raw field observation
canopy_pct        | int    | Estimated canopy cover %
vegetation_cover  | string | Dense / Moderate / Sparse / None
water_presence    | string | Yes / No / Seasonal
soil_type         | string | Clay / Loam / Sandy / Silt / Peaty
slope             | string | Flat / Gentle / Moderate / Steep
worker_id         | string | Field worker ID
date              | date   | Collection date

## Land Use Categories

Category     | Colour        | Rule
Agricultural | Amber         | Moderate veg, low canopy
Forest       | Dark Green    | Canopy >= 60%
Shrubland    | Dark Amber    | Canopy 30-60%
Grassland    | Light Green   | Dense/moderate veg, canopy < 30%
Wetland      | Blue          | Water present, canopy < 20%
Urban        | Red           | Field-labeled
Settlement   | Deep Orange   | Field-labeled
Barren       | Grey          | No vegetation, no water
Water Body   | Dark Blue     | Field-labeled or water = Yes

## Outputs

File                          | Description
land_use_map.png              | Static scatter map + pie chart
land_use_interactive.html     | Leaflet map with layers and heatmap
classified_points.geojson     | Points with classification + confidence score
land_use_report.xlsx          | Summary stats + colour-coded point table

## Customisation

Edit LAND_USE_COLORS in classify.py to change colours.
Edit classify_land_use() to add new rules.

## License
MIT

## Author
Mark Mwari
GitHub: https://github.com/nxrth1
Geospatial Engineer | GIS, Remote Sensing, Python, QGIS, PostGIS
