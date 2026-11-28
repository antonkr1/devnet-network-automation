"""Ligne de commande : python -m devnet <commande> ...

Exemples :
    python -m devnet generate
    python -m devnet inventory --site lyon
    python -m devnet show "show vrrp" --site lyon
    python -m devnet get get_facts --host R1-CPE-BAT-A
    python -m devnet deploy --site lyon --dry-run
    python -m devnet api
"""
import argparse


def _target(parser):
    parser.add_argument("--host", help="un seul équipement (nom de l'inventaire)")
    parser.add_argument("--site", help="un site de l'inventaire (lyon, multisite)")


def _nornir(args):
    from devnet.inventory import init_nornir, select

    nr = select(init_nornir(), host=args.host, site=args.site)
    if not nr.inventory.hosts:
        raise SystemExit("Aucun équipement ne correspond au filtre.")
    return nr


def cmd_generate(args):
    from devnet.generate import generate

    for path in generate(args.devices or None):
        print(f"généré : config/{path.name}")


def cmd_inventory(args):
    for name, host in _nornir(args).inventory.hosts.items():
        print(f"{name:<16} {host.hostname:<16} {host.data.get('site', ''):<10} {host.data.get('device_type', '')}")


def cmd_show(args):
    from nornir_utils.plugins.functions import print_result
    from devnet.tasks import send_command

    print_result(send_command(_nornir(args), args.command))


def cmd_get(args):
    from nornir_utils.plugins.functions import print_result
    from devnet.tasks import get

    print_result(get(_nornir(args), *args.getters))


def cmd_deploy(args):
    from nornir_utils.plugins.functions import print_result
    from devnet.tasks import deploy

    print_result(deploy(_nornir(args), dry_run=args.dry_run))


def cmd_api(args):
    from devnet.api import create_app

    create_app().run(host=args.bind, port=args.port, debug=args.debug)


def build_parser():
    parser = argparse.ArgumentParser(prog="python -m devnet", description="Automatisation du lab réseau Cisco")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("generate", help="génère config/*.conf à partir de data/ et templates/")
    p.add_argument("devices", nargs="*", help="équipements à générer (tous par défaut)")
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("inventory", help="liste les équipements de l'inventaire")
    _target(p)
    p.set_defaults(func=cmd_inventory)

    p = sub.add_parser("show", help="exécute une commande show (Netmiko)")
    p.add_argument("command", help='ex : "show ip interface brief"')
    _target(p)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("get", help="exécute des getters NAPALM")
    p.add_argument("getters", nargs="+", help="ex : get_facts get_interfaces get_arp_table")
    _target(p)
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("deploy", help="pousse config/<hôte>.conf et sauvegarde")
    p.add_argument("--dry-run", action="store_true", help="affiche la config sans l'envoyer")
    _target(p)
    p.set_defaults(func=cmd_deploy)

    p = sub.add_parser("api", help="lance l'API REST (Flask)")
    p.add_argument("--bind", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5000)
    p.add_argument("--debug", action="store_true")
    p.set_defaults(func=cmd_api)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)
