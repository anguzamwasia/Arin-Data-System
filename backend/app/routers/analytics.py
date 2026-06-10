"""Analytics router — continent and national dashboard data."""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.schemas.schemas import ContinentOverview, CountryKpi, TimeSeriesOut, TimeSeriesPoint

router = APIRouter(prefix="/analytics", tags=["Analytics"])

# Simplified vulnerability index seed data (replace with real data from DB/scrapers)
AFRICAN_COUNTRIES = [
    ("KE", "Kenya", 0.72), ("TZ", "Tanzania", 0.65), ("UG", "Uganda", 0.68),
    ("ET", "Ethiopia", 0.78), ("NG", "Nigeria", 0.61), ("GH", "Ghana", 0.54),
    ("ZA", "South Africa", 0.43), ("EG", "Egypt", 0.52), ("MA", "Morocco", 0.48),
    ("SD", "Sudan", 0.81), ("SS", "South Sudan", 0.88), ("CD", "DRC", 0.75),
    ("AO", "Angola", 0.63), ("MZ", "Mozambique", 0.71), ("ZW", "Zimbabwe", 0.67),
    ("ZM", "Zambia", 0.59), ("MW", "Malawi", 0.74), ("MG", "Madagascar", 0.70),
    ("CM", "Cameroon", 0.58), ("SN", "Senegal", 0.55), ("ML", "Mali", 0.83),
    ("NE", "Niger", 0.86), ("BF", "Burkina Faso", 0.80), ("TD", "Chad", 0.85),
    ("SO", "Somalia", 0.90), ("ER", "Eritrea", 0.77), ("DJ", "Djibouti", 0.69),
    ("RW", "Rwanda", 0.56), ("BI", "Burundi", 0.73), ("TG", "Togo", 0.57),
    ("BJ", "Benin", 0.53), ("CI", "Côte d'Ivoire", 0.50), ("GN", "Guinea", 0.62),
    ("SL", "Sierra Leone", 0.66), ("LR", "Liberia", 0.64), ("GW", "Guinea-Bissau", 0.71),
    ("GM", "Gambia", 0.60), ("CV", "Cabo Verde", 0.38), ("MR", "Mauritania", 0.79),
    ("LY", "Libya", 0.49), ("TN", "Tunisia", 0.44), ("DZ", "Algeria", 0.46),
    ("EH", "W. Sahara", 0.55), ("MU", "Mauritius", 0.30), ("RE", "Réunion", 0.32),
    ("SC", "Seychelles", 0.28), ("KM", "Comoros", 0.65), ("ST", "São Tomé", 0.47),
    ("GA", "Gabon", 0.45), ("GQ", "Eq. Guinea", 0.51), ("CF", "CAR", 0.84),
    ("CG", "Republic of Congo", 0.60), ("NA", "Namibia", 0.55), ("BW", "Botswana", 0.48),
    ("SZ", "Eswatini", 0.52), ("LS", "Lesotho", 0.61),
]


@router.get("/overview", response_model=ContinentOverview)
def continent_overview(db: Session = Depends(get_db)):
    """Return continent-level KPI summary for all African countries."""
    doc_count = db.execute(text("SELECT COUNT(*) FROM documents")).scalar() or 0
    sub_count = db.execute(text("SELECT COUNT(*) FROM media_records")).scalar() or 0

    countries = [
        CountryKpi(
            country_code=code, country_name=name, vulnerability_index=idx,
            doc_count=int(doc_count * idx / 10),  # proportional estimate
            submission_count=int(sub_count * idx / 10),
        )
        for code, name, idx in AFRICAN_COUNTRIES
    ]
    return ContinentOverview(
        total_documents=doc_count,
        total_submissions=sub_count,
        total_audio_hours=round(sub_count * 0.5, 1),
        countries=countries,
    )


@router.get("/country/{code}", response_model=CountryKpi)
def country_kpi(code: str, db: Session = Depends(get_db)):
    """Return KPIs for a single country by ISO-3166 alpha-2 code."""
    entry = next((c for c in AFRICAN_COUNTRIES if c[0].upper() == code.upper()), None)
    if not entry:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Country code not found")
    c_code, c_name, c_idx = entry
    doc_count = db.execute(
        text("SELECT COUNT(*) FROM documents WHERE country ILIKE :c"), {"c": f"%{c_name}%"}
    ).scalar() or 0
    sub_count = db.execute(
        text("SELECT COUNT(*) FROM media_records WHERE country ILIKE :c"), {"c": f"%{c_name}%"}
    ).scalar() or 0
    return CountryKpi(country_code=c_code, country_name=c_name, vulnerability_index=c_idx,
                      doc_count=doc_count, submission_count=sub_count)


