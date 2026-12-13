# Direct-MultiTunnel bundled components

The multi-location modes and Psiphon configuration template come from the [Thiyansa/psiphon-client source revision](https://github.com/Thiyansa/psiphon-client/tree/97af7457f0e6409dd2c7d6109e915b91175897eb). Kerov generates and operates its own systemd units.

| Component | Source |
| --- | --- |
| Psiphon console for Linux amd64 | [psiphon-tunnel-core at be3bac6](https://github.com/Psiphon-Labs/psiphon-tunnel-core/tree/be3bac6a50927d4817c74a61fcc5c482dda126a9) |
| Psiphon console for Linux arm64 | [psiphon-tunnel-core at e597123](https://github.com/Psiphon-Labs/psiphon-tunnel-core/tree/e597123e1ef8332a6f47dc159ffc1dcff9167757) |
| Opera Proxy for Linux amd64 and arm64 | [Opera Proxy v1.0.0](https://github.com/Thiyansa/Opera-Proxy/releases/tag/v1.0.0) |
| Tor and Tor GeoIP data | `tor` and `tor-geoipdb` from the host distribution |

The supplied Psiphon binaries are compressed copies of the files from the pinned Thiyansa repository. Their original Go VCS revisions and matching GPLv3 source archives are recorded above. Opera Proxy is distributed under MIT. See the licenses in this directory.
