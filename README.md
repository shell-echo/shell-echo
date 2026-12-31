<a href="https://shell-echo.github.io/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/header-light.svg">
    <img src="assets/header-dark.svg" width="100%" alt="shell-echo · Quiet shell. Loud echo. Minimal, verifiable software — built to hold up.">
  </picture>
</a>

**Independent builder. Clean architecture, zero bloat, software that holds up.**

<!-- TOP_NAV:START -->
[Docs ↗](https://shell-echo.github.io/) &nbsp;·&nbsp; [Veronica](https://github.com/shell-echo/veronica) &nbsp;·&nbsp; [Sandbox](https://github.com/shell-echo/sandbox) &nbsp;·&nbsp; [Browser Client](https://github.com/shell-echo/browser-client-monorepo)
<!-- TOP_NAV:END -->

<br/>

<a id="veronica"></a>
<a href="https://github.com/shell-echo/veronica">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/card-veronica-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/card-veronica-light.png">
    <img src="assets/card-veronica-dark.png" width="100%" alt="Veronica — Stop runaway agents before they burn the bill. Multi-tenant AI Agent platform, OpenAI/MCP gateway &amp; offline Go witness.">
  </picture>
</a>

Atomic pre-call token-budget circuit breakers, server-enforced HITL approvals, a 4-SPA Web Studio, and an offline Go audit witness.

<p>
  <a href="https://github.com/shell-echo/veronica"><img src="https://img.shields.io/badge/%E2%96%B6_EXPLORE_VERONICA-059669?style=for-the-badge" height="26" alt="Explore Veronica"></a>
  <a href="https://shell-echo.github.io/veronica/"><img src="https://img.shields.io/badge/DOCS-v0.1.0-27272a?style=for-the-badge&amp;labelColor=18181b" height="26" alt="Veronica Docs v0.1.0"></a>
</p>

<br/>

<a id="sandbox"></a>
<a href="https://github.com/shell-echo/sandbox">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/card-sandbox-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/card-sandbox-light.png">
    <img src="assets/card-sandbox-dark.png" width="100%" alt="Sandbox — 13 MiB Linux sandboxes. Attach desktops &amp; browsers on demand. Zero-trust composable containers with live human takeover &amp; native MCP.">
  </picture>
</a>

Composable zero-trust Linux containers that attach cloud desktops, Chrome, VS Code, or Jupyter on demand and revoke active grants mid-session.

<p>
  <a href="https://github.com/shell-echo/sandbox"><img src="https://img.shields.io/badge/%E2%96%B6_EXPLORE_SANDBOX-059669?style=for-the-badge" height="26" alt="Explore Sandbox"></a>
  <a href="https://shell-echo.github.io/sandbox/"><img src="https://img.shields.io/badge/DOCS-v1.1.0-27272a?style=for-the-badge&amp;labelColor=18181b" height="26" alt="Sandbox Docs v1.1.0"></a>
</p>

<br/>

<a id="browser-client"></a>
<a href="https://github.com/shell-echo/browser-client-monorepo">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/card-browser-client-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/card-browser-client-light.png">
    <img src="assets/card-browser-client-dark.png" width="100%" alt="Browser Client — Give AI agents safe hands in Chrome without handing over the browser. Next.js 16, Vite 8 Admin &amp; MV3 extension monorepo with permissioned MCP SDK.">
  </picture>
</a>

Unified TypeScript monorepo shipping Next.js, React admin, and MV3 extensions with exact-origin document grants and 18 MCP/OpenAI browser tools.

<p>
  <a href="https://github.com/shell-echo/browser-client-monorepo"><img src="https://img.shields.io/badge/%E2%96%B6_EXPLORE_BROWSER_CLIENT-059669?style=for-the-badge" height="26" alt="Explore Browser Client"></a>
  <a href="https://shell-echo.github.io/browser-client/"><img src="https://img.shields.io/badge/DOCS-OVERVIEW-27272a?style=for-the-badge&amp;labelColor=18181b" height="26" alt="Browser Client Docs Overview"></a>
</p>

<br/>

<p>
  <a href="https://shell-echo.github.io/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/stack-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="assets/stack-light.svg">
      <img src="assets/stack-dark.svg" width="100%" alt="How They Connect — Browser Client, Veronica, and Sandbox connected over Native Ports and MCP/API, backed by the Docs Portal and Next Experiments.">
    </picture>
  </a>
</p>

<br/>

<p>
  <a href="https://github.com/shell-echo?tab=repositories">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/activity-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="assets/activity-light.svg">
      <img src="assets/activity-dark.svg" width="100%" alt="Signal Telemetry — 52-Week Commit Pulse across shell-echo public source repositories.">
    </picture>
  </a>
</p>

<details>
<summary><b>Engineering Principles &amp; Repository Index</b></summary>

<br>

#### Engineering Principles

- **Clean Architecture &amp; Contracts** — Clear boundaries and machine-verifiable contracts keep every layer decoupled, composable, and deployable on its own.
- **Zero Bloat** — Core runtimes and verifiers keep near-zero external dependencies, isolating transport, cryptography, and storage behind clean adapter boundaries.
- **Fail-Closed by Default** — Explicit permissions, hard resource ceilings, and immediate revocation ensure unsafe states never silently slip through.
- **Independent Verifiability** — Critical state transitions and signed audit trails verify completely offline without trusting a single runtime.
- **Built in the Open** — Self-hosted, MIT licensed, and documented straight from upstream repositories.

<!-- ECOSYSTEM_STATS:START -->
#### Featured Track Snapshot

| System | Layer | Language | Release | License | Updated | Docs |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| [`veronica`](https://github.com/shell-echo/veronica) | Governance Plane | Python | [`v0.1.0`](https://github.com/shell-echo/veronica/releases/tag/v0.1.0) | MIT | 2026-12-31 | [Docs](https://shell-echo.github.io/veronica/) |
| [`sandbox`](https://github.com/shell-echo/sandbox) | Execution Plane | Go | [`v1.1.0`](https://github.com/shell-echo/sandbox/releases/tag/v1.1.0) | MIT | 2026-12-31 | [Docs](https://shell-echo.github.io/sandbox/) |
| [`browser-client-monorepo`](https://github.com/shell-echo/browser-client-monorepo) | Client Surface | TypeScript | — | MIT | 2026-12-31 | [Docs](https://shell-echo.github.io/browser-client/) |

#### Additional Public Repositories

| Repository | Language | Updated | Summary |
| :--- | :--- | :---: | :--- |
| [`sandbox-runtime-external-caller`](https://github.com/shell-echo/sandbox-runtime-external-caller) | Go | 2026-09-17 | Independent external-caller candidate for the sandbox-runtime Provider Contract |
| [`pdfium-flutter`](https://github.com/shell-echo/pdfium-flutter) | Python | 2026-12-21 | pdfium_flutter fork with reproducible iOS PDFium builds and genuine matching dSYMs for pdfrx. |
| [`aliyun-number-auth`](https://github.com/shell-echo/aliyun-number-auth) | Dart | 2026-11-02 | Flutter plugin for Alibaba Cloud Number Auth SDK |
| [`python-server-template`](https://github.com/shell-echo/python-server-template) | Python | 2026-03-10 | A python server template. |

<sub>Synced `2026-12-31 UTC` · `104` docs indexed on [`shell-echo.github.io`](https://shell-echo.github.io/) ([source](https://github.com/shell-echo/shell-echo.github.io))</sub>
<!-- ECOSYSTEM_STATS:END -->

</details>

<br/>

<p>
  <a href="https://shell-echo.github.io/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/footer-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="assets/footer-light.svg">
      <img src="assets/footer-dark.svg" width="100%" alt="If these open-source systems help your engineering work, a star goes a long way. Still at 99%, shipping anyway. Built in the open under MIT — explore shell-echo.github.io.">
    </picture>
  </a>
</p>
