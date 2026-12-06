# Kerov Tunnel v2.3.29

Multi-core tunnel manager & smart benchmark CLI for Ubuntu 22.04+ (amd64 / arm64).

## Tunnel Engines
**Reverse (Iran = Server | Foreign = Client)**
- BrokenNode — 12 transports + presets + IP-Spoofing
- DaggerConnect v4.3.1 offline — 13 transports + Cloudflare CDN + IPX TUN + DC6
- Backhaul Premium — tcp, tcpmux, xtcpmux, ws, wss, wsmux, wssmux, xwsmux, anytls, tun/ipx
- C-Tunnel — native reverse transports

**Direct (Iran = Client | Foreign = Server)**
- paqet-plus — Raw TCP + KCP/smux + auto iptables NOTRACK/RST drop
- GRE over IPsec L2 — StrongSwan IKEv2 + GRETAP
- Kerov-UDP — udp2raw FakeTCP + WireGuard
- ICMP Tunnel — IPv4 ICMP with a local SOCKS5 listener (amd64, separate core)
- C-Tunnel — native direct transports

## Web panel appearance

The panel uses a charcoal and orange interface inspired by the
[MIT-licensed NeoTunnel panel](https://github.com/neoauroraproject/neotunnel).
Vazirmatn and Unbounded are bundled for offline use. The top bar switches the
language, light or dark theme, and live monitoring. The overview shows measured
interface traffic for the paths displayed. The Statistics page charts up to
two minutes of samples collected while the panel is open.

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

## Optional adaptive TCP load balancing

### Build a balancing group on both servers

On the entry use **11 → 9 Create automatic group**, or **Load balancing →
Create automatic group** in the web panel. On the exit use **11 → 10 Join
automatic group**, or its web equivalent, and paste the private pairing link.
Both servers need v2.3.27 or later. Allow the pairing port (TCP 49150 by default)
on entry and temporary TCP/UDP 49200–49263 between the two servers during
testing. The encrypted pairing link pins the server certificate.

Kerov compares 56 candidates, including the GRE/IPsec path and the existing
TCP-forwarding candidates in DaggerConnect, Backhaul, BrokenNode, paqet-plus
and C-Tunnel Layer 4. It tests only engines available at both ends and reports
skipped or failed candidates. TUN/IPX, standalone ICMP, Kerov-UDP, BrokenNode
Spoof, Dagger DC6 and C-Tunnel Layer 3 are excluded from this workflow.
XHTTPS uses direct-origin mode, without CDN configuration.

For GRE/IPsec, both hosts need a running StrongSwan daemon with the standard
local VICI socket, GRETAP/XFRM support, iproute2 and iptables. The IPv4 used for
pairing must be assigned to each host's underlay interface. Allow UDP 500 and
4500 between the two hosts for IKEv2 and UDP-encapsulated ESP. Kerov derives the
private addresses and credentials and loads a dedicated GRE transport policy
without restarting StrongSwan. The GRE member does not consume an ordinary
carrier port. Kerov skips GRE when it detects an existing GRE/IPsec path for
the same IPv4 pair. Only a group that also has a second healthy path can start.

After ranking by measured throughput, RTT, jitter and echo success, use the
automatic selection for up to five paths or manually select two to eight
responding paths. Only paths that delivered data in both directions are
eligible. The setup asks for the first carrier port, a public TCP inbound and
the real destination service port. Automatic setup checks that the permanent
forwarding paths reach their authenticated probe before it commits. A stopped
destination service does not prevent installation. For automatic groups, Kerov
reports destination reachability separately and only forwards user traffic once
the service accepts TCP on 127.0.0.1 on exit (a wildcard IPv4 listener also
works). The group rechecks that destination automatically.

Kerov starts the listening sides before the dialing sides and checks every
selected permanent route before activation. It assigns additional carrier
ports as needed and separate internal forwarding ports. C-Tunnel, Backhaul
and BrokenNode require IPv4 and IPv6 iptables on entry to block external
access to group-only forwards. paqet-plus needs iptables and compatible
Ethernet/raw networking on exit. Allow the chosen carrier ports on their
listening servers and the public TCP listener on entry.

The web and CLI status views show each route's engine, transport and direction
alongside its ID and separate active and total assigned connection counts.
The most recent assignment is shown separately from the preferred path.
Counters and the most recent assignment are scoped to the running entry
balancer process. Upgrading the panel alone can label existing counters.
An entry process started with v2.3.28 or newer records the last assignment.

To rotate by traffic, set **Rotate by traffic** in the entry group's live
policy. The default threshold is 10 GB (decimal). The current path's sent
and received user bytes count toward its turn. At the threshold the next
healthy path gets new connections, and established ones continue on their
original path. An operator can select a healthy member immediately for new
connections. Probes do not count toward the traffic limit.

In the live group controls, attach an unused managed tunnel with forwards
to the group's existing destination and probe ports. The new member must
pass the normal health checks before receiving traffic. Drain a previous
path to leave its open connections in place and send new traffic elsewhere.
For a different transport that is not already available, create it as a
separate tunnel with distinct local ports on the entry and the same service
and probe targets on exit, then add it to the group.

These settings apply live once the entry balancer is running v2.3.29.
Restarting a balancer left running on the older code disconnects its active
TCP connections, so schedule that first restart for a suitable time.

### Bring existing tunnels



Open **11 Load Balancing** in the CLI or **Load balancing** in the web panel.
The web wizard separates the listener, member tunnels, strategy and preflight.
It verifies the selected TCP forwards and peer probe before offering to
activate the group.
Single tunnels are managed as usual when the balancer is off. Set up Kerov
v2.3.20 on the entry and destination servers. Use two or more supported
managed tunnels with TCP port forwards on the entry server. This covers
BrokenNode, Dagger and Backhaul in reverse port-forward mode, paqet-plus
forward mode and C-Tunnel Layer 4 forwarding.

1. On the destination, generate and copy a shared probe key. Start the exit
   probe responder on an unused port, such as TCP 29500. It listens on
   `127.0.0.1`. Repeat at each destination using the same port and key if
   the tunnels terminate on different hosts.
2. On the entry, give each tunnel two distinct TCP forwards. For example,
   tunnel A has `31001 → 2053` and `32001 → 29500`. Tunnel B has
   `31002 → 2053` and `32002 → 29500`. Port 2053 on the destination is
   your own service. Use your firewall to restrict these internal entry
   forwards to local traffic if the tunnel engine listens on all interfaces.
3. In the entry's load balancing screen, select both tunnels and specify the
   corresponding user and test forwards. Set the public TCP port, for example
   2053, and paste the probe key. The public port must be free on the entry
   server and separate from the individual tunnel forwards.
4. Choose **Weighted Balance** to share new connections between healthy
   paths, or **Best Path** to send them to the highest scoring eligible path.
   Start the group. Every path is tested end to end before it accepts traffic.
5. The default health and latency check runs every 5 seconds and the 256 KiB
   download sample runs every 180 seconds per path. You can tune both
   intervals. A failed speed sample clears the speed reading and does not
   by itself remove a path.
6. In Best Path mode, the active route is replaced immediately on confirmed
   failure. When both paths are healthy, the challenger must score at least
   15% higher for 3 consecutive health checks by default. You can tune both
   thresholds. Weighted Balance spreads new connections while giving stronger
   paths a larger share.
7. Change the policy live using **7 Change strategy and probe settings**, or
   the policy form in the web panel. Use **8 Drain or resume a path** to stop
   sending new connections to a tunnel during maintenance. Connections
   already open on a drained path can finish normally. If a carrier goes
   down, sessions already going through it must reconnect.

Status shows the preferred path, sampled speed, latency, success rate, score,
current connections, transferred bytes and reasons for failed checks. Counters
start over when the balancer service restarts.

If the v2.3.16 balancer was running during a package update, restart it once
with `sudo systemctl restart kerov-balance` when you can interrupt its TCP
connections. Existing policy and port settings are preserved. The probe
responder wire protocol is compatible with v2.3.16.

Stopping the group stops its public listener and its proxied connections.
It does not stop or change the underlying Kerov tunnel instances. Configure
UDP, TUN-only and SOCKS-only tunnels separately.

## Update from the CLI

On a server already running Kerov, extract this ZIP and run
`sudo bash kerov-install.sh --offline` once to add the updater. Then run
`sudo kerov` and choose **10 Update Kerov** after pushing a change to the
public `main` branch of `Mahansimon/kerov-tunnel-fresh`.

The updater downloads the repository archive over HTTPS and installs the CLI, web
assets and bundled cores for the server's architecture. It keeps tunnel settings,
panel credentials and certificates. It restarts the web panel and watchdog if they
were running. Active tunnels continue to use their current processes. If a
bundled core was updated, restart its tunnel from **02 Manage Tunnels** when
you want it to load the new binary.

Updates require access to GitHub. System package changes and additional cores
that are distributed separately still use the corresponding installation steps.

## Install this ZIP

Copy the ZIP to both servers and extract it. For an existing Kerov installation,
update the CLI and install the bundled cores without downloading packages or
restarting existing tunnels.

```bash
unzip Kerov-Tunnel-v2.3.29-Panel.zip -d kerov-v2.3.29
cd kerov-v2.3.29/kerov-tunnel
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

The offline option skips OS package installation and network downloads. It
installs C-Tunnel and the bundled BrokenNode, DaggerConnect, Backhaul Premium,
paqet-plus and udp2raw binaries for their supported architectures. paqet-plus v1.0.0-alpha.41 is bundled
for Linux amd64 and arm64, with per-binary SHA-256 checks during installation and
its MIT license in `cores/`. The Linux amd64 BrokenNode build is included. On a fresh offline host, DaggerConnect also needs an installed libpcap
runtime. A new offline ICMP installation needs the local binary
passed with `--icmp-core`. Older engines that have not already been installed
may need the full Kerov installer and distribution packages.

## UDP core

The ZIP includes a static Linux amd64 udp2raw build from the upstream 20261129.0
source tag, its MIT license and a SHA-256 manifest. The installer and bundle
builder reuse that file without downloading it. The arm64 online and bundle
paths download and verify the corresponding upstream release. Install
WireGuard tools and kernel support on hosts that will use Kerov-UDP.

## ICMP Tunnel

On Linux amd64, Kerov automatically installs the ICMP core. It reuses an
existing installed core or imports the upstream executable from
`/usr/local/bin/ICMPTunnel`. Otherwise it downloads Q-TEAM's pinned v1.1.0
release directly and verifies its SHA-256 before installing it. Use the core
under the Q-TEAM license. The binary is distributed by Q-TEAM.

If GitHub is unreachable, use your authorized local binary on each server:

```bash
sudo bash kerov-install.sh --cli-only --icmp-core /path/to/ICMPTunnel-linux-amd64
```

For a fresh install, omit `--cli-only`. Stop the standalone upstream ICMP service
before running the Kerov ICMP tunnel or its temporary benchmark.

Before configuring either side, verify IPv4 ICMP reachability. The upstream
installer sets `net.ipv4.icmp_echo_ignore_all=1` on each host. Kerov checks that
setting during provisioning. It affects ordinary IPv4 ping replies system-wide.
On a dedicated host where this is intended, apply the setting persistently:

```bash
printf '%s\n' 'net.ipv4.icmp_echo_ignore_all = 1' | sudo tee /etc/sysctl.d/98-kerov-icmp.conf
sudo sysctl -p /etc/sysctl.d/98-kerov-icmp.conf
```

The API port and Iran SOCKS5 port are restricted to loopback by service-scoped
firewall rules using `iptables` and `ip6tables`. Recreate the instance if changing its guarded ports,
so the systemd rules and the configuration stay in sync.
Test traffic through the Iran SOCKS5 endpoint, port 1010 by default.

## C-Tunnel

`cores/ctunnel/` contains the unmodified official C-Tunnel v2.1.0 CLI and engine
binaries for Linux amd64, arm64 and armv7, the kernel helper, the systemd files,
the upstream installer, and the corresponding source archive. Kerov verifies
the official SHA-256 manifest and the assets it installs. On a server with
systemd, install only the C-Tunnel core directly from the ZIP by running
`sudo bash kerov-install.sh --ctunnel-core-only` from the extracted project
directory. This option also works without Kerov's Python dependencies. Install
`iproute2` and `iptables` for native methods and forwarding that require them.

The native panel and watchdog files are included for standalone use. Kerov's
installer leaves those standalone services inactive and uses its own management
menu. ARMv7 support here is for C-Tunnel and does not extend to every Kerov core.

Based on C-Tunnel by CIAUB  
https://github.com/CIAUB/C-Tunnel

[Official release](https://github.com/CIAUB/C-Tunnel/releases/tag/v2.1.0) ·
[Corresponding upstream source](https://github.com/CIAUB/C-Tunnel/tree/v2.1.0)

On Iran choose **Create Tunnel → Iran Server → Direct or Reverse → C-Tunnel**.
Apply the generated Kerov sync link on the Foreign server. Direct offers 28
active methods and Reverse offers 25. The Direct-only methods are `ip6gre`,
`eoip`, and `vxlan`. The official v2.1.0 catalog retired legacy methods for
new creation. `ip6gre` needs IPv6 underlay addresses on both servers.

The C-Tunnel wizard exposes native transport ports, forwarding, MTU, profiles,
ECMP lanes, TLS / WebSocket host, padding, EoIP ID, VXLAN VNI, traffic limits
and backup transport where applicable. Manage Tunnels uses native service
controls for C-Tunnel. The C-Tunnel agent handles automatic profiles, quotas and
failover. Port mappings are served by the Iran endpoint in both directions.

**Smart Benchmark → Iran Server → C-Tunnel Native** runs the native catalog
on an existing two-server benchmark session. Full Mode appends the native
suite after the 94 Kerov cases, and Custom Cores accepts `ctunnel`. The
native suite displays its own report and skips methods that lack the required
path or host support. The upstream automatic suite does not test the IPv6
underlay of `ip6gre`. Use **Benchmark Managed Tunnel** after creating the
IPv6 tunnel to measure traffic through it.

## Terminal appearance

Kerov uses a warm red, amber and cream palette for its menus, prompts and
benchmark. Menu choices are left-aligned in one column. The main menu displays
a large KerovTunnel wordmark when there is room. Adjust font size in your local
terminal or SSH client.

## Smart Benchmark display

The terminal board shows the current case and recent results while the test
runs. **Echo** counts successful replies out of five. **OK** means all echoes
and both transfers succeeded. **Unstable** flags missing echoes or an incomplete
transfer.
The results table includes direction, download, upload, RTT, jitter, echo loss and
grade, with a stacked layout for narrower terminals.

## Benchmark before creating a tunnel

Update both servers to v2.3.14. Use **Smart Benchmark → Iran Server → Full Mode**
for the remaining engine matrix and the native C-Tunnel suite. On Foreign,
use **Peer Agent** with the generated `kerov-test://` link. ICMP needs its core
on both hosts and the sysctl described above. For an existing ICMP tunnel,
use **Benchmark Managed Tunnel**. Setup errors appear below the results.
The test uses the coordinator TCP port and scoped temporary ports in
the 49200–50799 range as required by each case.
The benchmark does not change provider firewall rules. The peer has up to five
minutes to connect. Each transfer has a 100-second budget and tolerates up to
25 seconds of inactivity. A failed case is scored and the matrix continues
while the control connection stays up.

For BrokenNode IP-Spoofing, enable the optional cases in **Full Mode** or
**Custom Cores** with `brokennode` selected to test both Direct and Reverse.
**Direct Only** and **Reverse Only** add their respective direction. Each
selected carrier (`udp`, `tcp`, `icmp`, or `gre`) gets a separate test in
each selected direction. Direct probes from Foreign and uses a temporary
authenticated echo listener on Iran. For Direct, update both ends to v2.3.14.

Dagger TUN matrix cases use the core's IPX configuration and dial the peer's
private address through the temporary TUN interface. This covers TCP, UDP,
ICMP, GRE, IPIP and BIP profiles. The matrix uses temporary endpoints and
carrier ports where applicable. Use a managed benchmark to measure an existing
Dagger instance with its own configuration and ports.

**Echo loss** reports failed small TCP echo probes. Download and upload have
their own results. A transfer can fail when echo loss is zero. An unmeasured
echo loss is shown as a dash.

BrokenNode QUIC and QUICD, Backhaul, and paqet-plus use synchronized temporary
endpoints. QUIC and QUICD use the same ALPN as managed tunnels. Backhaul uses
the same config generator as managed tunnels. Backhaul TUN measures
through the TUN addresses, including the return path. The benchmark waits for
an authenticated echo before it collects samples. Startup errors and recent
core messages are shown separately from missing echo responses.

The carrier ports still need to be reachable between servers. BrokenNode
QUIC/QUICD use the case's temporary UDP port. paqet-plus needs IPv4 Ethernet
routing on each host. ICMP remains subject to the core and host
requirements above.

## Benchmark Kerov-UDP

Update both servers to v2.3.14. The Kerov-UDP row in **Quick Mode**, **Full
Mode**, **Direct Only**, and **Custom Cores** uses temporary kernel WireGuard
interfaces over udp2raw FakeTCP. The benchmark exchanges temporary public
keys and measures TCP echo, download and upload through the WireGuard link.
It waits for a real authenticated echo before collecting samples. When setup
fails or the echo does not return, the row shows the failure and its diagnostics.

Install WireGuard kernel support, `wireguard-tools`, `iproute2`, `iptables`,
and `udp2raw` on both servers. The full installer attempts to install these
tools. The offline installer verifies and installs the bundled AMD64 udp2raw core. The FakeTCP carrier uses
the Foreign server's temporary TCP port (49200 plus the case's zero-based
matrix position). The WireGuard UDP port is local to each server. The test
removes its temporary interfaces and firewall rules after the case.

