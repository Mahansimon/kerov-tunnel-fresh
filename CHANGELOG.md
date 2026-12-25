# Kerov Tunnel changelog

## v6.6.4

- Fixed the mobile Tests and More dock menus which could render outside the viewport: the sticky header's inherited backdrop filter incorrectly became their containing block. Both menus now anchor to the viewport above the dock, including scrolled pages and short viewports.
- Added a clearly labeled Delete action on the selected mobile tunnel row, the mobile detail action bar and the detail options menu. The controls only open the existing exact-name confirmation, which must be completed before any delete request; cancellation never contacts the delete endpoint. The actual service/configuration cleanup and authorization are unchanged.
- Reserved space for both fixed bottom bars in tunnel details, so the final confirmation card can scroll fully above them. Kept the approved styling, existing live effects, root access, engine binaries, configuration and classic CLI.
- Added touch regression tests ensuring all mobile menu destinations can really be tapped onscreen and verifying safe cancel, incorrect-name rejection and correctly named deletion against a local test fixture only.

## v6.6.3

- Replaced fixed-looking route highlights with genuinely traveling, layered optical lights in Overview, active-service topology, tunnel details and the Create preview. Overview chevrons move along their actual vector curves. Active idle-service lighting represents service state; the separate directional traffic streams still require real positive measurements.
- Retained warm cutaway artwork, exact layout, and traffic/state freshness, pause, hidden-tab and reduced-motion behavior. The mobile Create preview is now accessible as a collapsible section within the scrolling form, without overlapping the stepper or footer.
- Doctor checklist warnings, glass modules and warning summaries now open specific evidence-based reasons, including usage thresholds, exact missing components, service names and reported systemd results, configuration states, platform and backup explanations in English and Persian. Diagnostic operation stays read-only.
- Preserved tunnel engines, configuration, root access, classic CLI and the compressed, revalidated static assets from v6.6.2. Added browser tests for actual movement along routes, idle service status, planned routes, and expandable Doctor warnings.

## v6.6.2

- Reduced initial web-page transfer size with gzip for public HTML, CSS and JavaScript; added content-based revalidation for static assets. Authenticated API responses remain uncompressed and no-store.
- Kept 3D geometry and current status lamps connected across polling updates, avoided duplicate snapshot redraws, reused number formatters, and reduced repeating transfers of minute-resolution history.
- Made active-service lights breathe even when idle, strengthened measured RX/TX highlights on mobile and desktop, and added live optical accents to tunnel details, statistics, benchmark, speed, routing, core/Doctor and settings views. Draft creation indicators are previews, not live traffic. No fake measurements.
- Calculated freshness against server time and stopped motion automatically when actual samples expire, while respecting pause, hidden tabs and reduced-motion preferences.
- Preserved the approved visual design, existing CLI (version only), tunnel engine binaries, root permissions, configuration and one-file offline installation.

## v6.6.1

- Refined all ten desktop and mobile Enterprise web views against the approved design: calibrated warm charcoal surfaces, Inter typography, navigation, rounded optical glass, lighting, instrument gauges, measured charts, and compact responsive forms.
- Used isolated decorative cutaway artwork from the approved design for tunnel creation and management. Endpoint labels, route state, measured traffic and configuration remain functional, live UI rather than baked-in screenshot values.
- Added real sampled latency history, traffic changes, per-backend throughput derived from recorded counters, readable diagnostic/core details and administrator-only read-only session/audit limits. Unknown measurements stay unavailable; the existing authentication policy and root access are unchanged.
- Fixed overview control hit targets at desktop breakpoints and mobile layout/keyboard behavior. Preserved classic CLI, tunnel services, runtime engines and their configuration, and single-file offline installs. No new remote assets or runtime dependencies.
- Verified responsive EN/FA dark/light layouts, browser interactions and measured-state behavior, packaged static assets and security regression checks.

## v6.6.0

- Rebuilt all ten web-panel views around the Enterprise glass-network design: top desktop navigation and a five-section mobile dock, selected-route cutaways, measured traffic and comparison charts, diagnostic and core layers, and compact security controls.
- Reworked the responsive Create Tunnel wizard with a draft-only route preview, vertically arranged desktop steps, and independently scrolling mobile fields. Existing configuration and provisioning APIs remain intact.
- Preserved the classic CLI interface, bundled tunnel engines, account and root access, and the single-file offline workflow. No remote visual assets or simulated production measurements. Missing values remain unavailable.
- Added real-browser regression checks for responsive navigation, long names and forms, direction-specific measurements, and motion behavior.

