# Kerov Tunnel v6.0.0

Multi-core tunnel manager & smart benchmark CLI for Ubuntu 22.04+ (amd64 / arm64).

[Direct-MultiTunnel setup and offline installation](docs/Release-6.0.0-FA.md) · [Overal-Tun setup and pairing](docs/Release-5.0.3-FA.md)
The original [4.0.0 release notes](docs/Release-4.0.0-FA.md) describe the earlier maintenance changes.

Use the same Kerov release on both hosts. The base ZIP includes the existing cores and Overal-Tun FRP for Linux amd64 and arm64. Run
`sudo bash make-offline-bundle.sh` on a matching online Ubuntu host to collect dependencies.
A prepared bundle is specific to the Ubuntu release and architecture. Verify its SHA256 on transfer.
The CLI and web panel can exchange protected `kerov-sealed://` tunnel links. Use a separate
channel for the passphrase. Existing plain links and local configuration remain sensitive.
For the CLI, install `python3-cryptography` for this feature. Menu 09 → 4 upgrades legacy
password recovery files when read. Reset the password if recovery is unavailable.
Run `python3 -m unittest discover -s tests -v` with Python 3.10+, rich, PyYAML, psutil,
cryptography, OpenSSL and Node 20+ for the complete local suite.

## What's new in 4.0.0

Use Settings to limit named users to specific tunnels. The same permissions are
enforced on the API and event feed. Existing unrestricted accounts keep their
scope. In CLI 09 → 6 → 6 use a comma-separated list, * for all, or - for none.
The scope follows the name if it is reused. Global server metrics remain visible.
Use Statistics to inspect samples, change zoom or print a PDF report. Search
logs with required keywords and -excluded terms. Core inventory uses SHA-256,
with version labels only for identified binaries. Use CLI 07 for local repair.
At choice prompts @ opens the arrow picker and ? displays help. Use +/- during
Live Monitor. Backup inspection is available in 06 → 2 → 3.

## Maintenance in 4.0.0

Use `bash kerov-install.sh --check-offline` before offline installation. This check does not install packages.
Use trusted archives only. Restore preflights up to 20,000 entries (32 MiB per file, 128 MiB total)
and rolls files back on write or daemon reload failure. Service activation occurs afterwards.
On Linux amd64, run `python3 tests/check_rakhsh.py` and `python3 tests/rakhsh_loopback.py` with
PYTHONPATH set to the project directory to check the native configs and local TCP transfers.

## Tunnel Engines
**Reverse (Iran = Server | Foreign = Client)**
- Overal-Tun v6.0 transports via FRP v0.63.0 — TLS, WSS, QUIC, KCP, Stealth Pro+, FakeTCP, Raw ICMP and Raw UDP. Available in CLI, web, Smart Benchmark and Load Balancing.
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

## Edit a deployed tunnel

Open the tunnel in the web panel and choose **Edit tunnel**. The page provides fields for the current endpoints, carrier, ports and shared credentials, plus a JSON view of the full stored configuration. The instance name, engine and direction identify the existing deployment. Changes restart the edited service.

If you changed a setting used at both ends, copy the updated sync link after saving. On the other server, open the same tunnel and use **Edit tunnel → Apply an updated sync link**. The peer may be briefly disconnected while the two configurations differ. An entry-only bind port change does not normally require updating the peer.

For an existing balancing group, use **Edit group and members** on the entry server to change members, forwards, public listener or routing policy. Choose already paired tunnels. If you change the shared probe key or exit responder settings, coordinate those settings and their forward mappings in **Edit exit responder** on the exit server before applying the matching group settings.

In the CLI, open **02 Manage Tunnels**, select a tunnel and choose **05 Edit
Tunnel**. Review the changed fields after closing the editor, then confirm.
For changes shared by both sides, copy the updated link and open **08 Apply
Updated Sync Link** for the existing tunnel on the peer. An update can briefly
interrupt connections while the services restart.

Under **11 Load Balancing**, use **R → 17 Edit group and members** on the entry
server to replace members or change listener settings. Use **S → 18 Edit exit
probe** on the exit server to update the probe. If its port or key changes,
match the probe forwards and key in the entry group.

## Rakhsh