## Benchmark a running Dagger TUN

On either server, select **Smart Benchmark → Benchmark Managed Tunnel** and
choose the running Dagger TUN instance. Paste the generated link in **Peer
Agent** on the other server, then confirm the test on the first server. The
echo listener uses the tunnel's private peer IPv4 and TUN interface. The default
echo TCP port is 49500 and can be changed to an unused port. The test does not
create a replacement tunnel or change the running service.

## Benchmark a running ICMP tunnel

On the SOCKS5 client, select **Smart Benchmark → Benchmark Managed Tunnel**.
Copy the private test link to **Peer Agent** on the other endpoint. Once the
peer echo listener is ready, start the benchmark. The result appears under
**Benchmark History**.

## GRE over IPsec L2 without port forwarding

1. On Iran, select **Create Tunnel → Iran Server → Direct Tunnels → GRE over IPsec L2**.
2. Enter the endpoint and private addresses. Answer **No** (the default) when asked
   whether to enable port forwarding on the Iran server.
3. On Foreign, select **Create Tunnel → Foreign Server** and paste the new sync link.

Kerov sets up strongSwan IKEv2 and assigns the private `/30` addresses to GRETAP.
When the port mapping list is empty, the GRE scripts apply no DNAT or MASQUERADE rules.
Existing GRE services retain their generated rules after a CLI update. To switch
an existing instance, delete it through **Manage Tunnels** on both servers so its
old scripts clean up the NAT rules, then recreate it and use the new sync link.

