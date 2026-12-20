import { useCallback, useEffect, useMemo, useState } from "react";

import {
  CircleMarker,
  MapContainer,
  Popup,
  TileLayer,
  ZoomControl,
} from "react-leaflet";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import "leaflet/dist/leaflet.css";

import {
  ApiError,
  getClusters,
  getEarthquakes,
  getForecast,
  getHealth,
  getProvinceActivity,
  getReadiness,
  getSummary,
} from "./services/api";

const DEFAULT_FILTERS = {
  import_id: import.meta.env.VITE_DEFAULT_IMPORT_ID || "phivolcs-2020-2026-m5plus-v1",
  start_date: "2020-01-05",
  end_date: "2026-09-01",
  min_magnitude: "",
  max_magnitude: "",
  geographic_assignment_status: "",
};

const STATUS_LABELS = {
  assigned: "Inside a province",
  offshore_or_unassigned: "Offshore or no province",
  outside_study_scope_candidate: "Outside the study area",
};

const STATUS_COLORS = {
  assigned: "#54d6a0",
  offshore_or_unassigned: "#f2b872",
  outside_study_scope_candidate: "#f27d92",
};

const MODEL_LABELS = {
  historical_mean: "Historical average",
  previous_period: "Previous period",
  seasonal_naive: "Same period last year",
  poisson_regression: "Poisson count model",
  negative_binomial: "Overdispersed count model",
};

function modelLabel(model) {
  return MODEL_LABELS[model] || String(model || "Unknown method").replaceAll("_", " ");
}

function modelExplanation(model) {
  const explanations = {
    historical_mean: "The estimate uses the average number of qualifying records seen in the available historical months.",
    previous_period: "The estimate uses the number of qualifying records from the previous period.",
    seasonal_naive: "The estimate uses the number of qualifying records from the same period in the previous year.",
    poisson_regression: "This is a statistical counting method that looks for a gradual trend and repeating yearly pattern.",
    negative_binomial: "This is a statistical counting method that allows the historical counts to vary more widely than a basic count model expects.",
  };
  return explanations[model] || "The service selected this method after testing it against simple historical comparisons.";
}

function formatForecastPeriod(period, compact = false) {
  if (!period) return "—";
  const parts = String(period).split("–");
  const formatMonth = (value) => {
    const [year, month] = String(value).split("-").map(Number);
    if (!year || !month) return value;
    return new Intl.DateTimeFormat(undefined, {
      month: compact ? "short" : "long",
      year: "numeric",
      timeZone: "UTC",
    }).format(new Date(Date.UTC(year, month - 1, 1)));
  };
  return parts.length === 2 ? `${formatMonth(parts[0])} – ${formatMonth(parts[1])}` : formatMonth(parts[0]);
}

const PHILIPPINES_BOUNDS = [
  [4.2, 116.5],
  [21.6, 127.5],
];

const DEFAULT_FORECAST_FILTERS = {
  import_id: import.meta.env.VITE_DEFAULT_IMPORT_ID || "phivolcs-2020-2026-m5plus-v1",
  geography: "philippines",
  area: "Philippines",
  time_scale: "month",
  horizon: "6",
  model: "historical_mean",
};

const FORECAST_MODEL_OPTIONS = [
  { value: "historical_mean", label: "Historical Average", plain: "Uses the average number of records in the available history." },
  { value: "poisson_regression", label: "Poisson Regression", plain: "Looks for a gradual trend and repeating yearly pattern in the record counts." },
  { value: "negative_binomial", label: "Negative Binomial Regression", plain: "Allows for larger variation between monthly record counts." },
];

function formatNumber(value, digits = 0) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return Number(value).toLocaleString(undefined, {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  });
}

function formatDate(value) {
  if (!value) return "—";
  return new Intl.DateTimeFormat(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  }).format(new Date(value));
}

