"""Emplacements des dossiers du projet (indépendants du dossier courant)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TEMPLATES_DIR = ROOT / "templates"
CONFIG_DIR = ROOT / "config"
INVENTORY_DIR = ROOT / "inventory"
HOSTS_FILE = INVENTORY_DIR / "hosts.yaml"
