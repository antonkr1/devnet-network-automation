"""Inventaire Nornir : initialisation et modification de inventory/hosts.yaml."""
import os

import yaml
from nornir import InitNornir

from devnet.paths import HOSTS_FILE, INVENTORY_DIR


def init_nornir(hosts_file=HOSTS_FILE, num_workers=20):
    nr = InitNornir(
        runner={"plugin": "threaded", "options": {"num_workers": num_workers}},
        inventory={
            "plugin": "SimpleInventory",
            "options": {
                "host_file": str(hosts_file),
                "group_file": str(INVENTORY_DIR / "groups.yaml"),
                "defaults_file": str(INVENTORY_DIR / "defaults.yaml"),
            },
        },
        logging={"enabled": False},
    )
    # Identifiants surchargeables sans toucher aux fichiers
    if os.environ.get("NET_USERNAME"):
        nr.inventory.defaults.username = os.environ["NET_USERNAME"]
    if os.environ.get("NET_PASSWORD"):
        nr.inventory.defaults.password = os.environ["NET_PASSWORD"]
    return nr


def select(nr, host=None, site=None):
    """Filtre l'inventaire par nom d'hôte et/ou par site."""
    if host:
        nr = nr.filter(name=host)
    if site:
        nr = nr.filter(site=site)
    return nr


def load_hosts(hosts_file=HOSTS_FILE):
    with open(hosts_file) as f:
        return yaml.safe_load(f) or {}


def save_hosts(hosts, hosts_file=HOSTS_FILE):
    with open(hosts_file, "w") as f:
        yaml.safe_dump(hosts, f, sort_keys=False)


def add_host(item, hosts_file=HOSTS_FILE):
    hosts = load_hosts(hosts_file)
    name = item["data"]["device_name"]
    hosts[name] = item
    save_hosts(hosts, hosts_file)
    return item


def delete_host(name, hosts_file=HOSTS_FILE):
    hosts = load_hosts(hosts_file)
    del hosts[name]
    save_hosts(hosts, hosts_file)
