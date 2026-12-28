# Security policy

[简体中文](SECURITY.zh-CN.md) · [Distribution notices](NOTICE.md)

## Reporting a vulnerability

Please avoid public proof-of-concept code, sensitive traces or real credentials. Check the [repository security page](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/security) for a private reporting option. If none is available, open a minimal issue titled **Private security contact requested**. Include only the affected version and a request for a private channel. Wait for the maintainer to establish that channel before sharing technical details.

In private, include the commit or archive digest, affected platform, impact, minimal synthetic reproduction, expected behavior and any mitigation you have tested. Redact credentials, personal information, internal URLs, project names, prompts, screenshots and system paths. This community project does not promise response times.

## Scope and versions

Reports about the current daily release and the default branch are welcome. Name the experiment explicitly for handoff, ampere500 or capacity. Older snapshots and research builds have no guaranteed patch schedule. For a problem wholly in an upstream component, notify its maintainers through their own security channel.

## Trust boundaries

- **Loopback only.** The bundled server has no API key by default. Other local processes may reach it. Do not forward it to a LAN, the internet or untrusted tenants. Protocol markers and cache hashes do not authenticate clients.
- **Local agent.** CLI settings permit workspace writes with approvals. Start read-only on an isolated copy. External tests, inputs and secrets should be outside the agent’s write scope. Review tool execution, version-control changes and generated output independently.
- **State.** Conversations, tool output, summaries and configuration can persist in the client home. Research protocol v3 may carry excerpts of early and revised instructions. Keyword filters miss sensitive material. Never publish `.runtime`, `.venv`, session logs or real data. Use different processes and client homes for separate trust domains.
- **Model behavior.** Tests included a repeated synthetic confidential field, unintended input changes, and incorrect handoffs. Treat generated code and factual claims as untrusted until verified.
- **Supply chain.** Verify the installer and archive against the tagged source. Verify weights separately. A matching checksum detects a difference from the published bytes. It cannot vouch for a compromised publisher. Dependencies, including cuBLAS, are downloaded separately.
- **Resource use.** Run one inference process at a time on this 8 GB setup. Watch host responsiveness, VRAM and swap. Stop adding input if the machine is under sustained pressure.
