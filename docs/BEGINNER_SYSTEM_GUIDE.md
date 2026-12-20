# Earthquake Hotspot Finder

## Beginner-Friendly System and Presentation Guide

This document explains the whole project in simple language. It is intended for learning, presentations, demonstrations, and answering common questions about the system.

## 1. What is this system?

Earthquake Hotspot Finder is a local web application for exploring earthquake records in and around the Philippines.

It helps a user:

- see earthquake records on a map;
- filter records by date, magnitude, and location status;
- see how many records occurred in each month;
- see how records are distributed by magnitude and depth;
- see which provinces contain assigned earthquake points;
- see computer-created groups of nearby earthquake locations;
- view an experimental estimate of the number of future catalogue records.

The system is an analytical and educational tool. It is not an earthquake warning system, emergency system, hazard map, or exact earthquake-prediction system.

The word “hotspot” in the project name refers to areas where records appear grouped together in the supplied data. It does not mean that the system has proved that an area is dangerous or that an earthquake will happen there in the future.

## 2. What problem does it try to solve?

Earthquake data is usually stored as rows and columns. A table can tell us that an earthquake happened at a certain time, location, depth, and magnitude, but it is difficult to understand the overall pattern by reading hundreds of rows.

This system turns the records into visual and interactive information:

1. A map helps users see where the records are located.
2. Filters help users focus on a selected period or magnitude range.
3. Charts help users see changes over time and differences in magnitude and depth.
4. Province counts help users see where records were assigned geographically.
5. Location groups help users see broad geographic patterns.
6. The experimental forecast demonstrates how a careful count estimate can be produced without claiming that an individual earthquake can be predicted.

## 3. What the system does not claim

The application does not claim to know:

- the exact date of the next earthquake;
- the exact location of the next earthquake;
- the exact magnitude of the next earthquake;
- how much damage an earthquake will cause;
- whether a province is safe or dangerous;
- the probability that a specific earthquake will occur;
- whether a displayed group is a geological fault or a confirmed hazard zone.

The forecast estimates the number of records that may appear in a future period. It does not predict an earthquake event.

## 4. The active datasets

### 4.1 PHIVOLCS earthquake catalogue

The active research-source dataset is the Excel catalogue supplied by PHIVOLCS SOEPD.

Important facts:

| Item | Actual information |
|---|---|
| Source | PHIVOLCS SOEPD |
| File type | Microsoft Excel workbook |
| Event rows | 557 |
| Description | Records listed by the provider as magnitude 5.0 and above |
| Earliest observed event | January 5, 2020 UTC |
| Latest observed event | September 1, 2026 UTC |
| Complete 2026 year? | No. The file ends in September 2026 |
| Coordinate system | Decimal degrees using WGS84 |
| Depth range | 1 to 686 kilometres |
| Latitude range | 2.09 to 21.85 degrees north |
| Longitude range | 118.41 to 129.77 degrees east |
| Native event IDs | Not supplied in the workbook |

The workbook contains multiple magnitude columns:

- `Mw`: available for 478 records;
- `Ms`: available for 101 records;
- `Mb`: not populated in the inspected workbook;
- `Ml`: not populated in the inspected workbook.

The application preserves all available magnitude columns. For one common magnitude field, it uses this documented order:

1. Mw
2. Ms
3. Mb
4. Ml

This order is only a consistent data-processing rule. It does not mean that different magnitude scales are scientifically identical.

One supplied row has a selected magnitude of 4.8 even though the source description says the catalogue is M5+. That row is retained for transparency and provenance, but it is excluded from the strict M5+ forecast target.

The source file also contains intensity-report text. Ninety-one records do not have an intensity report. This optional missing text does not make the earthquake record unusable.

The PHIVOLCS seismicity PNG is useful as a visual reference, but the Excel workbook is the machine-readable source used by the application. The system does not extract event data from the image.

### 4.2 geoBoundaries Philippines ADM2 dataset

The geographical dataset contains administrative boundaries, not earthquake events.

The active boundary file contains 86 ADM2 features representing Philippine provinces. It allows the system to ask:

> Does this earthquake coordinate fall inside a province polygon?

The processing uses point-in-polygon assignment:

- If the coordinate falls inside a province boundary, the record receives that province.
- If it is offshore, outside the boundary polygons, or otherwise unmatched, it remains unassigned.
- The system does not silently assign an offshore record to the nearest province.

For the PHIVOLCS processed records:

- 57 records were assigned to a province;
- 500 records remained offshore or unassigned;
- 24 provinces were represented by assigned records.

This is why the map can show many records without a province name. The absence of a province name does not mean the earthquake record is invalid. It means the coordinate did not fall inside a province polygon.

### 4.3 USGS development dataset

The project also contains a separate USGS 2025 dataset with 794 records covering January 1 through December 31, 2025.

USGS was used during early development because it was available and technically useful for building the application. PHIVOLCS is now the active research-source dataset.

The system keeps USGS and PHIVOLCS separate. It does not automatically combine them, because they may use different:

- event identifiers;
- magnitude methods;
- update procedures;
- geographic descriptions;
- quality-control rules;
- coverage periods and magnitude limits.

USGS results should therefore be described as provisional development results, not final PHIVOLCS research findings.

## 5. Why we did not simply use another “better” dataset

A more suitable dataset for some research questions would be a long-term, all-magnitude, official Philippine catalogue with:

- many years of continuous coverage;
- a stable official event identifier;
- consistent magnitude measurements;
- reviewed locations and depths;
- province, region, and city assignments;
- complete records for small and large earthquakes;
- clear revision history;
- permission for research and redistribution.

That kind of dataset may exist inside an institution or may require a formal request, approval, or data-sharing arrangement. It should not be fabricated, guessed, or quietly replaced with a source that has different definitions.

The supplied PHIVOLCS file is the most appropriate available final research source for this project because it came directly from PHIVOLCS and includes official catalogue information. However, its supplied scope is still limited:

- it focuses on records listed as magnitude 5.0 and above;
- it ends in September 2026;
- it does not represent a complete 2026 calendar year;
- it does not provide a native event ID column;
- it does not provide reliable city and region fields for this application;
- many events are offshore or cannot be assigned to a province.

The correct research response is not to invent missing fields. The correct response is to document what the dataset can support, reject unsupported analyses, and rerun the pipeline if a better verified catalogue becomes available.

## 6. How the data becomes usable

The application uses a controlled pipeline.

### Step 1: Keep the original files unchanged

The raw PHIVOLCS Excel file, USGS CSV file, and geoBoundaries GeoJSON file are treated as read-only inputs.

The system does not overwrite the downloaded files.

### Step 2: Inspect the files

The inspection checks:

- how many rows exist;
- what the actual dates are;
- what columns exist;
- whether values are missing;
- whether timestamps can be read;
- whether coordinates are valid;
- whether duplicate records exist;
- which magnitude fields are populated;
- what administrative level the boundary file represents.

This prevents the application from making assumptions based only on a filename or a provider's broad description.

### Step 3: Convert sources into one common format

USGS and PHIVOLCS use different column names and file formats. The pipeline maps both sources into a common internal format called the canonical schema.

The canonical schema includes fields such as:

- source name;
- dataset import ID;
- source event ID;
- date and time;
- latitude and longitude;
- depth;
- selected magnitude;
- magnitude type;
- separate magnitude fields;
- intensity reports;
- province assignment;
- geographic assignment status;
- validation status.

The source-specific values are preserved so the application can explain where each record came from.

### Step 4: Validate and clean the records

The pipeline checks that required values are readable and reasonable. It checks timestamps, coordinates, depths, magnitudes, duplicate patterns, and source identifiers.

Cleaning does not mean hiding inconvenient records. Records that need review are retained with a documented status whenever possible.

### Step 5: Assign provinces where supported

The pipeline compares each earthquake point with the ADM2 province polygons. It records whether a province assignment was successful.

This creates a clear difference between:

- a record that is inside a province;
- a record that is offshore or unassigned;
- a record that may be outside the intended study area.

### Step 6: Create processed datasets

The cleaned PHIVOLCS file is stored separately from the raw workbook. The processed data is then used for EDA, clustering, forecasting, and database import.

### Step 7: Store records in PostgreSQL

The database stores:

- dataset import information;
- canonical earthquake records;
- clustering runs and assignments;
- source and provenance information.

This makes it possible to identify which source and dataset version produced a result.

### Step 8: Provide the API and website

FastAPI provides the backend endpoints. The React and Vite frontend requests data from FastAPI.

The website does not calculate statistics from only the visible page rows. The backend calculates the summaries and sends the results to the frontend.

## 7. What the website pages do

### Introduction page

The Introduction page explains the purpose of the system and links to:

- the Map Dashboard;
- the Experimental Forecast.

It also reminds users that the application describes historical catalogue records and does not provide warnings.

### Map Dashboard

