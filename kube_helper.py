"""
kube_helper.py
Thin wrapper around the Kubernetes Python client.
Provides: list_pods, create_pod, delete_pod, list_nodes.
"""

from typing import List, Dict, Optional
import time
from kubernetes import client, config
from kubernetes.client import ApiException


def _connect() -> client.CoreV1Api:
    """
    Load kube config (from ~/.kube/config or in-cluster) and return CoreV1Api.
    """
    try:
        config.load_kube_config()
    except Exception:
        # fallback when running inside a pod
        config.load_incluster_config()
    return client.CoreV1Api()


def list_pods(namespace: str = "default") -> List[Dict]:
    """
    Return a list of pods with basic info.
    """
    v1 = _connect()
    pods = v1.list_namespaced_pod(namespace)
    out = []
    for p in pods.items:
        out.append({
            "name": p.metadata.name,
            "phase": p.status.phase,
            "node": getattr(p.spec, "node_name", None) or "-",
            "age_s": _age_seconds(p.metadata.creation_timestamp)
        })
    return out


def list_nodes() -> List[str]:
    v1 = _connect()
    nodes = v1.list_node()
    return [n.metadata.name for n in nodes.items]


def create_pod(
    name: Optional[str] = None,
    image: str = "nginx",
    namespace: str = "default",
    container_port: int = 80,
) -> str:
    """
    Create a single-pod workload (simple demo pod).
    Returns the created pod name.
    """
    v1 = _connect()
    if not name:
        name = f"demo-{int(time.time())}"

    body = {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {"name": name, "labels": {"app": "demo"}},
        "spec": {
            "containers": [{
                "name": "main",
                "image": image,
                "ports": [{"containerPort": container_port}]
            }]
        }
    }
    v1.create_namespaced_pod(namespace=namespace, body=body)
    return name


def delete_pod(name: str, namespace: str = "default") -> None:
    """
    Delete a pod by name.
    """
    v1 = _connect()
    try:
        v1.delete_namespaced_pod(name=name, namespace=namespace)
    except ApiException as e:
        # ignore "not found" to keep UX smooth
        if e.status != 404:
            raise


def _age_seconds(ts) -> int:
    try:
        return int(time.time() - ts.timestamp())
    except Exception:
        return 0
