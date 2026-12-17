# PHIVOLCS Catalogue Data Dictionary

Source workbook: `backend/data/raw/phivolcs/Earthquake Catalogue of Philippines (2020-2026).xlsx`  
Worksheet: `2020-2026`  
Event records inspected: 557

## Source columns

| Source column | Observed meaning | Canonical handling | Notes |
|---|---|---|---|
| `Year` | Year of occurrence | Part of `occurred_at` | Integer event field |
| `Month` | Month of occurrence | Part of `occurred_at` | Integer event field |
| `Day` | Day of occurrence | Part of `occurred_at` | Integer event field |
| `Hour` | Hour of occurrence | Part of `occurred_at` | Source heading identifies GMT |
| `Minute` | Minute of occurrence | Part of `occurred_at` | Integer event field |
| `Second` | Second of occurrence | Part of `occurred_at` | Integer event field |
| `North Latitude` | Epicentral latitude | `latitude` | WGS84 decimal degrees |
| `East Longitude` | Epicentral longitude | `longitude` | WGS84 decimal degrees |
| `Depth (km)` | Focal depth | `depth_km` | Positive values; observed range 1-686 km |
| `Ml` | Local magnitude | `magnitude_ml` | Blank in all 557 inspected records |
| `Mb` | Body-wave magnitude | `magnitude_mb` | Blank in all 557 inspected records |
| `Ms` | Surface-wave magnitude | `magnitude_ms` | Present in 101 records |
| `Mw` | Moment magnitude | `magnitude_mw` | Present in 478 records |
| `Intensity Reports` | Reported and instrumental intensities | `intensity_reports` | Free text; missing in 91 records |

## Fields requiring explicit processing policy

### Event identifier

The inspected workbook does not contain a native PHIVOLCS event ID. The adapter creates a deterministic derived identifier from the UTC timestamp, coordinates, depth, and source magnitude fields, and stores `source_event_id_is_derived = true`. This is not presented as an official PHIVOLCS identifier.

### Canonical magnitude

All four source magnitude fields are preserved. The canonical `magnitude` and `magnitude_type` use the documented precedence `Mw`, then `Ms`, then `Mb`, then `Ml`. The adapter does not silently use the maximum value across different magnitude scales as if the scales were interchangeable.

### Time

The source identifies the time columns as GMT. The canonical timestamp should be stored as UTC with an explicit timezone, without applying an additional Philippine Standard Time conversion.

### Geographic assignment

Latitude and longitude can be passed to the existing ADM2 point-in-polygon workflow. Records that do not intersect an ADM2 province polygon must remain in the cleaned dataset with an explicit offshore or unassigned status.

### Intensity text

Intensity reports should remain as source text. They are not equivalent to magnitude, depth, or a single numeric hazard score. The RF/PEIS descriptions in the workbook metadata should be retained as source documentation.
