"""API REST de gestion des équipements (ancien projet fastprod_backend).

Lancement : python -m devnet api   (interface web sur http://127.0.0.1:5000)
"""
import json

from flask import Flask, abort, jsonify, make_response, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from devnet import inventory as inv
from devnet.generate import render_device
from devnet.paths import HOSTS_FILE
from devnet.tasks import get


def _error(status, message, **extra):
    abort(make_response(jsonify(message=message, **extra), status))


def create_app(hosts_file=HOSTS_FILE):
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    CORS(app)

    def reload_inventory():
        app.config["nr"] = inv.init_nornir(hosts_file)

    reload_inventory()

    def find_host(name):
        host = app.config["nr"].inventory.hosts.get(name)
        if not host:
            _error(404, "device not found")
        return host

    def run_getter(name, getter):
        find_host(name)
        result = get(app.config["nr"].filter(name=name), getter)[name]
        if result.failed:
            _error(502, f"Impossible d'exécuter {getter} sur {name}", error=str(result.exception))
        return result[0].result[getter]

    @app.errorhandler(HTTPException)
    def handle_exception(e):
        """Renvoie les erreurs HTTP en JSON plutôt qu'en HTML."""
        response = e.get_response()
        response.data = json.dumps({"code": e.code, "name": e.name, "description": e.description})
        response.content_type = "application/json"
        return response

    @app.route("/")
    def index():
        """Interface web."""
        return app.send_static_file("index.html")

    @app.route("/Welcome")
    def welcome():
        return jsonify(env="DEV", name="devnet", version="1.0")

    @app.route("/devices", methods=["GET", "POST"])
    def devices():
        if request.method == "POST":
            item = request.get_json(silent=True)
            if not item or not (item.get("data") or {}).get("device_name"):
                _error(400, "Le champ data.device_name est obligatoire")
            inv.add_host(item, hosts_file)
            reload_inventory()
            return jsonify(device=item), 201

        site = request.args.get("site")
        nr = inv.select(app.config["nr"], site=site)
        hosts = [h.dict() for h in nr.inventory.hosts.values()]
        return jsonify(devices=hosts, total_count=len(hosts))

    @app.route("/devices/<name>", methods=["GET", "DELETE"])
    def device(name):
        host = find_host(name)
        if request.method == "DELETE":
            inv.delete_host(name, hosts_file)
            reload_inventory()
            return jsonify(message="Device deleted")
        return jsonify(device=host.dict())

    @app.route("/devices/<name>/interfaces")
    def interfaces(name):
        data = run_getter(name, "get_interfaces")
        return jsonify(interfaces=[dict(name=k, **v) for k, v in data.items()])

    @app.route("/devices/<name>/interfaces/ip")
    def interfaces_ip(name):
        data = run_getter(name, "get_interfaces_ip")
        ips = [
            dict(name=itf, ip=ip, prefix_length=details.get("prefix_length"))
            for itf, families in data.items()
            for ip, details in families.get("ipv4", {}).items()
        ]
        return jsonify(interfaces_ip=ips)

    @app.route("/devices/<name>/facts")
    def facts(name):
        return jsonify(facts=run_getter(name, "get_facts"))

    @app.route("/devices/<name>/generated")
    def generated(name):
        """Configuration générée depuis data/ et templates/ (sans connexion à l'équipement)."""
        find_host(name)
        try:
            return jsonify(config=render_device(name))
        except FileNotFoundError as e:
            _error(404, str(e))

    @app.route("/devices/<name>/config")
    def config(name):
        return jsonify(config=run_getter(name, "get_config"))

    return app