## v6.5.1

- Restored the original classic terminal interface and normal line-input menu from release tag 6.0.0, including the copper theme, tunnel status list, benchmark and monitor styles.
- Kept the current tunnel engines, management and backup/security features, measured upload/download and animated web panel unchanged.

## v6.5.0

- Rebuilt the terminal UI around the approved single-column Control Center design, with separate measured download and upload benchmark results.
- Animated tunnel routes and live panel indicators based on measured traffic and service state, honoring pause, stale data and reduced motion.
- Fixed live-panel refresh, strict CSP compatibility, stale focused service controls, tablet overflow and logout state cleanup, retaining the existing management actions and root execution identity.
- Preserved complete single-file offline installs for Ubuntu AMD64 and an optional exact-base offline update.

## v6.4.0

- Rebuilt the web interface around the illustrated three-dimensional server workspace, live tunnel routes, contextual details, and a dedicated mobile layout. Added local artwork with no remote assets.
- Redesigned the CLI as a single-column menu with terminal character graphics and live benchmark instrumentation, preserving the existing shortcuts and operations.
- Fixed the vertical overlap between the mobile Create Tunnel stepper and long forms; added real-browser checks at reduced keyboard-height viewports, narrow widths, enlarged text, and RTL.
- Preserved root execution identity, existing tunnel configuration, bundled runtime engines, and the complete single-file offline install workflow.

## v6.3.0

- Rebuilt the CLI control center and live benchmark using a consistent turquoise and violet visual system, with real measurement progress and responsive terminal rendering.
- Redesigned the web overview, tunnel health, resource indicators and navigation for desktop and mobile, preserving existing management and root access.
- Fixed narrow-screen layout issues across the panel, including details, dialogs, diagnostics and data tables; unavailable measurements and labels display as unavailable rather than literal null or undefined.
- Continued support for complete, single-file offline installs for Ubuntu AMD64 and an optional exact-base incremental update. Runtime tunnel cores and default service/network settings are unchanged.

## v6.2.0

- Redesigned the CLI and live benchmark with shared terminal UI primitives, responsive layouts, accurate measurement states, and a consistent palette. Web dashboard redesigned with local resource metrics, charts and service-state visuals; existing menus remain available.
- Fixed malformed links exiting Speed Test, invalid installer flags selecting the wrong mode, reactivation of existing stopped Direct-MultiTunnel locations, and missing Direct-MultiTunnel backup coverage.
- Added encrypted portable configuration backups, legacy archive compatibility, validated restoration of Direct profiles and service enable/active state, and Doctor resource-budget backup support. Host-specific web credentials and TLS identity stay local; configure the web panel again after migration.
- Added read-only Doctor diagnostics and explicit, opt-in per-service CPU and memory budgets, without automatic service restarts. Added account-specific optional TOTP and bounded sanitized panel audit events. The panel retains its existing root execution identity.
- Added single-file offline installation checks and an optional smaller, exact-base offline update package. Source packages are optional distribution assets, not target-server install inputs. Existing runtime engines and license notices are preserved.
- Added regression coverage for CLI layouts, installer inputs, backup authentication/restore, service state, panel security, diagnostics and offline updates. Network-disabled installation is tested separately from live peer connectivity.

## v6.1.0

- Put online installation and offline bundle creation at the top of the README. Added Persian and English instructions and direct downloads.
- Aligned the CLI, installer, web panel and release title. Release tags start with the Kerov version.
- Continued the AMD64 packaging introduced in [build 2.1](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/tag/amd64-51172521611-1). Full offline ZIPs include local APT packages for Ubuntu 22.04, 24.04 and 26.04.
- Preserved the fix for inaccessible legacy core paths and the network-disabled installation checks.

## Previous releases

- [v6.0.0 · Direct-MultiTunnel](https://github.com/Mahansimon/kerov-tunnel-fresh/blob/773cdab5ec670a3fffc87e61677b1cd23dd04077/docs/Release-6.0.0-FA.md)
- [v5.1.0](https://github.com/Mahansimon/kerov-tunnel-fresh/blob/773cdab5ec670a3fffc87e61677b1cd23dd04077/docs/Release-5.1.0-FA.md)

[Archived documentation before v6.5.1 cleanup](https://github.com/Mahansimon/kerov-tunnel-fresh/tree/773cdab5ec670a3fffc87e61677b1cd23dd04077/docs)
