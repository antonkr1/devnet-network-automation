# DevNet – Automatisation d'un lab réseau Cisco

Projet réalisé dans le cadre du module **DevNet** (4ICS, CPE Lyon) par **Anton Kremer**.

Il permet de **générer**, **déployer** et **interroger** la configuration d'équipements Cisco (routeurs C7200, switchs C3725) avec Python, et de les exposer via une **API REST**.

- **Jinja2** : les configurations sont générées à partir de fichiers de données et de templates
- **Netmiko / NAPALM** : connexion SSH aux équipements, commandes, getters
- **Nornir** : exécution en parallèle sur tout ou partie de l'inventaire
- **Flask** : API REST et petite interface web pour consulter les équipements

![Interface web](docs/screenshot.png)

## Structure

```
.
├── inventory/        # inventaire Nornir (hosts, groups, defaults)
├── data/             # variables de chaque équipement : <équipement>.json
├── templates/        # templates Jinja2 : router.j2, switch.j2
├── config/           # configurations générées : <équipement>.conf
├── backups/          # sauvegardes de configurations récupérées pendant les TP
├── devnet/          # code Python
│   ├── cli.py        #   ligne de commande (python -m devnet ...)
│   ├── generate.py   #   génération des configurations
│   ├── inventory.py  #   chargement / modification de l'inventaire
│   ├── tasks.py      #   actions sur les équipements (show, get, deploy)
│   ├── api.py        #   API REST Flask
│   └── static/       #   interface web : index.html, style.css, app.js
└── docs/             # comptes rendus de TP (PDF)
```

Un équipement porte **le même nom** partout : `inventory/hosts.yaml`, `data/<nom>.json` et `config/<nom>.conf`.

## Topologies

L'inventaire contient deux sites, montés sur le même lab (certaines IP de management se recouvrent, on travaille donc sur un site à la fois avec `--site`).

**`lyon`** : deux bâtiments, chacun avec deux routeurs en redondance VRRP et un switch-routeur. VLAN 10 = `teacher`, VLAN 20 = `student`.

| Équipement | IP de management | Rôle |
|---|---|---|
| R1-CPE-BAT-A | 172.16.100.125 | VRRP backup (prio 100) |
| R2-CPE-BAT-A | 172.16.100.126 | VRRP master (prio 110, preempt) |
| ESW1-CPE-BAT-A | 172.16.100.123 | switch |
| R1-CPE-BAT-B | 172.16.100.189 | VRRP backup |
| R2-CPE-BAT-B | 172.16.100.190 | VRRP master |
| ESW1-CPE-BAT-B | 172.16.100.187 | switch |

**`multisite`** : trois routeurs reliés en OSPF (aire 0) et deux sites avec VLAN 10/20.

| Équipement | IP de management | Rôle |
|---|---|---|
| R01 | 172.16.100.126 | OSPF, router-id 1.1.1.1, loopbacks 1 à 4 |
| R02 / ESW2 | 172.16.100.190 / .189 | Marseille, OSPF 2.2.2.2 |
| R03 / ESW3 | 172.16.100.254 / .253 | Paris, OSPF 3.3.3.3 |

## Installation

Python 3.8 ou plus récent.

```bash
pipenv install
pipenv shell
```

## Utilisation

Toutes les commandes se lancent depuis la racine du projet.

```bash
# Générer config/*.conf (sans lab)
python -m devnet generate
python -m devnet generate R2-CPE-BAT-A      # un seul équipement

# Inventaire
python -m devnet inventory --site lyon

# Commandes show (Netmiko) et getters NAPALM
python -m devnet show "show ip interface brief" --site lyon
python -m devnet show "show vrrp" --host R2-CPE-BAT-A
python -m devnet get get_facts get_arp_table --host R1-CPE-BAT-A

# Déploiement des configurations générées
python -m devnet deploy --site lyon --dry-run   # affiche ce qui serait envoyé
python -m devnet deploy --site lyon

# Interface web + API REST
python -m devnet api --debug                     # http://127.0.0.1:5000
```

Les identifiants `cisco` / `cisco` de `inventory/defaults.yaml` sont ceux du lab de cours (réseau privé). Ils peuvent être surchargés avec les variables d'environnement `NET_USERNAME` et `NET_PASSWORD`.

## Ajouter un équipement

1. L'ajouter dans `inventory/hosts.yaml` (ou via `POST /devices`)
2. Créer `data/<nom>.json` avec `"role": "router"` ou `"role": "switch"`
3. `python -m devnet generate <nom>` puis `python -m devnet deploy --host <nom>`

Format des données d'un routeur :

```json
{
  "hostname": "R02",
  "role": "router",
  "interfaces": [
    {"name": "g0/0"},
    {"name": "g0/0.10", "vlan_id": "10", "ip": "172.16.30.254", "mask": "255.255.255.0",
     "description": "Gateway vlan 10",
     "vrrp": {"group": "10", "ip": "172.16.30.252", "priority": "110", "preempt": true}}
  ],
  "ospf": {"process_id": 1, "router_id": "2.2.2.2",
           "networks": [{"network": "172.16.30.0 0.0.0.255", "area": "0"}]}
}
```

Une interface sans `vlan_id` est une interface physique ou une loopback (`no shutdown`). `vrrp`, `description`, `hostname` et `ospf` sont facultatifs.

Format des données d'un switch :

```json
{
  "role": "switch",
  "vlans": [{"id": "10", "name": "teacher"}],
  "interfaces": [
    {"name": "fa1/1", "mode": "access", "vlan": "10", "description": "port teacher"},
    {"name": "fa1/14", "mode": "trunk", "allowed_vlans": "all"}
  ]
}
```

Les fichiers de données peuvent aussi être écrits en YAML (`data/<nom>.yaml`).

## Interface web

`python -m devnet api` puis ouvrir http://127.0.0.1:5000.

La page liste les équipements (filtrables par site) et affiche pour chacun :

- la **config générée** à partir de `data/` et `templates/`, disponible même sans le lab ;
- en direct sur l'équipement : **facts**, **interfaces**, **adresses IP** et **config en cours**.

## API REST

| Méthode | Route | Description |
|---|---|---|
| GET | `/` | Interface web |
| GET | `/Welcome` | Informations sur l'API |
| GET | `/devices?site=lyon` | Liste des équipements (filtre `site` facultatif) |
| POST | `/devices` | Ajoute un équipement à l'inventaire |
| GET | `/devices/<nom>` | Détail d'un équipement |
| DELETE | `/devices/<nom>` | Supprime un équipement de l'inventaire |
| GET | `/devices/<nom>/interfaces` | Interfaces (`get_interfaces`) |
| GET | `/devices/<nom>/interfaces/ip` | Adresses IPv4 (`get_interfaces_ip`) |
| GET | `/devices/<nom>/generated` | Config générée (sans connexion à l'équipement) |
| GET | `/devices/<nom>/facts` | Informations générales (`get_facts`) |
| GET | `/devices/<nom>/config` | Configuration (`get_config`) |

```bash
curl -X POST http://127.0.0.1:5000/devices -H "Content-Type: application/json" -d '{
  "hostname": "172.16.100.130",
  "groups": ["ios"],
  "data": {"device_name": "R3-CPE-BAT-A", "site": "lyon", "device_type": "router"}
}'
```

Codes d'erreur : `400` corps invalide, `404` équipement inconnu, `502` équipement injoignable ou erreur NAPALM.