Use `sudo ipsec statusall` to check for an installed CHILD_SA for the instance.
Ping the peer's private address to check traffic across the tunnel.

## Remove retired Private IP instances

After upgrading from an earlier release, select a **Retired Private IP** entry
in **Manage Tunnels** and confirm removal. Repeat on each host that has an
instance. The upgrade itself leaves installed instances in place.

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
unzip kerov-tunnel-full-offline.zip && cd kerov-tunnel && sudo bash kerov-install.sh
```

## Usage
```bash
sudo kerov
```
1. On the **Iran** server: `Create Tunnel` → `Iran Server` → choose direction and engine. A `kerov://` sync link is printed.
2. On the **Foreign** server: `Create Tunnel` → `Foreign Server` → paste the link.
3. Manage, benchmark, monitor and configure the watchdog (Telegram alerts) from the main menu.

## Files
| Path | Purpose |
|------|---------|
| `/opt/kerov/kerov.py` | CLI (`/usr/local/bin/kerov`) |
| `/etc/kerov/` | Tunnel metadata, TLS, watchdog, benchmark history |
| `/etc/sysctl.d/99-kerov.conf` | BBR & buffer tuning |

## Uninstall
`sudo kerov` → Uninstall, then type `uninstall`.

## Security notes
- The `kerov://` link contains tunnel secrets and keys. Share it only over a trusted channel.
- Config files are written with mode `0600`.

