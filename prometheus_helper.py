"""
prometheus_helper.py
Helpers to query Prometheus and adapt results for the GUI.
"""

from typing import Dict, Tuple, List
import os
import requests

# Change if you expose Prometheus differently
PROMETHEUS_URL = os.environ.get("PROM_URL", "http://localhost:9090")


def prom_query(query: str) -> List[dict]:
    """
    Run an instant query against Prometheus.
    Returns the 'result' array (list of series).
    """
    try:
        r = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": query},
            timeout=5,
        )
        r.raise_for_status()
        return r.json()["data"]["result"]
    except Exception as e:
        print("[prometheus] query error:", e)
        return []


def pod_cpu_mcores() -> Dict[str, float]:
    """
    CPU usage per pod in millicores.
    """
    # rate over 1m is responsive but stable enough
    q = 'sum(rate(container_cpu_usage_seconds_total{container!=""}[1m])) by (pod)'
    res = prom_query(q)
    out = {}
    for series in res:
        pod = series["metric"].get("pod")
        if not pod:
            continue
        val = float(series["value"][1]) * 1000.0  # cores -> mCPU
        out[pod] = val
    return out


def pod_mem_mb() -> Dict[str, float]:
    """
    Memory usage per pod in MB.
    """
    q = 'sum(container_memory_usage_bytes{container!=""}) by (pod)'
    res = prom_query(q)
    out = {}
    for series in res:
        pod = series["metric"].get("pod")
        if not pod:
            continue
        val = float(series["value"][1]) / (1024 * 1024)
        out[pod] = val
    return out


def cluster_averages() -> Tuple[float, float]:
    """
    Returns (avg_cpu_mcores, avg_mem_mb) across all pods that report metrics.
    """
    cpu = pod_cpu_mcores()
    mem = pod_mem_mb()
    pods = set(cpu.keys()) | set(mem.keys())
    if not pods:
        return 0.0, 0.0
    avg_cpu = sum(cpu.get(p, 0.0) for p in pods) / len(pods)
    avg_mem = sum(mem.get(p, 0.0) for p in pods) / len(pods)
    return avg_cpu, avg_mem