Linux amd64 includes the upstream Rakhsh v0.2.0 core, so Kerov can install it
without fetching an additional binary. Choose **Rakhsh** under **Create
Tunnel** in the CLI or the web wizard, select Direct or Reverse, and apply
the generated Kerov link to the other server. The link is private because it
contains the tunnel credentials.

Kerov exposes all 23 upstream carriers in Direct and Reverse. The seven stream
carriers and the four raw stream carriers offer TCP and UDP forwarding. The
12 Shabdiz datagram carriers accept one UDP mapping per native instance. The
creation wizard restricts those mappings to UDP, and groups use a separate
native instance for the authenticated Shabdiz health probe.

Enable **Resume** to let Rakhsh continue TCP streams after losing a lane.
Resume does not migrate UDP flows or connections to another Kerov engine.
Rakhsh is available in Smart Benchmark, managed tests and both manual and
automatic load balancing. A UDP-only test reports authenticated echo, loss,
jitter and latency. A UDP-only carrier participates in the UDP side of a
mixed group and requires a TCP-capable member for TCP.

Raw carriers require Linux raw socket access and a working path for their
outer protocol on both hosts. IPv6 GRE requires IPv6 on both sides. Kerov
discovers global IPv6 for paired tests and reports a clear skip if it is
missing. L2 TCP and Shabdiz L2 need a routable Ethernet path with neighbor
discovery. Use those two carriers only on a topology that provides it.
Upgrade both servers before starting a paired benchmark or creating a new
automatic balancing group.

The release binary, checksum, upstream license and source archives are
under `cores/rakhsh/`.

## Tailscale

1. On **both** servers, use **CLI → 01 Create Tunnel → 3 Tailscale** or **Web → Server tools → Tailscale**. Choose **Install or connect** and approve both servers in the same Tailnet. Existing connected Tailscale clients are reused.
2. On the entry server, select the destination's Tailnet IPv4 and add TCP, UDP or dual-protocol forwards. The destination service must listen on its Tailnet IP or a compatible wildcard address. Tailnet policy must allow the entry device to reach the destination port.
3. Choose the public listener for direct public traffic or keep the default loopback listener to add the forward as an existing member in **Load Balancing**. Manage the entry forward under **Tunnels**. The exit only needs its approved official client and the destination service.
4. Use **Speed Test → Measure a local tunnel** on entry and **Start the peer responder** on exit. Use a spare Tailnet TCP port permitted by policy. The authenticated test measures the existing Tailnet connection without reconfiguring the application port.

The automatic benchmark matrix uses temporary carriers with public IPs. Tailscale is measured separately after login. The existing-tunnel load balancer checks that the Tailnet TCP destination accepts connections when no probe is configured. UDP without an echo probe can only confirm the local listener. The status card reports the kind of active Tailscale path, which can change after traffic starts. Initial installation needs network access to Tailscale's package servers. On Ubuntu 24.04, Kerov installs the official package using the Noble APT repository. Kerov removal deletes Kerov forwards and leaves the independently managed Tailscale client and its login in place.

## TCP and UDP load balancing

### Automatic setup

Upgrade both servers to the same version. On entry run **11 → 9 Create and balance new tunnels** or use **Load balancing → Start on entry server** in the web panel. Choose **TCP**, **UDP**, or **both** for the public listener. On exit use **11 → 10 Join from the exit server** or its web equivalent and paste the private pairing link. The link pins a disposable TLS 1.3 certificate and contains a one-use pairing token. Allow the pairing port (TCP 49150 by default) and TCP/UDP carrier ports 49200–49263 between the servers.

TCP covers the supported DaggerConnect, Backhaul, BrokenNode, paqet-plus, C-Tunnel Layer 4 and GRE/IPsec cases. For UDP forwarding the automatic setup tests DaggerConnect, BrokenNode, paqet-plus, native C-Tunnel Layer 4, and the Backhaul TCP transport with its UDP forwarding option enabled. Backhaul's remaining transports run a TCP diagnostic in UDP and dual-protocol groups, and are labelled TCP ONLY when that check succeeds. In a dual-protocol group the selected paths must pass both checks. UDP trials measure echo success, RTT and jitter. TCP results include upload and download. GRE/IPsec requires StrongSwan VICI, matching interface addresses, iproute2, iptables, and reachable GRE and IKE/IPsec between the hosts.