function formatDateTime(value) {
  if (!value) return "—";
  return new Intl.DateTimeFormat(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function errorMessage(error) {
  if (error instanceof ApiError && error.status === 503) {
    return "The API is running, but the database is not ready. Configure PostgreSQL and import the processed dataset to load live dashboard data.";
  }
  return error?.message || "The dashboard could not load data.";
}

function SummaryCard({ label, value, detail, accent = "blue" }) {
  return (
    <article className={`summary-card accent-${accent}`}>
      <p className="summary-label">{label}</p>
      <p className="summary-value">{value}</p>
      <p className="summary-detail">{detail}</p>
    </article>
  );
}

function BeginnerGuide({ forecast = false }) {
  return (
    <details className="help-panel" open={!forecast}>
      <summary>{forecast ? "How to understand these estimates" : "How to read this dashboard"}</summary>
      <div className="help-grid">
        {forecast ? (
          <>
            <div><strong>Estimated records</strong><span>The central estimate of how many qualifying records may appear.</span></div>
            <div><strong>Past average</strong><span>The average number of qualifying records in the available history.</span></div>
            <div><strong>Likely count range</strong><span>A broad range of possible catalogue counts. It is not a warning or a guarantee.</span></div>
            <div><strong>Future period</strong><span>The month or year being estimated after the available records end.</span></div>
          </>
        ) : (
          <>
            <div><strong>Map points</strong><span>Each point is one recorded earthquake. Bigger points mean larger magnitude.</span></div>
            <div><strong>Bar charts</strong><span>A taller or longer bar means more records. It does not mean greater danger.</span></div>
            <div><strong>Location groups</strong><span>Nearby records are placed in the same color group. Groups are not danger zones.</span></div>
            <div><strong>Province list</strong><span>Shows where records fall inside a province boundary. Offshore records are listed separately.</span></div>
          </>
        )}
      </div>
    </details>
  );
}

export function FilterBar({ draft, setDraft, onSubmit, onReset, loading }) {
  function update(key, value) {
    setDraft((current) => ({ ...current, [key]: value }));
  }

  return (
    <form className="filter-panel" onSubmit={onSubmit}>
      <div className="filter-heading">
        <div>
          <p className="section-kicker">Explore the records</p>
          <h2>Filters</h2>
        </div>
        <span className="filter-note" title="UTC is the standard time used by the source data">Dates use source time · both dates included</span>
      </div>
      <div className="filter-grid">
        <label>
          <span>From date</span>
          <input
            type="date"
            value={draft.start_date}
            onChange={(event) => update("start_date", event.target.value)}
          />
        </label>
        <label>
          <span>To date</span>
          <input
            type="date"
            value={draft.end_date}
            onChange={(event) => update("end_date", event.target.value)}
          />
        </label>
        <label>
          <span>Minimum magnitude</span>
          <input
            type="number"
            min="-10"
            max="20"
            step="0.1"
            placeholder="Any"
            value={draft.min_magnitude}
            onChange={(event) => update("min_magnitude", event.target.value)}
          />
        </label>
        <label>
          <span>Maximum magnitude</span>
          <input
            type="number"
            min="-10"
            max="20"
            step="0.1"
            placeholder="Any"
            value={draft.max_magnitude}
            onChange={(event) => update("max_magnitude", event.target.value)}
          />
        </label>
        <label>
          <span>Location assignment</span>
          <select
            value={draft.geographic_assignment_status}
            onChange={(event) => update("geographic_assignment_status", event.target.value)}
          >
            <option value="">All statuses</option>
            <option value="assigned">Inside a province</option>
            <option value="offshore_or_unassigned">Offshore or no province</option>
            <option value="outside_study_scope_candidate">Outside the study area</option>
          </select>
        </label>
        <div className="filter-actions">
          <button className="primary-button" type="submit" disabled={loading}>
            {loading ? "Refreshing…" : "Apply filters"}
          </button>
          <button className="quiet-button" type="button" onClick={onReset} disabled={loading}>
            Reset
          </button>
        </div>
      </div>
    </form>
  );
}

function DistributionBars({ items, labelKey, valueKey, color = "blue", emptyText }) {
  if (!items?.length) return <p className="empty-state">{emptyText || "No distribution is available."}</p>;
  const fill = color === "coral" ? "#ff8f8f" : color === "teal" ? "#66d9c2" : "#6db5ff";
  return (
    <div className="recharts-box distribution-chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={items} layout="vertical" margin={{ top: 0, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="rgba(190, 211, 236, 0.09)" horizontal={false} />
          <XAxis type="number" allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: "#8f9eb2", fontSize: 10 }} />
          <YAxis type="category" dataKey={labelKey} width={92} axisLine={false} tickLine={false} tick={{ fill: "#8f9eb2", fontSize: 10 }} />
          <Tooltip
            cursor={{ fill: "rgba(190, 211, 236, 0.06)" }}
            contentStyle={{ background: "#172438", border: "1px solid rgba(190, 211, 236, 0.18)", borderRadius: 8, color: "#e7edf5", fontSize: 12 }}
            formatter={(value) => [formatNumber(value), "Records"]}
          />
          <Bar dataKey={valueKey} fill={fill} radius={[0, 5, 5, 0]} barSize={12} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function MonthlyChart({ items }) {
  if (!items?.length) return <p className="empty-state">No monthly activity is available.</p>;
  return (
    <div className="recharts-box monthly-recharts" aria-label="Earthquake records by month">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={items} margin={{ top: 8, right: 4, bottom: 0, left: -18 }}>
          <CartesianGrid stroke="rgba(190, 211, 236, 0.09)" vertical={false} />
          <XAxis dataKey="month" tickFormatter={(value) => value.slice(5)} axisLine={false} tickLine={false} tick={{ fill: "#8f9eb2", fontSize: 10 }} />
          <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: "#8f9eb2", fontSize: 10 }} />
          <Tooltip
            cursor={{ fill: "rgba(109, 181, 255, 0.08)" }}
            contentStyle={{ background: "#172438", border: "1px solid rgba(190, 211, 236, 0.18)", borderRadius: 8, color: "#e7edf5", fontSize: 12 }}
            labelFormatter={(label) => `Month: ${label}`}
            formatter={(value) => [formatNumber(value), "Records"]}
          />
          <Bar dataKey="earthquake_count" fill="#6db5ff" radius={[5, 5, 0, 0]} barSize={18} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function LegacyCoordinateMap({ assignments }) {
  const width = 760;
  const height = 390;
  const padding = { top: 28, right: 24, bottom: 46, left: 52 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const minLon = 117;
  const maxLon = 128.5;
  const minLat = 4;
  const maxLat = 22;
  const points = assignments || [];
  const clusterColors = ["#66d9c2", "#f4b860", "#ff7d9d", "#9b8cff", "#6db5ff", "#d7e27e"];

  function x(longitude) {
    return padding.left + ((Number(longitude) - minLon) / (maxLon - minLon)) * plotWidth;
  }

  function y(latitude) {
    return padding.top + (1 - (Number(latitude) - minLat) / (maxLat - minLat)) * plotHeight;
  }

  const validPoints = points.filter(
    (point) => Number.isFinite(Number(point.longitude)) && Number.isFinite(Number(point.latitude)),
  );

  return (
    <div className="map-wrap">
      <svg className="coordinate-map" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Earthquake coordinate map">
        <rect x="0" y="0" width={width} height={height} rx="18" className="map-background" />
        {[4, 8, 12, 16, 20].map((latitude) => (
          <g key={`lat-${latitude}`}>
            <line x1={padding.left} x2={width - padding.right} y1={y(latitude)} y2={y(latitude)} className="map-grid" />
            <text x={padding.left - 10} y={y(latitude) + 4} textAnchor="end" className="map-axis-label">{latitude}°N</text>
          </g>
        ))}
        {[118, 121, 124, 127].map((longitude) => (
          <g key={`lon-${longitude}`}>
            <line x1={x(longitude)} x2={x(longitude)} y1={padding.top} y2={height - padding.bottom} className="map-grid" />
            <text x={x(longitude)} y={height - 18} textAnchor="middle" className="map-axis-label">{longitude}°E</text>
          </g>
        ))}
        <text x={padding.left} y={18} className="map-caption">Philippine region coordinate view</text>
        {validPoints.map((point, index) => {
          const cluster = Number(point.cluster_label);
          const color = clusterColors[Number.isFinite(cluster) ? cluster % clusterColors.length : 0];
          return (
            <circle
              key={`${point.event_id || point.source_event_id}-${index}`}
              cx={x(point.longitude)}
              cy={y(point.latitude)}
              r="4.2"
              fill={color}
              className="map-point"
              opacity="0.82"
            >
              <title>{`${point.source_event_id || "Event"} · cluster ${point.cluster_label}`}</title>
            </circle>
          );
        })}
      </svg>
      <div className="map-legend">
        <span><i className="legend-dot dot-cluster-a" /> Location group 0</span>
        <span><i className="legend-dot dot-cluster-b" /> Location group 1</span>
        <span className="map-count">{validPoints.length} plotted records</span>
      </div>
      <p className="map-footnote">Each point is an earthquake record. This map shows location patterns; it is not a hazard map.</p>
    </div>
  );
}

function CoordinateMap({ assignments }) {
  const points = assignments || [];
  const clusterColors = ["#66d9c2", "#f4b860", "#ff7d9d", "#9b8cff", "#6db5ff", "#d7e27e"];
  const validPoints = points.filter(
    (point) => Number.isFinite(Number(point.longitude)) && Number.isFinite(Number(point.latitude)),
  );

  return (
    <div className="map-wrap">
      <MapContainer
        className="leaflet-map"
        center={[12.8797, 121.774]}
        zoom={5.5}
        minZoom={5}
        maxZoom={10}
        bounds={PHILIPPINES_BOUNDS}
        maxBounds={PHILIPPINES_BOUNDS}
        maxBoundsViscosity={1}
        worldCopyJump={false}
        scrollWheelZoom
        zoomControl={false}
        preferCanvas
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ZoomControl position="bottomright" />
        {validPoints.map((point, index) => {
          const cluster = Number(point.cluster_label);
          const color = clusterColors[Number.isFinite(cluster) ? cluster % clusterColors.length : 0];
          const magnitude = Number(point.magnitude);
          const radius = Number.isFinite(magnitude) ? Math.max(4, Math.min(10, (magnitude - 3.5) * 2.1)) : 5;
          return (
            <CircleMarker
              key={`${point.event_id || point.source_event_id}-${index}`}
              center={[Number(point.latitude), Number(point.longitude)]}
              radius={radius}
              pathOptions={{ color: "#f5fbff", weight: 1.25, fillColor: color, fillOpacity: 0.86 }}
            >
              <Popup>
                <strong>{point.source_event_id || "Earthquake event"}</strong><br />
                {point.occurred_at ? formatDateTime(point.occurred_at) : "Time unavailable"}<br />
                Magnitude {formatNumber(point.magnitude, 1)} · Depth {point.depth_km === null || point.depth_km === undefined ? "—" : `${formatNumber(point.depth_km, 1)} km`}<br />
                {point.province_name || STATUS_LABELS[point.geographic_assignment_status] || "Unassigned"}<br />
                Location group {point.cluster_label}<br />
                {Number(point.latitude).toFixed(3)}°N, {Number(point.longitude).toFixed(3)}°E
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>
      <div className="map-legend">
        <span><i className="legend-dot dot-cluster-a" /> Location group 0</span>
        <span><i className="legend-dot dot-cluster-b" /> Location group 1</span>
        <span className="map-count">{validPoints.length} plotted records</span>
      </div>
      <p className="map-footnote">The map stays within the Philippines. Larger markers mean larger magnitude; colors show computer-created location groups. This is not a hazard map.</p>
    </div>
  );
}

function ProvinceRanking({ provinces }) {
  const topProvinces = (provinces || []).slice(0, 10);
  const max = Math.max(...topProvinces.map((item) => Number(item.earthquake_count) || 0), 1);
  if (!topProvinces.length) return <p className="empty-state">No province assignments match these filters.</p>;

  return (
    <div className="ranking-list">
      {topProvinces.map((province, index) => (
        <div className="ranking-row" key={province.province_name}>
          <span className="ranking-number">{String(index + 1).padStart(2, "0")}</span>
          <span className="ranking-name">{province.province_name}</span>
          <span className="ranking-bar"><i style={{ width: `${(province.earthquake_count / max) * 100}%` }} /></span>
          <strong>{formatNumber(province.earthquake_count)}</strong>
        </div>
      ))}
    </div>
  );
}

function StatusBreakdown({ counts }) {
  const entries = Object.entries(counts || {});
  if (!entries.length) return <p className="empty-state">No geographic assignment data.</p>;
  const total = entries.reduce((sum, [, value]) => sum + Number(value || 0), 0) || 1;
  return (
    <div className="status-breakdown">
      {entries.map(([status, value]) => (
        <div className="status-item" key={status}>
          <div className="status-item-heading">
            <span><i className="legend-dot" style={{ background: STATUS_COLORS[status] || "#9aabc0" }} /> {STATUS_LABELS[status] || status}</span>
            <strong>{formatNumber(value)}</strong>
          </div>
          <div className="status-track"><i style={{ width: `${(Number(value) / total) * 100}%`, background: STATUS_COLORS[status] || "#9aabc0" }} /></div>
        </div>
      ))}
    </div>
  );
}

function RecentEvents({ events }) {
  if (!events?.length) return <p className="empty-state">No events match these filters.</p>;
  return (
    <div className="table-scroll">
      <table>
        <thead><tr><th>Time (UTC)</th><th>Magnitude</th><th>Depth</th><th>Province / location</th></tr></thead>
        <tbody>
          {events.map((event) => (
            <tr key={event.event_id}>
              <td>{formatDateTime(event.occurred_at)}</td>
              <td><strong>{formatNumber(event.magnitude, 1)}</strong></td>
              <td>{event.depth_km === null ? "—" : `${formatNumber(event.depth_km, 1)} km`}</td>
              <td>{event.province_name || STATUS_LABELS[event.geographic_assignment_status] || "Unassigned"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const INSIGHT_ITEMS = [
  { id: "scope", label: "Scope", short: "SC" },
  { id: "temporal", label: "Monthly records", short: "MO" },
  { id: "magnitude", label: "Magnitude", short: "MG" },
  { id: "depth", label: "Depth", short: "DP" },
  { id: "provinces", label: "Provinces", short: "PR" },
  { id: "clusters", label: "Location groups", short: "LG" },
  { id: "records", label: "Records", short: "RE" },
];

export function InsightRail({ active, onSelect }) {
  return (
    <nav className="insight-rail" aria-label="Open analytical views">
      <p className="rail-label">Explore</p>
      {INSIGHT_ITEMS.map((item) => (
        <button
          className={`rail-button ${active === item.id ? "rail-button-active" : ""}`}
          type="button"
          key={item.id}
          aria-label={`Open ${item.label} side peek`}
          aria-pressed={active === item.id}
          onClick={() => onSelect(active === item.id ? null : item.id)}
        >
          <span className="rail-icon">{item.short}</span>
          <span>{item.label}</span>
        </button>
      ))}
    </nav>
  );
}

function InsightPeek({ active, summary, dashboard, onClose }) {
  if (!active) return null;

  const item = INSIGHT_ITEMS.find((entry) => entry.id === active);
  let content;
  if (active === "scope") {
    content = (
      <>
        <p className="panel-copy">A record receives a province only when its coordinates fall inside a province boundary. Offshore records and records outside the Philippines remain visible instead of being forced into a province.</p>
        <StatusBreakdown counts={summary.geographic_assignment_counts} />
        <div className="mini-callout"><strong>{formatNumber(summary.assigned_province_count)}</strong><span>provinces represented by the records shown</span></div>
      </>
    );
  } else if (active === "temporal") {
    content = <><p className="panel-copy">Each bar shows how many earthquake records were recorded in that month. A taller bar means more records, not a stronger or more dangerous month.</p><MonthlyChart items={summary.monthly_activity} /></>;
  } else if (active === "magnitude") {
    content = <><p className="panel-copy">This groups records by earthquake size. The bars show how many records fall into each size range.</p><DistributionBars items={summary.magnitude_distribution} labelKey="magnitude_bin" valueKey="earthquake_count" color="coral" /></>;
  } else if (active === "depth") {
    content = <><p className="panel-copy">This groups records by how deep they began. The bars show how many records fall into each depth range.</p><DistributionBars items={summary.depth_distribution} labelKey="depth_bin" valueKey="earthquake_count" color="teal" /></>;
  } else if (active === "provinces") {
    content = <><p className="panel-copy">This list counts records whose coordinates fall inside each province boundary. It is a record count, not a safety ranking.</p><ProvinceRanking provinces={dashboard.provinces} /></>;
  } else if (active === "clusters") {
    content = (
      <>
        <div className="cluster-summary-list">{dashboard.clusters.summaries.map((cluster) => <div className="cluster-summary" key={cluster.cluster_label}><span className="cluster-swatch" style={{ background: ["#66d9c2", "#f4b860", "#ff7d9d", "#9b8cff"][cluster.cluster_label % 4] }} /><div><strong>Location group {cluster.cluster_label}</strong><span>{formatNumber(cluster.record_count)} records · average magnitude {formatNumber(cluster.mean_magnitude, 2)}</span></div><b>{formatNumber(cluster.percentage_of_clustered_records, 1)}%</b></div>)}</div>
        <p className="small-note">These groups are created from event locations. They are not rankings, danger zones, or proof that one area is more hazardous.</p>
      </>
    );
  } else if (active === "records") {
    content = <><p className="panel-copy">These are the individual records currently included by your filters. Times are shown in UTC, the standard time used by the source data.</p><RecentEvents events={dashboard.events.data} /></>;
  }

  return (
    <aside className="insight-peek" aria-label={`${item.label} details`}>
      <div className="peek-heading">
        <div><p className="section-kicker">Side peek</p><h2>{item.label}</h2></div>
        <button className="peek-close" type="button" onClick={onClose} aria-label="Close side peek">×</button>
      </div>
      {content}
    </aside>
  );
}

export function ForecastControls({ draft, setDraft, onSubmit, onReset, loading }) {
  function update(key, value) {
    setDraft((current) => ({
      ...current,
      [key]: value,
      ...(key === "time_scale" && value === "year" ? { horizon: "1" } : {}),
    }));
  }

  return (
    <form className="filter-panel forecast-controls" onSubmit={onSubmit}>
      <div className="filter-heading">
        <div><p className="section-kicker">Forecast from available records</p><h2>Forecast controls</h2></div>
        <span className="filter-note">PHIVOLCS only</span>
      </div>
      <div className="forecast-control-grid">
        <label>
          <span>Area</span>
          <select value={draft.geography} onChange={(event) => update("geography", event.target.value)}>
            <option value="philippines">Philippines-wide</option>
            <option value="province" disabled>Province (not available yet)</option>
            <option value="region" disabled>Region (not available yet)</option>
            <option value="city" disabled>City (not available yet)</option>
          </select>
        </label>
        <label><span>Area</span><input value={draft.area} readOnly aria-label="Forecast area" /></label>
        <label>
          <span>Model to display</span>
          <select aria-label="Forecast model" value={draft.model} onChange={(event) => update("model", event.target.value)}>
            {FORECAST_MODEL_OPTIONS.map((option) => <option value={option.value} key={option.value}>{option.label}{option.value === "historical_mean" ? " (recommended)" : ""}</option>)}
          </select>
        </label>
        <label>
          <span>Forecast period</span>
          <select value={draft.time_scale} onChange={(event) => update("time_scale", event.target.value)}>
            <option value="month">Month</option>
            <option value="year">Year (adds 12 monthly estimates)</option>
            <option value="week" disabled>Week (not available yet)</option>
          </select>
        </label>
        <label>
          <span>How many periods?</span>
          <select value={draft.horizon} onChange={(event) => update("horizon", event.target.value)}>
            {(draft.time_scale === "year" ? [1, 2, 3] : [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]).map((value) => (
              <option value={value} key={value}>{value} {draft.time_scale === "year" ? "year" : "month"}{value === 1 ? "" : "s"}</option>
            ))}
          </select>
        </label>
        <div className="filter-actions">
          <button className="primary-button" type="submit" disabled={loading}>{loading ? "Calculating…" : "Run forecast"}</button>
          <button className="quiet-button" type="button" onClick={onReset} disabled={loading}>Reset</button>
        </div>
      </div>
    </form>
  );
}

function ForecastComparisonChart({ points }) {
  if (!points?.length) return <p className="empty-state">No forecast points are available.</p>;
  const chartPoints = points.map((point) => ({
    ...point,
    display_period: formatForecastPeriod(point.period, true),
  }));
  return (
    <>
      <div className="recharts-box forecast-chart" aria-label="Estimated records compared with the past average">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartPoints} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
          <CartesianGrid stroke="rgba(190, 211, 236, 0.09)" vertical={false} />
          <XAxis dataKey="display_period" axisLine={false} tickLine={false} tick={{ fill: "#8f9eb2", fontSize: 10 }} />
          <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: "#8f9eb2", fontSize: 10 }} />
          <Tooltip
            cursor={{ fill: "rgba(109, 181, 255, 0.08)" }}
            contentStyle={{ background: "#172438", border: "1px solid rgba(190, 211, 236, 0.18)", borderRadius: 8, color: "#e7edf5", fontSize: 12 }}
            formatter={(value, name) => [formatNumber(value, 1), name === "expected_count" ? "About this many records" : "Past average"]}
          />
          <Bar dataKey="expected_count" name="expected_count" fill="#66d9c2" radius={[5, 5, 0, 0]} barSize={18} />
          <Bar dataKey="historical_mean_baseline" name="historical_mean_baseline" fill="#6db5ff" radius={[5, 5, 0, 0]} barSize={18} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="forecast-chart-legend" aria-label="Chart legend"><span><i className="legend-dot dot-forecast" /> About this many records</span><span><i className="legend-dot dot-average" /> Past average</span></div>
    </>
  );
}

function ForecastReadingGuide() {
  return (
    <section className="forecast-reading-guide" aria-label="How to read the forecast result">
      <div><p className="section-kicker">Start here</p><h2>How to read the result</h2><p>Read each forecast as a rough estimate of the number of catalogue records, not as a prediction of a specific earthquake.</p></div>
      <div className="forecast-reading-grid">
        <article><strong>1. Period</strong><p><b>October 2026</b> means the month from October 1 through October 31, 2026. A year range shows the twelve months being added together.</p></article>
        <article><strong>2. Estimated records</strong><p><b>7 records</b> means the model's central estimate is about seven qualifying PHIVOLCS records for that period. It does not guarantee that seven earthquakes will happen.</p></article>
        <article><strong>3. Likely count range</strong><p><b>0–22</b> shows a broad range of catalogue counts the model considers possible. It is not a danger range, a warning, or a probability of an earthquake.</p></article>
        <article><strong>4. Past average</strong><p>This is the average number of qualifying records per month in the available history. It is shown as a simple reference for comparison.</p></article>
      </div>
    </section>
  );
}

function ForecastModelComparison({ forecast }) {
  const recommendedModel = forecast.recommended_model || forecast.selected_model;
  return (
    <section className="panel forecast-model-comparison" aria-label="Forecast model comparison">
      <div className="panel-heading"><div><p className="section-kicker">Compare the methods</p><h2>Which method performed better?</h2></div><span className="panel-unit">historical testing</span></div>
      <p className="panel-copy">All three methods were tested against earlier PHIVOLCS months. A lower error score means the method was closer to the actual historical counts. It does not guarantee better future performance.</p>
      <div className="table-scroll"><table className="forecast-table model-comparison-table"><thead><tr><th>Method</th><th>Average error</th><th>Large-error score</th><th>Count-data score</th><th>Status</th></tr></thead><tbody>{FORECAST_MODEL_OPTIONS.map((option) => { const metric = forecast.metrics?.[option.value]; const recommended = option.value === recommendedModel; const displayed = option.value === forecast.selected_model; return <tr key={option.value} className={recommended ? "recommended-model-row" : ""}><td><strong>{option.label}</strong><br /><span className="table-subtext">{option.plain}</span></td><td>{metric ? formatNumber(metric.mae, 3) : "—"}</td><td>{metric ? formatNumber(metric.rmse, 3) : "—"}</td><td>{metric ? formatNumber(metric.mean_poisson_deviance, 3) : "—"}</td><td>{recommended ? <span className="model-status recommended">Recommended</span> : displayed ? <span className="model-status displayed">Displayed now</span> : <span className="model-status">Comparison</span>}</td></tr>; })}</tbody></table></div>
      <p className="small-note">Recommended means this method performed best under the current selection rule for this dataset. You may still choose another method to inspect its result.</p>
    </section>
  );
}

export function ExperimentalForecastPage() {
  const [draft, setDraft] = useState(DEFAULT_FORECAST_FILTERS);
  const [applied, setApplied] = useState(DEFAULT_FORECAST_FILTERS);
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadForecast = useCallback(async (params) => {
    setLoading(true);
    setError("");
    try {
      setForecast(await getForecast(params));
    } catch (requestError) {
      setForecast(null);
      setError(errorMessage(requestError));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadForecast(applied); }, [applied, loadForecast]);

  function submitForecast(event) {
    event.preventDefault();
    setApplied({ ...draft });
  }

  function resetForecast() {
    setDraft(DEFAULT_FORECAST_FILTERS);
    setApplied(DEFAULT_FORECAST_FILTERS);
  }

  return (
    <section className="forecast-page-content">
      <div className="dashboard-context-header">
        <div><p className="eyebrow">Experimental forecast</p><h1>Estimate the number of records.</h1><p className="intro-copy">Explore a cautious estimate of how many magnitude 5 and above earthquake records may appear in a future period, based on the available PHIVOLCS history.</p></div>
        <div className="dashboard-context-note"><span className="note-icon">!</span><span>These estimates use historical records only. They are not earthquake predictions, warnings, or hazard forecasts.</span></div>
      </div>

      <ForecastReadingGuide />
      <ForecastControls draft={draft} setDraft={setDraft} onSubmit={submitForecast} onReset={resetForecast} loading={loading} />
      {error && <section className="error-banner" role="alert"><div><strong>Forecast unavailable</strong><p>{error}</p></div><button className="quiet-button" type="button" onClick={() => loadForecast(applied)}>Try again</button></section>}
      {loading && !forecast ? (
        <section className="loading-panel"><div className="spinner" /><p>Calculating the experimental forecast…</p></section>
      ) : forecast ? (
        <>
          <section className="summary-grid forecast-summary" aria-label="Forecast summary">
            <SummaryCard label="Method shown" value={modelLabel(forecast.selected_model)} detail={forecast.selected_model_is_recommended ? "Recommended for this dataset" : `Comparison with ${modelLabel(forecast.recommended_model)}`} accent="green" />
            <SummaryCard label="Records studied (magnitude 5+)" value={formatNumber(forecast.analyzed_m5_plus_record_count)} detail={`${forecast.observed_start_month} — ${forecast.observed_end_month}`} accent="blue" />
            <SummaryCard label="First estimate" value={`${formatNumber(forecast.forecast[0]?.expected_count, 1)} records`} detail={formatForecastPeriod(forecast.forecast[0]?.period)} accent="coral" />
            <SummaryCard label="Source" value="PHIVOLCS" detail="Separate controlled import; USGS excluded" accent="violet" />
          </section>
          <ForecastModelComparison forecast={forecast} />
          {!forecast.selected_model_is_recommended && <section className="model-selection-note"><strong>Comparison mode:</strong> You are viewing {modelLabel(forecast.selected_model)}. The current recommended method is {modelLabel(forecast.recommended_model)} because it performed better during historical testing.</section>}
          <section className="forecast-result-grid">
            <article className="panel"><div className="panel-heading"><div><p className="section-kicker">Visual comparison</p><h2>Estimate and past average</h2></div><span className="panel-unit">number of records</span></div><ForecastComparisonChart points={forecast.forecast} /><p className="small-note">Green bars show the estimate for each future period. Blue bars show the average from the available past records.</p></article>
            <article className="panel forecast-explanation"><div className="panel-heading"><div><p className="section-kicker">How to read this</p><h2>{modelLabel(forecast.selected_model)}</h2></div></div><p className="panel-copy">{modelExplanation(forecast.selected_model)} The service also checks whether this method performs better than simple historical comparisons before using it.</p><div className="mini-callout"><strong>{formatNumber(forecast.historical_comparison.historical_mean_monthly_count, 2)}</strong><span>average records per month in the available history</span></div><details className="technical-details"><summary>Show technical method names</summary><p>Historical average, previous period, same period last year, Poisson count model, and overdispersed count model are compared using time-ordered testing.</p></details><p className="small-note">Source: {forecast.source_name} · dataset version: {forecast.import_id}. Target: records with magnitude 5.0 or above.</p></article>
          </section>
          <section className="panel forecast-table-panel"><div className="panel-heading"><div><p className="section-kicker">Forecast output</p><h2>What the numbers mean</h2></div><span className="panel-unit">based on historical records</span></div><div className="table-scroll"><table className="forecast-table"><thead><tr><th>Period being estimated</th><th>About this many records</th><th>Broad possible range</th><th>Past average</th><th>How it was estimated</th></tr></thead><tbody>{forecast.forecast.map((point) => <tr key={point.period}><td><strong>{formatForecastPeriod(point.period)}</strong></td><td>{formatNumber(point.expected_count, 1)}</td><td>{formatNumber(point.lower_95)} — {formatNumber(point.upper_95)}</td><td>{formatNumber(point.historical_mean_baseline, 1)}</td><td>{modelLabel(point.model)}</td></tr>)}</tbody></table></div><p className="small-note">The number in the second column is the central estimate. The range is included to show that the estimate is uncertain.</p></section>
          <section className="forecast-disclaimer" aria-label="Forecast limitations"><p className="section-kicker">Limitations and disclaimer</p><h2>Do not treat this as an earthquake prediction.</h2><ul>{forecast.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul></section>
        </>
      ) : null}
    </section>
  );
}

function LandingPage({ onOpenDashboard, onOpenForecast }) {
  return (
    <section className="landing-page-content">
      <div className="landing-hero">
        <div className="landing-copy">
          <p className="eyebrow">Philippine earthquake analytics</p>
          <h1>Read the pattern.<br /><em>Question the conclusion.</em></h1>
          <p className="intro-copy">Explore where and when earthquake records appear across the Philippines through a transparent, map-first research workspace.</p>
          <button className="quiet-button landing-forecast-cta" type="button" onClick={onOpenForecast}>Open Experimental Forecast</button>
          <button className="primary-button landing-cta" type="button" onClick={onOpenDashboard}>Open Map Dashboard <span aria-hidden="true">→</span></button>
        </div>
        <div className="landing-note">
          <span className="note-icon">i</span>
          <div><strong>PHIVOLCS research-source view</strong><br />The current dashboard uses the PHIVOLCS catalogue of magnitude 5 and above records. It describes historical records and location groups; it does not predict earthquakes or measure hazard.</div>
        </div>
      </div>

      <div className="landing-highlights" aria-label="Dashboard capabilities">
        <article className="landing-highlight"><span className="highlight-number">01</span><h2>See the geography</h2><p>Keep the Philippines spatial view in focus while the supporting analyses open as side peeks.</p></article>
        <article className="landing-highlight"><span className="highlight-number">02</span><h2>Trace the inputs</h2><p>Follow the imported PHIVOLCS records, province-boundary assignments, and source references used by the application.</p></article>
        <article className="landing-highlight"><span className="highlight-number">03</span><h2>Explore carefully</h2><p>Apply shared date, magnitude, and geographic-scope filters before interpreting distributions or clusters.</p></article>
      </div>

      <div className="landing-how">
        <p className="section-kicker">How to use it</p>
        <div className="how-steps"><span><b>Filter</b> choose the record window</span><span><b>Observe</b> inspect the map and side peeks</span><span><b>Question</b> read results as provisional evidence</span></div>
      </div>
    </section>
  );
}

function App() {
  const [page, setPage] = useState(() => (window.location.hash === "#dashboard" ? "dashboard" : window.location.hash === "#forecast" ? "forecast" : "landing"));
  const [draftFilters, setDraftFilters] = useState(DEFAULT_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(DEFAULT_FILTERS);
  const [dashboard, setDashboard] = useState(null);
  const [backendState, setBackendState] = useState("checking");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeInsight, setActiveInsight] = useState(null);

  const navigateTo = useCallback((nextPage) => {
    const nextHash = nextPage === "dashboard" ? "#dashboard" : nextPage === "forecast" ? "#forecast" : window.location.pathname;
    window.history.pushState({}, "", nextHash);
    setPage(nextPage);
    if (nextPage === "landing") setActiveInsight(null);
  }, []);

  useEffect(() => {
    const syncPage = () => setPage(window.location.hash === "#dashboard" ? "dashboard" : window.location.hash === "#forecast" ? "forecast" : "landing");
    window.addEventListener("popstate", syncPage);
    window.addEventListener("hashchange", syncPage);
    return () => {
      window.removeEventListener("popstate", syncPage);
      window.removeEventListener("hashchange", syncPage);
    };
  }, []);

  const loadDashboard = useCallback(async (filters) => {
    setLoading(true);
    setError("");
    try {
      const [health, readiness, summary, provinces, clusters, events] = await Promise.all([
        getHealth(),
        getReadiness(),
        getSummary(filters),
        getProvinceActivity(filters).catch((requestError) => {
          if (requestError instanceof ApiError && requestError.status === 404) return [];
          throw requestError;
        }),
        getClusters(filters),
        getEarthquakes(filters, { page: 1, page_size: 8 }),
      ]);
      setDashboard({ health, readiness, summary, provinces, clusters, events });
      setBackendState("connected");
    } catch (requestError) {
      setBackendState(requestError instanceof ApiError && requestError.status === 503 ? "database-pending" : "unavailable");
      setError(errorMessage(requestError));
      setDashboard(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (page !== "dashboard") return;
    loadDashboard(appliedFilters);
  }, [page, appliedFilters, loadDashboard]);

  const summary = dashboard?.summary;
  const activeRange = useMemo(
    () => `${formatDate(summary?.date_min_utc)} — ${formatDate(summary?.date_max_utc)}`,
    [summary],
  );

  function submitFilters(event) {
    event.preventDefault();
    setAppliedFilters({ ...draftFilters });
  }

  function resetFilters() {
    setDraftFilters(DEFAULT_FILTERS);
    setAppliedFilters(DEFAULT_FILTERS);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <button className="brand brand-button" type="button" onClick={() => navigateTo("landing")} aria-label="Open Earthquake Hotspot Finder introduction">
          <span className="brand-mark"><span /></span>
          <span><strong>Earthquake</strong> Hotspot Finder</span>
        </button>
        <div className="topbar-meta">
          <button className="header-nav-button" type="button" onClick={() => navigateTo(page === "dashboard" ? "landing" : "dashboard")}>
            {page === "dashboard" ? "Introduction" : "Map Dashboard"}
          </button>
          <button className="header-nav-button" type="button" onClick={() => navigateTo(page === "forecast" ? "landing" : "forecast")}>
            {page === "forecast" ? "Introduction" : "Experimental Forecast"}
          </button>
          {page === "dashboard" ? (
          <span className={`connection-pill connection-${backendState}`}>
            <i /> {backendState === "connected" ? "API connected" : backendState === "database-pending" ? "Database pending" : backendState === "checking" ? "Connecting" : "API unavailable"}
          </span>
          ) : <span className="connection-pill connection-connected"><i /> Explore overview</span>}
          <span className="dataset-pill">PHIVOLCS · 2020–Sep 2026 · magnitude 5+ records</span>
        </div>
      </header>

      <main className={`dashboard ${page === "dashboard" ? "dashboard-page" : page === "forecast" ? "forecast-page" : "landing-page"}`}>
        {page === "landing" ? (
          <LandingPage onOpenDashboard={() => navigateTo("dashboard")} onOpenForecast={() => navigateTo("forecast")} />
        ) : page === "forecast" ? (
          <ExperimentalForecastPage />
        ) : (
          <>
        <section className="dashboard-context-header">
          <div><p className="eyebrow">Map Dashboard</p><h1>Spatial view</h1><p className="intro-copy">The Philippines map stays in place while supporting information opens beside it.</p></div>
          <div className="dashboard-context-note"><span className="note-icon">+</span><span>Use the Explore buttons on the map to see monthly activity, magnitude, depth, provinces, location groups, and records.</span></div>
        </section>
        <BeginnerGuide />
        <section className="dashboard-intro">
          <div>
            <p className="eyebrow">Philippine earthquake analytics</p>
            <h1>Read the pattern.<br /><em>Question the conclusion.</em></h1>
            <p className="intro-copy">A transparent workspace for exploring where and when earthquake records appear across the Philippines.</p>
          </div>
          <div className="intro-note">
            <span className="note-icon">i</span>
            <div><strong>Historical catalogue view</strong><br />This dashboard describes the supplied PHIVOLCS catalogue of magnitude 5 and above records. It does not predict earthquakes or measure hazard.</div>
          </div>
        </section>

        <FilterBar
          draft={draftFilters}
          setDraft={setDraftFilters}
          onSubmit={submitFilters}
          onReset={resetFilters}
          loading={loading}
        />

        {error && (
          <section className="error-banner" role="alert">
            <div><strong>Dashboard data unavailable</strong><p>{error}</p></div>
            <button className="quiet-button" type="button" onClick={() => loadDashboard(appliedFilters)}>Try again</button>
          </section>
        )}

        {loading && !dashboard ? (
          <section className="loading-panel"><div className="spinner" /><p>Loading the analytical view…</p></section>
        ) : dashboard ? (
          <>
            <section className="summary-grid" aria-label="Summary statistics">
              <SummaryCard label="Records in view" value={formatNumber(summary.record_count)} detail="Records matching your filters" accent="blue" />
              <SummaryCard label="Magnitude range" value={`${formatNumber(summary.numeric_summary.magnitude?.min, 1)} — ${formatNumber(summary.numeric_summary.magnitude?.max, 1)}`} detail={`Middle value: ${formatNumber(summary.numeric_summary.magnitude?.median, 1)}`} accent="coral" />
              <SummaryCard label="Provinces represented" value={formatNumber(summary.assigned_province_count)} detail="Provinces found in the records shown" accent="green" />
              <SummaryCard label="Location groups" value={`${dashboard.clusters.selected_k}`} detail={`${formatNumber(dashboard.clusters.eligible_record_count)} records grouped by location`} accent="violet" />
            </section>

            {/* Legacy stacked panels replaced by the map-first side-peek workspace below.
            <section className="content-grid map-grid-section">
              <article className="panel map-panel">
                <div className="panel-heading"><div><p className="section-kicker">Spatial view</p><h2>Where records group</h2></div><span className="metric-chip">Colors show nearby-record groups</span></div>
                <CoordinateMap assignments={dashboard.clusters.assignments} />
              </article>
              <article className="panel status-panel">
                <div className="panel-heading"><div><p className="section-kicker">Geographic assignment</p><h2>What the boundary tells us</h2></div></div>
                <p className="panel-copy">Only points intersecting an ADM2 polygon receive a province. Offshore and nearby-country records remain visible as separate statuses.</p>
                <StatusBreakdown counts={summary.geographic_assignment_counts} />
                <div className="mini-callout"><strong>{formatNumber(summary.assigned_province_count)}</strong><span>unique provinces represented in the filtered view</span></div>
              </article>
            </section>

            <section className="content-grid charts-grid">
              <article className="panel chart-panel chart-wide"><div className="panel-heading"><div><p className="section-kicker">Temporal distribution</p><h2>Records by month</h2></div><span className="panel-unit">events / month</span></div><MonthlyChart items={summary.monthly_activity} /></article>
              <article className="panel chart-panel"><div className="panel-heading"><div><p className="section-kicker">Magnitude distribution</p><h2>How strong?</h2></div><span className="panel-unit">records</span></div><DistributionBars items={summary.magnitude_distribution} labelKey="magnitude_bin" valueKey="earthquake_count" color="coral" /></article>
              <article className="panel chart-panel"><div className="panel-heading"><div><p className="section-kicker">Depth distribution</p><h2>How deep?</h2></div><span className="panel-unit">records</span></div><DistributionBars items={summary.depth_distribution} labelKey="depth_bin" valueKey="earthquake_count" color="teal" /></article>
            </section>

            <section className="content-grid lower-grid">
              <article className="panel province-panel"><div className="panel-heading"><div><p className="section-kicker">Provincial activity</p><h2>Most represented provinces</h2></div><span className="panel-unit">assigned records</span></div><ProvinceRanking provinces={dashboard.provinces} /></article>
              <article className="panel cluster-panel"><div className="panel-heading"><div><p className="section-kicker">Model summary</p><h2>K-Means groupings</h2></div><span className="metric-chip">K = {dashboard.clusters.selected_k}</span></div><div className="cluster-summary-list">{dashboard.clusters.summaries.map((cluster) => <div className="cluster-summary" key={cluster.cluster_label}><span className="cluster-swatch" style={{ background: ["#66d9c2", "#f4b860", "#ff7d9d", "#9b8cff"][cluster.cluster_label % 4] }} /><div><strong>Cluster {cluster.cluster_label}</strong><span>{formatNumber(cluster.record_count)} records · mean M {formatNumber(cluster.mean_magnitude, 2)}</span></div><b>{formatNumber(cluster.percentage_of_clustered_records, 1)}%</b></div>)}</div><p className="small-note">Cluster labels are identifiers, not rankings. K-Means uses projected coordinates only.</p></article>
            </section>

            <section className="panel recent-panel"><div className="panel-heading"><div><p className="section-kicker">Record detail</p><h2>Latest records in view</h2></div><span className="panel-unit">sorted by UTC time</span></div><RecentEvents events={dashboard.events.data} /></section>
            */}
            <section className="visual-workspace" aria-label="Spatial view and analytical side peeks">
              <article className="panel map-panel main-map-panel">
                <div className="panel-heading"><div><p className="section-kicker">Spatial view</p><h2>Where records group</h2></div><span className="metric-chip">Colors show nearby-record groups</span></div>
                <CoordinateMap assignments={dashboard.clusters.assignments} />
                <div className="map-metrics">
                  <span><strong>{formatNumber(dashboard.clusters.eligible_record_count)}</strong> records shown on the map</span>
                  <span><strong>{formatNumber(dashboard.clusters.excluded_record_count)}</strong> records not grouped</span>
                  <span><strong>{dashboard.clusters.selected_k}</strong> location groups found</span>
                </div>
              </article>
              <InsightRail active={activeInsight} onSelect={setActiveInsight} />
              <InsightPeek active={activeInsight} summary={summary} dashboard={dashboard} onClose={() => setActiveInsight(null)} />
            </section>
          </>
        ) : null}
          </>
        )}

        <section className="footer-grid">
          <article className="footer-card"><p className="section-kicker">Sources</p><h2>Trace the inputs</h2><p>Results use the imported PHIVOLCS records and province-boundary data used to assign locations.</p><div className="source-links"><a href="https://earthquake.usgs.gov/earthquakes/search/" target="_blank" rel="noreferrer">USGS Earthquake Catalog ↗</a><a href="https://www.geoboundaries.org/" target="_blank" rel="noreferrer">geoBoundaries ↗</a><a href="https://www.phivolcs.dost.gov.ph/" target="_blank" rel="noreferrer">PHIVOLCS · preferred final source ↗</a></div></article>
          <article className="footer-card disclaimer-card"><p className="section-kicker">Scientific disclaimer</p><h2>Use this as an exploratory lens.</h2><p>These records and clusters are descriptive. They do not establish earthquake prediction, recurrence probability, causation, or provincial hazard. PHIVOLCS notes that catalogue parameters remain subject to recalculation, and the supplied file ends on September 1, 2026.</p></article>
        </section>
      </main>
      <footer className="site-footer"><span>Earthquake Hotspot Finder · PHIVOLCS research workspace</span><span>Historical dataset-relative view · UTC</span></footer>
    </div>
  );
}

export default App;
