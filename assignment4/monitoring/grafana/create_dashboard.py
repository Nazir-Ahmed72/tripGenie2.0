import json
from pathlib import Path

datasource = {
    "type": "prometheus",
    "uid": "tripgenie-prometheus"
}

panels = []

def create_panel(pid, title, queries, unit, x, y):
    targets = []

    for index, (query, legend) in enumerate(queries):
        targets.append({
            "refId": chr(65 + index),
            "expr": query,
            "legendFormat": legend,
            "datasource": datasource,
            "range": True
        })

    defaults = {
        "unit": unit,
        "min": 0,
        "color": {
            "mode": "palette-classic"
        },
        "custom": {
            "drawStyle": "line",
            "lineWidth": 2,
            "fillOpacity": 15,
            "showPoints": "never"
        }
    }

    if unit == "percent":
        defaults["max"] = 100

    panel = {
        "id": pid,
        "title": title,
        "type": "timeseries",
        "datasource": datasource,
        "gridPos": {
            "h": 8,
            "w": 12,
            "x": x,
            "y": y
        },
        "targets": targets,
        "fieldConfig": {
            "defaults": defaults,
            "overrides": []
        },
        "options": {
            "legend": {
                "displayMode": "list",
                "placement": "bottom",
                "showLegend": True
            },
            "tooltip": {
                "mode": "multi",
                "sort": "desc"
            }
        }
    }

    panels.append(panel)


# Panel 1: CPU usage
create_panel(
    1,
    "CPU Usage",
    [(
        '100 * (1 - avg by (node) (rate(node_cpu_seconds_total{job="node-exporter",mode="idle"}[1m])))',
        "{{node}}"
    )],
    "percent",
    0, 0
)


# Panel 2: Memory usage
create_panel(
    2,
    "Memory Usage",
    [(
        '100 * (1 - node_memory_MemAvailable_bytes{job="node-exporter"} / node_memory_MemTotal_bytes{job="node-exporter"})',
        "{{node}}"
    )],
    "percent",
    12, 0
)


# Panel 3: Disk usage
create_panel(
    3,
    "Disk Usage",
    [(
        '100 * (1 - node_filesystem_avail_bytes{job="node-exporter",mountpoint="/"} / node_filesystem_size_bytes{job="node-exporter",mountpoint="/"})',
        "{{node}}"
    )],
    "percent",
    0, 8
)


# Panel 4: Network traffic
create_panel(
    4,
    "Network Traffic",
    [
        (
            'sum by (node) (rate(node_network_receive_bytes_total{job="node-exporter",device=~"eth.*|en.*"}[1m]))',
            "{{node}} - Received"
        ),
        (
            'sum by (node) (rate(node_network_transmit_bytes_total{job="node-exporter",device=~"eth.*|en.*"}[1m]))',
            "{{node}} - Transmitted"
        )
    ],
    "Bps",
    12, 8
)


# Panel 5: Database status
panels.append({
    "id": 5,
    "title": "Database Status",
    "type": "stat",
    "datasource": datasource,
    "gridPos": {
        "h": 8,
        "w": 12,
        "x": 0,
        "y": 16
    },
    "targets": [
        {
            "refId": "A",
            "expr": 'probe_success{job="database-tcp"}',
            "legendFormat": "PostgreSQL",
            "datasource": datasource,
            "instant": True,
            "range": False
        }
    ],
    "fieldConfig": {
        "defaults": {
            "color": {
                "mode": "thresholds"
            },
            "mappings": [
                {
                    "type": "value",
                    "options": {
                        "0": {
                            "text": "DOWN",
                            "color": "red"
                        },
                        "1": {
                            "text": "UP",
                            "color": "green"
                        }
                    }
                }
            ],
            "thresholds": {
                "mode": "absolute",
                "steps": [
                    {"color": "red", "value": None},
                    {"color": "green", "value": 1}
                ]
            }
        },
        "overrides": []
    },
    "options": {
        "colorMode": "background",
        "graphMode": "none",
        "textMode": "value",
        "reduceOptions": {
            "calcs": ["lastNotNull"],
            "values": False
        }
    }
})


# Panel 6: Website response time
create_panel(
    6,
    "Page Response Time",
    [(
        'probe_duration_seconds{job="webapp-http"}',
        "TripGenie Response Time"
    )],
    "s",
    12, 16
)

panels[-1]["fieldConfig"]["defaults"]["thresholds"] = {
    "mode": "absolute",
    "steps": [
        {"color": "green", "value": None},
        {"color": "red", "value": 1}
    ]
}

panels[-1]["fieldConfig"]["defaults"]["custom"]["thresholdsStyle"] = {
    "mode": "line"
}


dashboard = {
    "title": "FA23-BDS-032 Cluster Monitoring",
    "uid": "fa23-bds-032-monitoring",
    "tags": ["TripGenie", "Kubernetes", "Assignment-4"],
    "timezone": "browser",
    "schemaVersion": 39,
    "version": 1,
    "refresh": "15s",
    "time": {
        "from": "now-15m",
        "to": "now"
    },
    "editable": True,
    "panels": panels
}

payload = {
    "dashboard": dashboard,
    "overwrite": True,
    "message": "TripGenie Assignment 4 Dashboard"
}

directory = Path(__file__).parent

with open(directory / "dashboard.json", "w") as file:
    json.dump(dashboard, file, indent=4)

with open(directory / "dashboard-import.json", "w") as file:
    json.dump(payload, file, indent=4)

with open(directory / "promql-queries.txt", "w") as file:
    for panel in panels:
        file.write(panel["title"] + "\n")
        for target in panel["targets"]:
            file.write(target["expr"] + "\n")
        file.write("\n")

print("Dashboard generated successfully!")
print("Dashboard: FA23-BDS-032 Cluster Monitoring")
print("Total panels:", len(panels))
