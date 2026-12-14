# One-time setup on Windows (PowerShell). Run from the project root.
# 1. Install uv if missing:  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv python install 3.11
uv sync --all-extras --group dev
Copy-Item .env.example .env -ErrorAction SilentlyContinue
Write-Host "Edit .env and set EE_PROJECT, then run:"
Write-Host "  uv run earthengine authenticate"
Write-Host "  uv run dfwl check-auth"
Write-Host "  uv run dfwl check-assets"
uv run python -m ipykernel install --user --name dfwl --display-name "Python (dfwl)"
