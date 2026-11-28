"""Génération des configurations Cisco : data/<équipement>.json|yaml -> config/<équipement>.conf."""
import json
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader

from devnet.paths import CONFIG_DIR, DATA_DIR, TEMPLATES_DIR

TEMPLATE_BY_ROLE = {"router": "router.j2", "switch": "switch.j2"}

_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    trim_blocks=True,
    lstrip_blocks=True,
)


def load_data(path):
    """Charge un fichier de variables JSON ou YAML."""
    path = Path(path)
    with path.open() as f:
        if path.suffix in (".yaml", ".yml"):
            return yaml.safe_load(f)
        return json.load(f)


def data_files(data_dir=DATA_DIR):
    """{nom d'équipement: chemin du fichier de données}"""
    files = sorted(p for p in Path(data_dir).iterdir() if p.suffix in (".json", ".yaml", ".yml"))
    return {p.stem: p for p in files}


def render(data):
    """Rend la configuration d'un équipement selon son rôle (router / switch)."""
    role = data.get("role")
    if role not in TEMPLATE_BY_ROLE:
        raise ValueError(f"Rôle inconnu : {role!r} (attendu : {', '.join(TEMPLATE_BY_ROLE)})")
    return _env.get_template(TEMPLATE_BY_ROLE[role]).render(data)


def render_device(name, data_dir=DATA_DIR):
    files = data_files(data_dir)
    if name not in files:
        raise FileNotFoundError(f"Pas de fichier de données pour {name} dans {data_dir}")
    return render(load_data(files[name]))


def generate(names=None, data_dir=DATA_DIR, config_dir=CONFIG_DIR):
    """Génère config/<nom>.conf pour les équipements demandés (tous par défaut)."""
    config_dir = Path(config_dir)
    config_dir.mkdir(parents=True, exist_ok=True)
    files = data_files(data_dir)
    names = names or list(files)
    written = []
    for name in names:
        output = config_dir / f"{name}.conf"
        output.write_text(render_device(name, data_dir))
        written.append(output)
    return written