## Optional HTTPS web panel

Install the updated bundle on Ubuntu with `sudo bash kerov-install.sh`, or use
`--cli-only` on an existing server with Kerov's dependencies already installed.
Run `sudo kerov`, select **09 Web Panel**, then **1 Install / Start Web Panel**.
Choose the assigned server interface IP. If the server is behind NAT, enter its
public IP as the browser address and forward TCP 7777 to the interface IP. The
installer prints the exact `https://IP:7777` address, the username `admin`, a
random one-time-displayed password and the SHA-256 fingerprint of the locally
issued certificate. Verify the fingerprint before trusting the certificate or
entering the password. The panel does not open the firewall automatically.

The dashboard samples host and managed-service data every two seconds.
A service marked active is running. Use **Ping peer** or **Benchmark** to test
reachability and performance. Traffic is shown for tunnel interfaces Kerov can
identify and for C-Tunnel's native L4 counters when available. A dash means the
tunnel did not expose an attributable counter. The dashboard's traffic graph
shows samples collected since opening the panel, up to a two-minute window.

For peer workflows, create the link on one of your servers and paste it only
into your own Kerov instance. The other server can use the web panel or the CLI.
The benchmark wizard uses the existing Kerov profiles, temporary tunnels and
managed tunnel measurement. Some engines and profiles require platform-specific
binaries, port access or kernel capabilities. Technical core output is in the
language provided by the engine. The web configuration editor supports selected
numeric JSON parameters. Use the CLI for native scripting, other configuration
changes, arbitrary backup imports and uninstalling all of Kerov.