Select up to five passing paths automatically or choose two to eight yourself. Leave the **carrier port base** at zero to reuse the tested ports when available, or enter a base to allocate separate nearby carrier ports. Enter one shared **public inbound** port and the **destination service port on the exit server**. Several transports from one core can share the public inbound through separate backend sockets. Check the final carrier ports shown in the setup.

The TCP balancing matrix also provisions and tests the five reverse C-Tunnel FRP paths with real forwarded traffic. These routes need the C-Tunnel kernel helper and TUN support on both servers. A fresh run offers the full native C-Tunnel diagnostics, which include raw and FRP transports. The balancing candidates are checked separately by forwarding authenticated traffic through actual backend sockets. This distinction keeps raw reachability or FRP carrier measurements separate from end-to-end balancing eligibility.

Kerov records successful trial results for the server pair and public protocol. When rebuilding, choose **Saved** to skip the trial matrix, or **Retest** to refresh the results. The cache stays available when you delete individual tunnels. It is scoped to the server pair, protocol and core inventory recorded at testing. Newly installed tunnels still get a short authenticated health check. If at least two selected paths work, confirm whether to continue with just the verified members. If fewer than two work, setup rolls back and shows the failed routes. Kerov reports an unavailable TCP destination before changing any tunnel. Choose to retry, cancel, or install while waiting for the destination to start.

### Manual setup

In **Create tunnel**, enable free internal port allocation when a requested port is already taken. In the CLI, answer **Yes** to the free internal port prompt. Share the generated sync link with the other server. For a direct tunnel, choose a free carrier port on the foreign server since that is where the listener will run. The public service port on entry belongs to the load balancer. Give each backend a distinct local forwarding socket targeting the same service port on exit.

| Socket | Example |
| --- | --- |
| Public listener on entry | 2053 |
| First backend on entry | 2061 → destination 443 |
| Second backend on entry | 2062 → destination 443 |

Open **11 → 2 Balance existing tunnels** or **Load balancing → Use existing tunnels** and select the forwards. One forward per tunnel is enough. Create and select the forwards on the entry server. Kerov reads installed forwarding configurations, including those from older versions without a sync link. C-Tunnel Layer 4 forwards open TCP and UDP together. Select TCP, UDP or both as the public group protocol. For end-to-end checks, start the exit responder and select separate TCP and/or UDP probe forwards to its port, using the same 64-character hex key on both servers. Without a dedicated probe, the route is marked as locally checked. A UDP listening socket alone cannot establish whether the remote application is responding.

To prepare a fresh member for a running group, use **Create member tunnel**
on the web balancing page, or answer Yes to **Prepare this tunnel for the
running load-balancing group?** in the entry-side CLI wizard. The same
public port stays on the balancer. Kerov allocates a different local forward
to the existing exit service and another forward to the group's probe when
configured. Apply the sync link on the exit, then add the member from the
live group (CLI **11 → 11**). The feature supports forwarding carriers in
BrokenNode, DaggerConnect, Backhaul, paqet-plus, and C-Tunnel Layer 4.

For the native C-Tunnel benchmark row **REVERSE frp+gre**, create
**Reverse → C-Tunnel → gre**. Reverse enables the embedded carrier. Native
Connection Test results include raw and carrier tests; automatic balancing
instead provisions and checks known service forwards end to end.

In a live group you can add compatible members, drain a path, select a path for new connections, and return to automatic selection. Failed or draining routes stop accepting new connections. Established TCP connections and active UDP flows stay on their original route until the connection closes or a UDP flow becomes idle. A failed backend can still interrupt sessions already using that backend. A running balancing service requires a restart after the upgrade to load the new runtime. Upgrade both ends to this build before pairing a new group. Saved results from the preceding build can still be used with the same core inventory. Choose Retest after updating both servers to include the new Backhaul UDP test and replace any cached skipped results.

### Rotation, counters, and logs

**Rotate by traffic** starts a fresh turn after 10 GB of upload plus download.
It cycles through the best healthy paths and wraps around. A route that fails
health checks is skipped. TCP and UDP have separate health and rotation state.
The optional time limit defaults to zero. In previously configured groups,
set the time limit to zero to rotate by volume alone.

