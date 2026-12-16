"""Расчет показателей вариабельности сердечного ритма (ВСР).

интерпретация физиологического состояния.
"""


from typing import Any

import nolds
import numpy as np

from hrv.pipeline.source.config import HRVConfig


class HRVAnalyser:
    """Расчет и интерпретация показателей вариабельности сердечного ритма."""

    BANDS = HRVConfig.bands
    HIST_BINS = HRVConfig.hist_bins
    MO = HRVConfig.m0

    SDNN = HRVConfig.sdnn_lh
    INN = HRVConfig.inn_lh

    def calculate_time_domain(self, data: list) -> dict:
        """Calculate time-domain HRV metrics."""
        y = np.asarray(data)
        mean = np.mean(y)
        sdnn = np.std(y, ddof=1)
        rmssd = np.sqrt(np.mean(np.diff(y) ** 2))
        cv = sdnn / mean * 100
        return {
            "mean": mean,
            "sdnn": sdnn,
            "rmssd": rmssd,
            "cv": cv,
        }

    def calculate_geometric(self, data: list) -> dict:
        """Расчет геометрических показатели HRV."""
        y = np.asarray(data)
        counts, _ = np.histogram(y,bins=HRVConfig.hist_bins)
        am0 = np.max(counts) / len(y) * 100
        mx_dmn = np.count_nonzero(counts) * 50
        stress_index = am0 / (2 * self.MO * mx_dmn) * (10**6)
        return {
            "am0": am0,
            "m0": self.MO,
            "mx_dmn": mx_dmn,
            "stress_index": stress_index,
        }

    def band_power(self,power:np.ndarray, frequency:np.ndarray, band:tuple[float, float])->Any:
        """Calculate spectral power within a given frequency band."""
        return np.sum(power[(frequency >= band[0]) & (frequency < band[1])])


    def calculate_spectral(self, data: list) -> Any:
        """Calculate spectral HRV metrics."""
        y = np.asarray(data)
        f_data = np.fft.fft((y - y.mean()) / y.max())
        frequency = np.fft.fftfreq(len(y))
        power = np.abs(f_data) ** 2
        spectral = {
        name: self.band_power(power, frequency, band) for name, band in self.BANDS.items()}
        hf = spectral["hf"]
        lf = spectral["lf"]
        vlf = spectral["vlf"]
        ulf = spectral["ulf"]

        total = hf + lf + vlf + ulf
        x = y - y.mean()
        acf = np.correlate(x, x, mode="full")[x.size - 1 :] / np.sum(x**2)
        return {
            "hf": hf / total,
            "lf": lf / total,
            "vlf": vlf / total,
            "ulf": ulf / total,
            "lf_hf": lf / hf,
            "centralization": (vlf + lf) / hf,
            "subcortical_activation": lf / vlf,
            "acf": acf,
            "acf_lag_1": acf[1],
        }

    def calculate_nonlinear(self, data: list) -> dict:
        """Calculate nonlinear HRV metrics."""
        y = np.asarray(data)
        return {
            "hurst": nolds.hurst_rs(y),
            "dfa": nolds.dfa(y),
        }

    def sdnn_state(self, sdnn: float) -> str:
        """Interpret physiological state based on SDNN."""
        if sdnn < self.SDNN[0]:
            return "сниженная вариабельность"
        if sdnn > self.SDNN[1]:
            return "повышенная вариабельность"
        return "нормальная вариабельность"

    def stress_state(self,stress_index:float)->str:
        """Interpret physiological state based on stress index."""
        if stress_index > self.INN[1]:
            return ", напряжение"
        if stress_index < self.INN[0]:
            return ", расслабление"
        return ""

    def analyse(self, data: list) -> dict:
        """Perform comprehensive HRV analysis and return metrics."""
        metrics = {}
        metrics.update(self.calculate_time_domain(data))
        metrics.update(self.calculate_geometric(data))
        metrics.update(self.calculate_spectral(data))
        metrics.update(self.calculate_nonlinear(data))
        metrics["state"] = (
        self.sdnn_state(metrics["sdnn"])
        + self.stress_state(metrics["stress_index"])
    )

        return metrics
