# Visual guidance interface

This is a provider-neutral contract. Production tooling renders authored/imported masters; generation uses an actually available host image tool or explicitly probed provider adapter, never an assumed host capability. The procedures behind it are: [UI tracing](ui-tracing.md) for evidence, [design brief](design-brief.md) for the output fields, [asset families](asset-families.md) and [art direction](art-direction.md) for production, and [visual review](visual-review.md) for review output. See [worked examples](worked-examples.md).

**Input:** selected target identity and platforms; verbatim brief and requested families; evidence entries categorized as observed/inferred/requested with locations and confidence for inferences; supplied images and provenance; active UI samples with import traces; known export constraints; available generation/editing/review capabilities. Never send source code or supplied private imagery to an external provider without appropriate authorization.

**Output:** a design direction recorded in `design-brief.md`: palette and typography with evidence, composition, shape language, lighting/texture if relevant, brand invariants, per-family usage/crop/alpha constraints, and an explicit production plan. Prompts may be supporting handoff text, never completed image records. Distinguish reused identity from newly proposed elements. Keep color, geometry and illustration vocabulary consistent across requested families while respecting platform rules.

**Decision policy:** explicit user direction > supplied intended identity > current rendered UI > actively used code styles > unused tokens. Resolve factual conflicts by target/version and document them; this ranking does not justify guessing an unresolved app target. An unused token may be mentioned as a rejected clue, never silently treated as current UI. Do not hallucinate missing screenshots, fonts, logos, brand guidelines or provider capabilities.

**Review output:** per master/export include reviewer/tool, actual image viewed, checks performed, result, and any revision. Unsupported checks stay unverified. A source may be retained even when its export is blocked.

Production adapters must accept this input without depending on Codex-only or Claude-only APIs. Probe tools available in the current host, select an adapter, and expose actionable blocked reasons when a tool is absent. Acceptance must exercise both hosts independently with the same evidence, including the stale-token fixture. No cross-agent delegation is needed for runtime use.
