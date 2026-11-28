"""Actions sur les équipements via Nornir (Netmiko + NAPALM)."""
from nornir.core.task import Result, Task
from nornir_napalm.plugins.tasks import napalm_get
from nornir_netmiko.tasks import netmiko_save_config, netmiko_send_command, netmiko_send_config

from devnet.paths import CONFIG_DIR


def send_command(nr, command):
    """Exécute une commande show (Netmiko). Ex : 'show ip interface brief'."""
    return nr.run(task=netmiko_send_command, command_string=command)


def get(nr, *getters):
    """Exécute un ou plusieurs getters NAPALM. Ex : 'get_facts', 'get_arp_table'."""
    return nr.run(task=napalm_get, getters=list(getters))


def _deploy(task: Task, dry_run: bool) -> Result:
    config_file = CONFIG_DIR / f"{task.host.name}.conf"
    if not config_file.exists():
        return Result(host=task.host, failed=True,
                      result=f"{config_file.name} absent : lancer d'abord 'generate'")
    if dry_run:
        return Result(host=task.host, result=config_file.read_text())
    task.run(task=netmiko_send_config, config_file=str(config_file))
    task.run(task=netmiko_save_config)
    return Result(host=task.host, changed=True, result=f"{config_file.name} déployé et sauvegardé")


def deploy(nr, dry_run=False):
    """Pousse config/<hôte>.conf sur chaque hôte puis fait un 'write memory'."""
    return nr.run(task=_deploy, dry_run=dry_run)