The Map Dashboard contains:

- date filters;
- magnitude filters;
- location-assignment filters;
- summary cards;
- a Philippines-constrained map;
- earthquake markers;
- side panels for monthly records, magnitude, depth, provinces, location groups, and individual records.

How to read the map:

- Each point represents one record returned by the database.
- A larger marker means a larger magnitude in the source record.
- Different colors represent computer-created location groups.
- A location group is not a fault, danger zone, or safety ranking.
- Some points have no province because they are offshore or outside the province polygons.

How to read the charts:

- A taller or longer bar means more records.
- A magnitude chart shows how many records fall into each size range.
- A depth chart shows how many records fall into each depth range.
- A monthly chart shows how many records were listed in each month.
- These charts describe the supplied catalogue. They do not show earthquake probability or danger.

### Experimental Forecast

This is a separate page from the map. It estimates the number of qualifying catalogue records in future periods using the available historical PHIVOLCS data.

The page currently supports:

- Philippines-wide monthly estimates;
- yearly totals created by adding monthly estimates.

It does not currently support:

- city estimates;
- province estimates;
- region estimates;
- weekly estimates.

Those controls are unavailable because the current data does not provide enough reliable information for a responsible geographic or weekly forecast.

## 8. How the machine-learning part works

The project contains two different types of machine learning or statistical analysis. They should not be confused.

### 8.1 Location grouping: K-Means

K-Means is used to group records according to their geographic coordinates.

In simple terms:

1. The system reads the latitude and longitude of each eligible record.
2. It searches for groups of nearby points.
3. Each point receives a group label.
4. The website displays the groups using colors.

K-Means does not predict the next earthquake. It does not know about faults, building damage, population, or hazard. It only summarizes the geographic arrangement of the records.

The group number is not a ranking. Group 1 is not automatically more important than Group 0.

### 8.2 Count forecasting

The predictive feature uses a different task. It does not try to predict an individual earthquake.

The target is:

> How many strict PHIVOLCS M5+ catalogue records may be listed in a future month?

The system compares simple methods before considering more complex count models:

1. Historical average: use the average number of records in the observed history.
2. Previous period: use the number from the previous month.
3. Same period last year: use the record count from the same month one year earlier.
4. Poisson count model: a statistical model designed for non-negative counts.
5. Overdispersed count model: a count model that allows the records to vary more widely than a basic count model expects.

The technical names are included in the documentation for transparency, but a normal user does not need to understand the equations to use the interface.

## 9. How the forecast was trained and tested

The forecast uses monthly counts, not individual earthquake rows as separate prediction targets.

The monthly series contains:

- 81 monthly observations;
- January 2020 through September 2026;
- 556 strict M5+ records;
- one below-threshold row retained in the cleaned data but excluded from the forecast target.

The process is time-ordered:

1. The model starts with the first 24 months of history.
2. It predicts the next month.
3. The actual next month is then revealed to evaluate the result.
4. The training history is extended by one month.
5. The process repeats until the end of the observed data.

This produced 57 historical one-month test opportunities.

This method is important because the model is not allowed to look into the future while pretending to make an earlier prediction. This is called time-ordered testing.

The models were compared using error measures. In simple language, these measures ask:

- How far were the estimates from the actual counts?
- Did the model make large mistakes?
- Did the model behave reasonably for count data?

## 10. What the predictive result is

The current selected method is the historical average because the more complex models did not consistently perform better.

The Experimental Forecast page now lets the user choose which of these three main outputs to display: Historical Average, Poisson Regression, or Negative Binomial Regression. The page still marks the historically best-performing method as “Recommended.” Choosing another method is comparison mode; it does not change the recommendation or turn the result into an earthquake prediction.

Current result:

| Result | Meaning |
|---|---|
| About 6.9 records per month | The historical average of 556 strict records across 81 months |
| 0 to 22 likely count range | A broad model-based range of possible catalogue counts |
| Forecast months | October 2026 through March 2027 in the current six-month example |
| Selected method | Historical average |
| Source | PHIVOLCS only |
| Dataset status | Dataset-relative and experimental |

The value 6.9 is not an exact whole-number prediction. It is an average, so it can be a decimal. A real month can contain 0 records, 1 record, 10 records, or another whole number.

The range is repeated because the selected method uses the same overall average and historical variation for each future month. The range is not saying that every month will have the same actual count.

The forecast should be stated in a presentation like this:

> “Using the supplied PHIVOLCS catalogue from January 2020 through September 2026, the system estimates an average of about seven qualifying catalogue records per month. The broad model-based range is 0 to 22 records. This is an estimate of catalogue counts, not a prediction or warning about future earthquakes.”

## 11. Why province and city prediction are not available

Province and city prediction would require enough reliable records for each area across many time periods.

The current data does not meet that requirement:

- only 57 records were assigned to provinces;
- those records represented 24 provinces;
- no province passed the project's screening rule for an initial predictive control;
- reliable city fields were not supplied;
- reliable region assignment was not available in the current pipeline;
- many source events were offshore or unassigned.

The system therefore allows province-level descriptive rankings but does not pretend that it can make defensible province-level forecasts.

This is a strength of the system: it refuses to produce a result when the available evidence is too weak.

## 12. Advantages of the system

### Data advantages

- Uses a supplied PHIVOLCS catalogue rather than inventing records.
- Preserves the original raw files.
- Keeps source names, dataset versions, and provenance.
- Preserves multiple PHIVOLCS magnitude fields.
- Records the limitations of the source data.

### Software advantages

- Uses a reusable data pipeline instead of hardcoded one-time processing.
- Separates raw, cleaned, and database-imported data.
- Provides a PostgreSQL database for structured querying.
- Provides a FastAPI backend and React frontend.
- Uses shared filters across the dashboard.
- Includes loading states and safe error messages.
- Includes automated tests for important backend and frontend behavior.
- Supports a future controlled source replacement with minimal code changes.

### Analysis advantages

- Shows the actual date coverage instead of assuming a full year.
- Uses explicit geographic assignment rules.
- Keeps offshore and unassigned records visible.
- Separates descriptive grouping from predictive forecasting.
- Tests simple baselines before accepting a more complex model.
- Uses time-ordered testing to avoid using future data incorrectly.
- Labels results as historical, experimental, or provisional when appropriate.

### Presentation advantages

- The map makes spatial patterns easier to explain.
- Charts make large record tables easier to understand.
- The interface now includes beginner-friendly explanations.
- The presenter can demonstrate both useful analysis and responsible limitations.

## 13. Disadvantages and limitations

### Dataset limitations

- The PHIVOLCS source is not an all-magnitude catalogue.
- The observed period ends in September 2026.
- The 2026 calendar year is incomplete.
- The workbook has no native event ID column.
- Magnitude fields are not equally populated.
- Many events are offshore or cannot be assigned to provinces.
- Provider parameters may be recalculated during later review.
- The source does not provide enough city, region, or province data for geographic prediction.

### Analysis limitations

- A map of records is not a hazard map.
- A location group is not proof of a geological hotspot.
- A higher record count does not automatically mean higher risk.
- The system does not include population, buildings, faults, soil, tsunami exposure, or damage information.
- The forecast sample is relatively small for a complicated prediction problem.
- The selected forecast is intentionally simple and therefore repeats the same average estimate.
- The count range is broad and uncertain.
- A forecast of catalogue records is not a forecast of earthquake occurrence.

### Operational limitations

- The system is currently designed for local development and demonstration.
- It requires a working PostgreSQL database for live dashboard data.
- It is not a real-time monitoring service.
- It should not be used for emergency response or public safety decisions.
- It depends on the quality and availability of its source files.

## 14. Why the system is still useful

A system does not need to predict earthquakes to be useful.

This project is useful because it demonstrates how to:

- inspect a real scientific dataset carefully;
- identify what the data can and cannot answer;
- preserve source provenance;
- process coordinates with administrative boundaries;
- build a database-backed analytical application;
- create understandable visualizations;
- test a machine-learning idea responsibly;
- refuse unsupported predictions instead of fabricating confidence.

For a presentation, this responsible limitation is an important result. The project shows not only how to build a model, but also how to decide when a model should not make a stronger claim.

## 15. Suggested presentation structure

### Slide 1: Project title

“Earthquake Hotspot Finder: An Interactive Historical and Experimental Count-Analysis System for Philippine Earthquake Records.”

### Slide 2: Problem

Explain that earthquake records are difficult to understand in a large table. The system converts them into maps, filters, charts, province summaries, location groups, and a carefully limited count estimate.

### Slide 3: Data sources

Explain that the active research source is PHIVOLCS, the boundary source is geoBoundaries ADM2 provinces, and USGS is kept as a separate development dataset.

### Slide 4: Data facts

Present the actual facts:

