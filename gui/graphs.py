"""
gui/graphs.py
Small wrapper for a dual-timeseries live plot using pyqtgraph.
"""

import time
import pyqtgraph as pg


class DualTimeSeries:
    """
    Maintains two live time-series curves (e.g., CPU and Memory).
    """

    def __init__(self, title: str = "Live Metrics (Avg CPU & Mem)"):
        self.plot = pg.PlotWidget(title=title)
        self.plot.showGrid(x=True, y=True)
        self.plot.addLegend()

        # X is wall time; we won't format axis for simplicity
        self._x = []
        self._y1 = []  # CPU
        self._y2 = []  # Mem

        self.cpu_curve = self.plot.plot(name="CPU (mCores)")
        self.mem_curve = self.plot.plot(name="Memory (MB)")

    def widget(self):
        return self.plot

    def add_point(self, cpu_mcores: float, mem_mb: float, keep_last: int = 60):
        t = time.time()
        self._x.append(t)
        self._y1.append(cpu_mcores)
        self._y2.append(mem_mb)

        # keep only the most recent N points
        self._x = self._x[-keep_last:]
        self._y1 = self._y1[-keep_last:]
        self._y2 = self._y2[-keep_last:]

        self.cpu_curve.setData(self._x, self._y1)
        self.mem_curve.setData(self._x, self._y2)
