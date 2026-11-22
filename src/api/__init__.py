"""Backend REST API server package for AutoML Orchestrator and Web Dashboard."""

from src.api.server import AutoMLApiHandler, run_server

__all__ = ["AutoMLApiHandler", "run_server"]