**Server tools** can generate and download a backup. The panel restores
server-signed backups stored on the same host. Backup archives contain tunnel
secrets. Changing the panel password via CLI menu item 09 closes all current
sessions. Menu item 09 can also stop or remove the panel service.

The Web Panel Refresh puts provisioning on one page. Choose the server role at
the top, then choose the direction, engine and transport. Transport options and
port mapping controls update on the same page. To set up the peer, use the
Foreign server role and paste the generated sync link.

The tunnel list supports filtering by engine and service state. Open a row to
view its recent throughput, run a peer ping, control the service, search or
download recent journal entries, and view the saved sync link and configuration.

To change the administrator password from the web panel, open **Settings**,
enter the current password, then enter and confirm a new password of 12 to 128
characters. The panel updates the stored password hash immediately and signs
out other panel sessions. The current browser receives a new session cookie.

### Web panel typography

The panel ships with Cinzel, Cormorant Garamond, Bodoni Moda and Vazirmatn
webfonts and includes their open font licenses in `web/`. The browser loads
these files from the panel itself.

If you have webfont files licensed for self-hosting, place the desired WOFF2
files in `/opt/kerov/web/` or in the ZIP's `kerov-tunnel/web/` directory
before installing. Use the following names:

| File | Usage |
| --- | --- |
| `Peyda-Regular.woff2` | Persian body copy, weight 400 |
| `Peyda-Medium.woff2` | Persian labels and control text, weight 500 |
| `Peyda-ExtraBold.woff2` | Persian headings, weight 800 |
| `YekanBakh-Bold.woff2` | Alternative Persian headings |
| `TrajanPro-Bold.woff2` | English Kerov wordmark |

Refresh the page after copying the files. Peyda ExtraBold takes precedence
over Yekan Bakh Bold when both are installed.

The Glass dashboard brings live resource cards, network traffic, tunnel health,
managed services and the server node into one view. Use the range buttons to
display 30, 60 or 120 seconds of samples collected during the current visit.
Press Ctrl+K or Command+K to search for a panel page or a managed tunnel.


On the server, run `sudo kerov` and choose **09 Web Panel → 4 Show Web Panel
Password** to retrieve a password set by this release. The recovery copy is
available only to root and is excluded from Kerov backups. If you have lost a
password set before this release, choose **5 Reset Web Panel Password** once.
