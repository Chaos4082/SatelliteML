"""Configuration for the shared SatelliteML JupyterLab server."""

from pathlib import Path

secret_file = Path("/run/secrets/jupyter_token")
token = secret_file.read_text(encoding="utf-8").strip()

if len(token) < 32:
    raise RuntimeError("Jupyter authentication token is missing or too short.")

# get_config() is defined by JupyterLab when this file is used.  Don't attempt to "fix" this
# undefined function.
c = get_config()  # pyright: ignore[reportUndefinedVariable] # noqa: F821

c.IdentityProvider.token = token

c.ServerApp.ip = "0.0.0.0"
c.ServerApp.port = 8888
c.ServerApp.open_browser = False
c.ServerApp.root_dir = "/lab/workspaces"

# Initially accept only local/SSH-forwarded browser access.
# Review this setting during VPN deployment.
c.ServerApp.allow_remote_access = False

c.ServerApp.terminals_enabled = True
c.ServerApp.log_level = "WARN"