- 557 PHIVOLCS event rows;
- January 2020 to September 1, 2026;
- source catalogue described as magnitude 5 and above;
- 556 strict M5+ records used for forecasting;
- 57 province-assigned records;
- 500 offshore or unassigned records.

### Slide 5: Processing pipeline

Show the flow:

```text
Raw files
  -> inspection
  -> validation and cleaning
  -> common data format
  -> province assignment
  -> database import
  -> API
  -> interactive website
```

### Slide 6: Dashboard demonstration

Show the filters, map, map points, colors, side peeks, monthly chart, magnitude chart, depth chart, and province list.

Say clearly that the map describes the supplied records and is not a hazard map.

### Slide 7: Machine-learning component

Explain that K-Means groups nearby record locations. It is a descriptive grouping method, not an earthquake prediction method.

### Slide 8: Forecasting component

Explain that the target is the number of PHIVOLCS catalogue records per month, not the exact time or location of an earthquake.

### Slide 9: Forecast result

Say:

> “The selected historical-average method gives approximately 6.9 qualifying catalogue records per month, with a broad 0 to 22 model-based range. This result is dataset-relative and experimental. It is not an earthquake prediction or warning.”

### Slide 10: Limitations and future work

Explain that a longer, reviewed, all-magnitude dataset with stable identifiers and better geographic fields could support stronger analysis. Any future dataset must be inspected and processed independently before replacing the active source.

## 16. Short presentation script

> Earthquake Hotspot Finder is an interactive system for exploring Philippine earthquake catalogue records. It uses the supplied PHIVOLCS Excel catalogue as its active research source and uses geoBoundaries province polygons to assign records where the coordinates fall inside a province. The system preserves the original data, validates the records, stores them in PostgreSQL, and provides a FastAPI backend and React website.
>
> The Map Dashboard shows where the supplied records are located, how their magnitudes and depths are distributed, which provinces contain assigned records, and which nearby records form broad location groups. These groups describe the data; they are not hazard zones or predictions.
>
> The machine-learning portion has two separate parts. K-Means groups records by geographic coordinates. The experimental forecast estimates the number of PHIVOLCS catalogue records in future months. The forecast uses a historical average because more complex models did not consistently perform better in time-ordered testing. The current estimate is about 6.9 qualifying records per month with a broad 0 to 22 range. This is an estimate of catalogue counts, not a prediction of when, where, or how strong the next earthquake will be.
>
> The main contribution of the project is a transparent and responsible analytical workflow. It shows useful patterns while clearly identifying what the current data cannot support.

## 17. Common questions and simple answers

### Is this an earthquake prediction system?

No. It estimates catalogue record counts and describes historical spatial patterns. It does not predict individual earthquakes.

### Why is the forecast 6.9 instead of a whole number?

Because 6.9 is an average across many months. An actual month will contain a whole number of records, but the average can be a decimal.

### Why is the range 0 to 22 every month?

The selected method uses one overall historical average and one overall estimate of how much monthly counts vary. Because those inputs are the same for each future month, the range repeats.

### Does a location group mean a hotspot or fault?

No. It only means the computer found nearby coordinates in the supplied records. It does not prove a fault, hazard, or future activity.

### Why are many records not assigned to provinces?

Many event coordinates are offshore or outside the province polygons. The system does not force them into the nearest province because that could create a false assignment.

### Why not predict each province?

Only 57 records were assigned to provinces, spread across 24 provinces, and no province passed the data-sufficiency screening rule. A province model would be too sparse to present responsibly.

### Why not merge USGS and PHIVOLCS?

The sources use different identifiers, methods, coverage, and update rules. Combining them without a verified matching process could duplicate or incorrectly combine events.

### What would improve the system?

The most useful improvement would be a longer, reviewed, all-magnitude official catalogue with stable event IDs and reliable region, province, and city fields. The system could then be re-inspected and reprocessed using the existing pipeline.

## 18. Related project documents

- [PHIVOLCS inspection report](PHIVOLCS_DATA_INSPECTION_REPORT.md)
- [PHIVOLCS data dictionary](PHIVOLCS_DATA_DICTIONARY.md)
- [Data processing rules](DATA_PROCESSING_RULES.md)
- [Architecture](ARCHITECTURE.md)
- [Forecasting methods](FORECASTING_METHODS.md)
- [Experimental forecast feature](EXPERIMENTAL_FORECAST_FEATURE.md)
- [Forecast API](FORECAST_API.md)
- [Final validation report](FINAL_VALIDATION.md)
- [Dataset transition policy](DATASET_TRANSITION_POLICY.md)
