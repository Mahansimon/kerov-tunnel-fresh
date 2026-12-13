# Kerov Tunnel v5.0.3

Multi-core tunnel manager & smart benchmark CLI for Ubuntu 22.04+ (amd64 / arm64).

See [راهنمای نصب و امکانات Overal-Tun](docs/Release-5.0.3-FA.md) for the installation and pairing steps.

Use the same Kerov release on both hosts. The base ZIP includes the existing cores and Overal-Tun FRP for Linux amd64 and arm64. Run
`sudo bash make-offline-bundle.sh` on a matching online Ubuntu host to collect dependencies.
A prepared bundle is specific to the Ubuntu release and architecture. Verify its SHA256 on transfer.
The CLI and web panel can exchange protected `kerov-sealed://` tunnel links. Use a separate
channel for the passphrase. Existing plain links and local configuration remain sensitive.
For the CLI, install `python3-cryptography` for this feature. Menu 09 → 4 upgrades legacy
password recovery files when read. Reset the password if recovery is unavailable.
Run `python3 -m unittest discover -s tests -v` with Python 3.10+, rich, PyYAML, psutil,
cryptography, OpenSSL and Node 20+ for the complete local suite.

## Install
Online:
```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash
```

Offline (Iran server without GitHub access):
```bash
# On the foreign server (creates ./kerov-tunnel-full-offline.zip in the current directory)
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash -s -- --offline
# Copy kerov-tunnel-full-offline.zip to the Iran server, then:
unzip kerov-tunnel-full-offline.zip && cd kerov-tunnel && sudo bash kerov-install.sh --offline
```

## Web panel appearance

The panel uses a charcoal and orange interface inspired by the Kerov.
Vazirmatn and Unbounded are bundled for offline use. The top bar switches the
language, light or dark theme, and live monitoring. The overview shows measured
interface traffic for the paths displayed. The Statistics page offers live data, persisted minute averages over 24 hours
and UTC reports for 7, 30 or 365 days. Daily means use recorded samples only.
Open Arrange dashboard cards to drag items or use the move buttons.
The CLI supports /search, A for arrow navigation and H for a saved color theme.
Menu 09 → 6 → 5 creates or resets an operator with start, stop and restart access
to the chosen tunnels. Existing read-only accounts retain their permissions.

Create Tunnel opens a wizard over the current page. For an Iran-side
configuration it separates destination, protocol, security and ports, then
forwarding and creation. The foreign role imports a Kerov sync link.
Tunnel cards expand a detail panel below the list. The web panel and CLI Live
Monitor use the same per-tunnel sampling logic. Kerov prefers a dedicated
interface or C-Tunnel counter. For supported TCP transports such as
Backhaul/WSS it estimates traffic from the carrier sockets. Very short
connections may end between samples. If neither source is available, Kerov
tries systemd IP accounting for the tunnel service on compatible hosts.
Service counters may include the local forwarded leg and cannot capture
traffic that bypasses IPv4/IPv6 service sockets. The panel and CLI label the
measurement source. Web history accumulates observed traffic while the panel
service runs. A peer ping is an on-demand diagnostic.
On the Speed Test page, select an eligible running tunnel and start the
test. On the other server, use **Speed Test → Speed test peer** to paste the
generated link and wait for the ready message. Start measurements on the
first server. In the CLI, the same link still works with **Smart Benchmark →
Peer Agent**. The web panel keeps the requested page open if another workflow
is active and offers a choice to view it or stop it and start the requested one.
Timed mode
runs for 5–30 seconds per direction with 1–32 concurrent TCP connections.
It excludes a warm-up of up to three seconds, samples both directions and
counts upload blocks after the peer acknowledges them. Timed mode needs
v2.3.20 on both ends. Classic mode retains the fixed-size protocol for older
peers. The comparison wizard guides the existing Kerov benchmark and ranks
successful download results with separate download and upload bars.

## Install this ZIP

Copy the ZIP to both servers and extract it. For an existing Kerov installation,
update the CLI and install the bundled cores without downloading packages or
restarting existing tunnels.

```bash
unzip Kerov-Tunnel-v5.0.3.zip -d kerov-v5.0.3
cd kerov-v5.0.3/kerov-tunnel
sudo bash kerov-install.sh --offline
sudo kerov
```

For a fresh full installation on an Ubuntu server with access to its package
repositories, run `sudo bash kerov-install.sh` in the extracted directory.
For a fresh offline CLI install, `--offline` needs `python3`, `iproute2`, systemd,
and the Python packages `rich`, `PyYAML`, and `psutil`.
These are normally present if Kerov already runs. If the Python packages are missing,
prepare wheels on an internet-connected machine with the same Linux architecture
and Python version, then transfer the directory to the offline server:

```bash
# On the connected machine
python3 -m pip download --only-binary=:all: -d kerov-wheels rich PyYAML psutil

# On the offline server, with pip installed
sudo python3 -m pip install --no-index --find-links ./kerov-wheels \
  --target /opt/kerov rich PyYAML psutil
sudo bash kerov-install.sh --offline
```

encrypted when python3-cryptography is available. Its decryption key is on the same server. Root can recover it. Both files are excluded from Kerov backups. Without cryptography, new recovery copies are disabled. If you have lost a
password set before this release, choose **5 Reset Web Panel Password** once.
