"""Earth Engine authentication.

Interactive (laptop):  uv run earthengine authenticate   (once), then init_ee().
Headless (CI/server):  set EE_SERVICE_ACCOUNT and EE_PRIVATE_KEY_FILE in .env.
"""

from __future__ import annotations

import os

import ee
from dotenv import load_dotenv

from dfwl.config import ROOT

_INITIALISED = False


def init_ee(project: str | None = None, *, force: bool = False) -> str:
    """Initialise Earth Engine once per process and return the project id used."""
    global _INITIALISED
    load_dotenv(ROOT / ".env")
    project = project or os.getenv("EE_PROJECT")
    if not project:
        raise RuntimeError(
            "EE_PROJECT is not set. Copy .env.example to .env and add your Cloud project id."
        )
    if _INITIALISED and not force:
        return project

    sa = os.getenv("EE_SERVICE_ACCOUNT")
    key = os.getenv("EE_PRIVATE_KEY_FILE")
    if sa and key:
        credentials = ee.ServiceAccountCredentials(sa, key)
        ee.Initialize(credentials=credentials, project=project)
    else:
        ee.Initialize(project=project)
    # Fail instead of hanging on a dropped connection (milliseconds)
    ee.data.setDeadline(int(os.getenv("EE_DEADLINE_MS", "300000")))
    _INITIALISED = True
    return project