Status shows the eligible group, traffic this turn, next path, latest assigned
connection, and per-protocol counters. Open **Balancing logs** in the web
panel or **11 → 14** in the CLI for health transitions and errors. Use the web
restart buttons or **11 → 15/16** to restart the group on the current server.
Restart resets runtime state and interrupts active connections. On exit,
automatic groups created with this build also restart their registered
members. Older or manual exit groups restart only the responder.

### Speed Test

Start on the server with the local forward or private interface. Open **Speed Test** in the web panel or **12 → Speed Test** in the CLI. Pick a running tunnel. Timed speed tests for TCP group members use the installed route and its authenticated exit probe. Other tests use a peer link. If shown, choose **Isolated** for a temporary TCP test on the same carrier type or **Existing** to measure through a configured TCP forward to an unused exit port. An isolated test uses its own carrier and defaults for that carrier. Existing mode measures the configured path and requires an unused destination port for the responder.

Copy the private link to **Speed test peer** on the other server. Wait for the readiness message, then confirm on the initiating server. Timed mode reports TCP upload and download. Automatic UDP trials provide separate authenticated loss and delay statistics.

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
unzip Kerov-Tunnel-v6.0.0.zip -d kerov-v6.0.0
cd kerov-v6.0.0/kerov-tunnel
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

The offline option installs bundled OS dependencies if offline-debs is present and skips network downloads. It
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
binaries for Linux amd64, arm64 and armv7 in per-architecture XZ archives, plus the kernel helper, the systemd files,
the upstream installer, and the corresponding source archive. Kerov verifies
the official SHA-256 manifest and the assets it installs. On a server with
systemd, install only the C-Tunnel core directly from the ZIP by running
`sudo bash kerov-install.sh --ctunnel-core-only` from the extracted project
directory. The installer extracts these binaries with xz-utils or Python 3's standard library. Install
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
suite after the 96 Kerov cases, and Custom Cores accepts `ctunnel`. The
native suite displays its own report and skips methods that lack the required
path or host support. The upstream automatic suite does not test the IPv6
underlay of `ip6gre`. Use **Benchmark Managed Tunnel** after creating the
IPv6 tunnel to measure traffic through it.

## Terminal appearance

Kerov uses a warm red, amber and cream palette for its menus, prompts and
benchmark. Menu choices are left-aligned in one column. The main menu displays
a large KerovTunnel wordmark when there is room. Adjust font size in your local
terminal or SSH client.

## Measurement and scheduling in 4.0.0

Update both ends. Use Retest for new groups. Smart Benchmark checks up to
three finalists twice more. Auto balancing checks up to five on their original
trial ports. Each extra TCP run transfers 3 MiB each way. Only paths passing
three rounds qualify for automatic selection. Other passing paths can be
chosen manually. Echo loss measures unanswered application probes. RTT is
the median, jitter is mean absolute consecutive variation, and P95 is the
worst interpolated 95th percentile among successful rounds. Repeated runs
use median rates and penalize variation. Trials are short samples.

Balanced mode adjusts weights for active flows and pending TCP dials.
A failed UDP path can be replaced on the next datagram. Existing TCP sessions
cannot migrate. Authenticated TCP probes sample 256 KiB each way per path
every 180 seconds by default. Probes rotate in serial order while health checks
continue independently. Speed reports use the median of up to three samples.

## Smart Benchmark display

The terminal board shows the current case and recent results while the test
runs. **Echo** counts successful replies out of up to twelve. **OK** means all echoes
and both transfers succeeded. **Unstable** flags missing echoes or an incomplete
transfer.
The results table includes direction, download, upload, RTT, jitter, echo loss and
grade, with a stacked layout for narrower terminals.

## Benchmark before creating a tunnel

Update both servers to v4.0.0. Use **Smart Benchmark → Iran Server → Full Mode**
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
authenticated echo listener on Iran. For Direct, update both ends to v4.0.0.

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

Update both servers to v4.0.0. The Kerov-UDP row in **Quick Mode**, **Full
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
unzip kerov-tunnel-full-offline.zip && cd kerov-tunnel && sudo bash kerov-install.sh --offline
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
random administrator password and the SHA-256 fingerprint of the locally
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
encrypted when python3-cryptography is available. Its decryption key is on the same server. Root can recover it. Both files are excluded from Kerov backups. Without cryptography, new recovery copies are disabled. If you have lost a
password set before this release, choose **5 Reset Web Panel Password** once.