@router.get("/timeseries", response_model=TimeSeriesOut)
def timeseries(
    indicator: str = Query("temperature_anomaly"),
    country: Optional[str] = Query(None),
):
    """Return mock time-series climate data for dashboard charts.
    In production, connect to real climate DB tables.
    """
    # Seed data representative of East Africa temperature anomalies (°C)
    SEED = {
        "temperature_anomaly": [
            (2015, 0.4), (2016, 0.9), (2017, 0.5), (2018, 0.6),
            (2019, 0.8), (2020, 1.1), (2021, 0.9), (2022, 1.0),
            (2023, 1.3), (2024, 1.5), (2025, 1.4),
        ],
        "rainfall_index": [
            (2015, 98), (2016, 85), (2017, 102), (2018, 79),
            (2019, 88), (2020, 73), (2021, 91), (2022, 68),
            (2023, 75), (2024, 71), (2025, 69),
        ],
    }
    data = SEED.get(indicator, SEED["temperature_anomaly"])
    return TimeSeriesOut(
        indicator=indicator,
        country=country,
        data=[TimeSeriesPoint(year=y, value=v, label=str(y)) for y, v in data],
    )


@router.get("/heatmap")
def heatmap_geojson():
    """Return a minimal GeoJSON FeatureCollection for Leaflet heatmap overlay."""
    features = [
        {"type": "Feature", "properties": {"country": name, "intensity": idx},
         "geometry": {"type": "Point", "coordinates": _centroid(code)}}
        for code, name, idx in AFRICAN_COUNTRIES
    ]
    return {"type": "FeatureCollection", "features": features}


def _centroid(code: str) -> list:
    """Approximate country centroids [lon, lat] for heatmap points."""
    centroids = {
        "KE": [37.9, -0.02], "TZ": [34.9, -6.4], "UG": [32.3, 1.4],
        "ET": [39.6, 9.1], "NG": [8.7, 9.1], "GH": [-1.0, 7.9],
        "ZA": [25.1, -29.0], "EG": [30.8, 26.8], "MA": [-7.1, 31.8],
        "SD": [30.2, 12.9], "SS": [31.3, 6.9], "CD": [23.6, -2.9],
        "AO": [17.9, -11.2], "MZ": [35.5, -18.7], "ZW": [30.0, -20.0],
        "ZM": [27.8, -13.1], "MW": [34.3, -13.2], "MG": [46.9, -19.4],
        "CM": [12.4, 5.7], "SN": [-14.5, 14.5], "ML": [-2.0, 17.6],
        "NE": [8.1, 16.1], "BF": [-1.6, 12.4], "TD": [18.7, 15.5],
        "SO": [46.2, 5.2], "ER": [38.9, 15.2], "DJ": [42.6, 11.8],
        "RW": [29.9, -1.9], "BI": [29.9, -3.4], "TG": [0.9, 8.6],
        "BJ": [2.3, 9.3], "CI": [-5.5, 6.5], "GN": [-11.3, 10.9],
        "SL": [-11.8, 8.5], "LR": [-9.4, 6.4], "GW": [-15.2, 11.8],
        "GM": [-15.3, 13.4], "CV": [-23.6, 16.0], "MR": [-10.9, 20.3],
        "LY": [17.2, 26.3], "TN": [9.6, 34.0], "DZ": [2.6, 28.0],
        "EH": [-12.9, 24.2], "MU": [57.6, -20.3], "RE": [55.6, -21.1],
        "SC": [55.5, -4.7], "KM": [43.9, -12.2], "ST": [6.6, 0.2],
        "GA": [11.6, -0.8], "GQ": [10.3, 1.7], "CF": [20.9, 6.6],
        "CG": [15.8, -0.2], "NA": [18.5, -22.0], "BW": [24.7, -22.3],
        "SZ": [31.5, -26.5], "LS": [28.2, -29.6],
    }
    return centroids.get(code, [0, 0])
