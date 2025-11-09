"""
gui/main_window.py
PyQt main window that ties together Kubernetes control + Prometheus metrics.
"""

import functools
from typing import Optional

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QLineEdit, QMessageBox, QTabWidget
)

# optional: embed grafana if available
try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView
    HAS_WEB = True
except Exception:
    HAS_WEB = False

from kube_helper import list_pods, create_pod, delete_pod
from prometheus_helper import cluster_averages, pod_cpu_mcores, pod_mem_mb
from .graphs import DualTimeSeries


class CloudVisualizer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dynamic Cloud Resource Visualizer")
        self.resize(1100, 650)

        root = QVBoxLayout(self)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)

        # -------- Overview tab --------
        self.overview = QWidget()
        ov = QVBoxLayout(self.overview)

        ctl = QHBoxLayout()
        self.name_inp = QLineEdit()
        self.name_inp.setPlaceholderText("optional pod name (leave empty to auto-generate)")
        self.btn_add = QPushButton("Add Pod")
        self.btn_del = QPushButton("Delete Selected Pod")
        self.btn_refresh = QPushButton("Refresh")
        ctl.addWidget(self.name_inp)
        ctl.addWidget(self.btn_add)
        ctl.addWidget(self.btn_del)
        ctl.addWidget(self.btn_refresh)
        ov.addLayout(ctl)

        self.status = QLabel("status: —")
        ov.addWidget(self.status)

        self.pod_list = QListWidget()
        ov.addWidget(self.pod_list)

        self.metrics_panel = DualTimeSeries()
        ov.addWidget(self.metrics_panel.widget())

        self.tabs.addTab(self.overview, "Overview")

        # -------- Grafana tab (optional) --------
        if HAS_WEB:
            self.grafana = QWidget()
            gv = QVBoxLayout(self.grafana)
            info = QLabel("Grafana (requires port-forward at http://localhost:3000)")
            gv.addWidget(info)
            self.web = QWebEngineView()
            # You can change the URL if you prefer a specific dashboard
            self.web.setUrl("http://localhost:3000")
            gv.addWidget(self.web)
            self.tabs.addTab(self.grafana, "Grafana")

        # -------- wiring --------
        self.btn_add.clicked.connect(self._on_add)
        self.btn_del.clicked.connect(self._on_delete)
        self.btn_refresh.clicked.connect(self.refresh_pods)

        # periodic refresh timers
        self.refresh_pods()
        self.metric_timer = QTimer(self)
        self.metric_timer.timeout.connect(self._refresh_metrics)
        self.metric_timer.start(4000)  # every 4s

        self.pods_timer = QTimer(self)
        self.pods_timer.timeout.connect(self.refresh_pods)
        self.pods_timer.start(7000)  # every 7s

    # ---------------- actions ----------------

    def refresh_pods(self):
        try:
            pods = list_pods()
        except Exception as e:
            self._warn(f"Cannot list pods:\n{e}")
            return

        self.pod_list.clear()
        for p in pods:
            text = f"{p['name']}   · {p['phase']}   · node={p['node']}"
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, p['name'])
            self.pod_list.addItem(item)
        self.status.setText(f"status: {len(pods)} pods")

    def _on_add(self):
        name: Optional[str] = self.name_inp.text().strip() or None
        try:
            pod_name = create_pod(name=name)
            self._info(f"Created pod: {pod_name}")
            self.refresh_pods()
        except Exception as e:
            self._warn(f"Create failed:\n{e}")

    def _on_delete(self):
        item = self.pod_list.currentItem()
        if not item:
            self._info("Select a pod to delete.")
            return
        name = item.data(Qt.UserRole)
        try:
            delete_pod(name)
            self._info(f"Deleted pod: {name}")
            self.refresh_pods()
        except Exception as e:
            self._warn(f"Delete failed:\n{e}")

    def _refresh_metrics(self):
        try:
            avg_cpu, avg_mem = cluster_averages()
            self.metrics_panel.add_point(avg_cpu, avg_mem)
            # Optional: you can also color/highlight top pods using per-pod maps:
            # cpu_map = pod_cpu_mcores(); mem_map = pod_mem_mb()
            self.status.setText(
                f"status: avg CPU {avg_cpu:.1f} mCores · avg Mem {avg_mem:.1f} MB"
            )
        except Exception as e:
            # don't spam popups; just print
            print("[metrics] refresh error:", e)

    # ---------------- helpers ----------------
    def _warn(self, msg: str):
        QMessageBox.warning(self, "Warning", msg)

    def _info(self, msg: str):
        QMessageBox.information(self, "Info", msg)
