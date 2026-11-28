// HTML
const V = {
  count: (n) => `${n} hosts`,
  listItem: (d) => `<div class="row" data-name="${esc(d.name)}"><span class="mark"></span><span>${esc(d.name)}</span><span class="ip">${esc(d.hostname)}</span><span class="type">${d.data?.device_type === "router" ? "rtr" : "sw"}</span></div>`,
  detail: (d, tags) => `
    <div class="title">${esc(d.name)}</div>
    <div class="meta">mgmt <i>${esc(d.hostname)}</i> · ${tags.map(esc).join(" · ")}</div>
    <div class="tabs">${TABS.map((t) => `<button data-tab="${t.id}" class="${t.live ? "live" : ""}">${t.short}</button>`).join("")}</div>
    <div id="tab"></div>`,
  pre: (txt) => `<pre>${esc(txt).replace(/^(!.*)$/gm, '<span class="c">$1</span>')}</pre>`,
  table: (h, rows) => {
    if (!rows.length) return '<span class="dim">(vide)</span>';
    const headers = h.map((x) => '<th>' + esc(x) + '</th>').join("");
    const body = rows.map((r) => '<tr>' + r.map((c) => '<td>' + esc(c) + '</td>').join("") + '</tr>').join("");
    return '<table><tr>' + headers + '</tr>' + body + '</table>';
  },
  loading: () => `<span class="dim">connexion…</span>`,
  error: (m) => `<div class="err">${esc(m)}</div>`,
};

// Call API
const TABS = [
  { id: "generated", label: "Config générée", short: "config", live: false },
  { id: "facts", label: "Facts", short: "facts", live: true },
  { id: "interfaces", label: "Interfaces", short: "interfaces", live: true },
  { id: "ip", label: "Adresses IP", short: "ip", live: true },
  { id: "config", label: "Config en cours", short: "running", live: true },
];
let current = null;
const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(path) {
  const res = await fetch(path);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || body.message || body.description || `Erreur ${res.status}`);
  return body;
}

async function loadDevices() {
  const site = $("#site").value;
  const { devices, total_count } = await api("/devices" + (site ? `?site=${site}` : ""));
  $("#count").textContent = V.count(total_count);
  $("#devices").innerHTML = devices.map((d, i) => V.listItem(d, d.name === current, i)).join("");
}

function tagsOf(device) {
  const d = device.data || {};
  return [d.site, d.device_type, d.device_model, d.locality, d.building && `bâtiment ${d.building}`]
    .filter((t, i, all) => t && all.indexOf(t) === i);
}

function showDevice(device) {
  current = device.name;
  document.querySelectorAll("[data-name]").forEach((el) => el.classList.toggle("active", el.dataset.name === current));
  $("#detail").innerHTML = V.detail(device, tagsOf(device));
  showTab("generated");
}

async function showTab(tab) {
  document.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  const out = $("#tab"), name = current;
  out.innerHTML = V.loading();
  try {
    let html;
    if (tab === "generated") html = V.pre((await api(`/devices/${name}/generated`)).config);
    else if (tab === "facts") {
      const { facts } = await api(`/devices/${name}/facts`);
      html = V.table(["Champ", "Valeur"], Object.entries(facts).map(([k, v]) => [k, Array.isArray(v) ? v.join(", ") : v]));
    } else if (tab === "interfaces") {
      const { interfaces } = await api(`/devices/${name}/interfaces`);
      html = V.table(["Interface", "Admin", "Lien", "MAC", "Description"],
        interfaces.map((i) => [i.name, i.is_enabled ? "up" : "down", i.is_up ? "up" : "down", i.mac_address, i.description]));
    } else if (tab === "ip") {
      const { interfaces_ip } = await api(`/devices/${name}/interfaces/ip`);
      html = V.table(["Interface", "Adresse", "Préfixe"], interfaces_ip.map((i) => [i.name, i.ip, "/" + i.prefix_length]));
    } else if (tab === "config") html = V.pre((await api(`/devices/${name}/config`)).config.running);
    if (current === name) out.innerHTML = html;
  } catch (e) {
    if (current === name) out.innerHTML = V.error(e.message);
  }
}

$("#site").addEventListener("change", loadDevices);
$("#devices").addEventListener("click", async (e) => {
  const el = e.target.closest("[data-name]");
  if (el) showDevice((await api(`/devices/${el.dataset.name}`)).device);
});
$("#detail").addEventListener("click", (e) => {
  const b = e.target.closest("[data-tab]");
  if (b) showTab(b.dataset.tab);
});
loadDevices().catch((e) => { $("#devices").innerHTML = V.error(e.message); });
