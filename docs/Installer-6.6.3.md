# Kerov 6.6.3 installer and offline updates

Choose the full **Kerov-Offline-Ubuntu-22.04-amd64.zip**, **Kerov-Offline-Ubuntu-24.04-amd64.zip**, or **Kerov-Offline-Ubuntu-26.04-amd64.zip** matching the destination operating system. Transfer just that one ZIP. Its internal manifest is mandatory; compare the outer SHA-256 printed on the builder or official release before extracting when possible. A separate SHA256SUMS upload is not needed. Checksums guard against damage, not replacement of a whole release; use the trusted official repository/release.

Extract into a fresh directory, enter `kerov-tunnel`, then run:

```bash
sudo bash kerov-install.sh --check-offline
sudo bash kerov-install.sh --offline
```

All previously bundled runtime engines and local dependencies remain included. External services, peer connection and Tailscale enrollment inherently require appropriate connectivity; the installer does not attempt those operations offline. The separate `Kerov-Component-Sources.zip` at the same official release provides the source archives previously included with the binaries under their licenses and is not needed on the target. Manual self-builds from a source checkout retain the archives, to avoid assuming a source offer for an unpublished tree. Builds from the official runtime-only Online ZIP preserve its validated same-release source offer and stay slim.

## Smaller optional update for an existing installation

If the release includes a compatible update (for example `Kerov-Offline-Update-v6.6.2-to-v6.6.3-amd64.zip`), this is an alternative to the full install, not another required file. Back up your configuration first. Extract the update and run:

```bash
cd kerov-update
sudo python3 apply-update.py --check
sudo python3 apply-update.py
```

The updater only accepts the exact base version and matching installed application files. A modified installation, different version, changed runtime core or changed dependency set requires the full ZIP instead. Existing tunnel services and configuration are preserved. Previously active management processes are restarted and application files are rolled back if this fails. An interrupted or failed rollback retains a private recovery directory if needed. The update does not download anything or run APT. Local configuration and custom fonts outside the standard payload remain unchanged.

A full offline reinstall on an existing Kerov host uses the transactional installer and may change installed system packages; rollback restores managed Kerov files and active management services, not arbitrary package state. On an existing server, make backups and use a maintenance window. After update, verify end-to-end tunnel operation; Docker installation checks do not prove live connectivity or real systemd restart behavior.

## Optional system-wide network tuning

Online and offline installation now leave global sysctl settings unchanged by default. On an existing dedicated host, review the sysctl settings before applying any changes. For a fresh install, explicitly opt in with `sudo bash kerov-install.sh --offline --apply-network-tuning` (omit `--offline` online). This modifies the dedicated Kerov sysctl file and applies only that file, not unrelated system configuration. Root remains the panel's service identity.

## Maintainers

The workflow checks every PR and main push and installs every supported Ubuntu offline archive with networking disabled. Release publication happens after all checks, only on main in the official repository and only when the exact semantic version tag does not exist. Re-running a version does not replace older releases. A manual run can request publication with the exact current version. Build/publish jobs retain distinct Ubuntu outputs and optional compatible deltas.
