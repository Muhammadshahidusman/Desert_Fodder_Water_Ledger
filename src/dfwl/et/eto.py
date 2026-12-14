"""FAO-56 Penman-Monteith daily grass reference ET (Allen et al., 1998).

Used outside the US, where gridMET is unavailable, with ERA5-Land daily inputs.
All arrays are numpy and broadcast together.
"""

from __future__ import annotations

import numpy as np


def sat_vapour_pressure(t_c: np.ndarray) -> np.ndarray:
    """kPa, FAO-56 eq. 11."""
    return 0.6108 * np.exp(17.27 * t_c / (t_c + 237.3))


def wind_2m(u_z: np.ndarray, z_m: float = 10.0) -> np.ndarray:
    """Convert wind speed at height z to 2 m, FAO-56 eq. 47."""
    return u_z * 4.87 / np.log(67.8 * z_m - 5.42)


def eto_fao56(
    tmax_c: np.ndarray,
    tmin_c: np.ndarray,
    tdew_c: np.ndarray,
    rn_mj: np.ndarray,
    u2_ms: np.ndarray,
    elevation_m: np.ndarray | float,
    g_mj: np.ndarray | float = 0.0,
) -> np.ndarray:
    """Daily ETo in mm/day.

    rn_mj: net radiation at the surface, MJ m-2 day-1 (ERA5-Land: net shortwave +
    net longwave, converted from J m-2). G is ~0 at daily step.
    """
    tmean = (tmax_c + tmin_c) / 2.0
    es = (sat_vapour_pressure(tmax_c) + sat_vapour_pressure(tmin_c)) / 2.0
    ea = sat_vapour_pressure(tdew_c)
    delta = 4098 * sat_vapour_pressure(tmean) / (tmean + 237.3) ** 2
    p_kpa = 101.3 * ((293.0 - 0.0065 * np.asarray(elevation_m)) / 293.0) ** 5.26
    gamma = 0.000665 * p_kpa
    num = 0.408 * delta * (rn_mj - g_mj) + gamma * (900.0 / (tmean + 273.0)) * u2_ms * (es - ea)
    den = delta + gamma * (1.0 + 0.34 * u2_ms)
    return np.maximum(num / den, 0.0)
