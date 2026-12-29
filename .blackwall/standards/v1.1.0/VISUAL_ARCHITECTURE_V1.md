# BLACKWALL Visual Architecture Standard V1 — v1.1.0 policy

This supplement accompanies the pinned BLACKWALL v1.1.0 references; it replaces the previous mandatory light/dark duplicate export rule for new work. Apply it to new projects and documentation updates within the approved project identity. Maintain the existing publication and access boundaries.

## Start from implementation

1. Record the repository, visibility, revision and entry point. Preserve existing covers, videos, walkthroughs, examples, test records and editable assets. Reuse verified assets when they still match.
2. Trace the selected user journey from input to observable output. Read the actual handlers, data stores and workflow exports. For n8n, inspect connection types and output indexes, including model inputs. Document validation, decisions, conflicts, retries, timeouts, exhausted attempts, manual review and error outcomes where implemented.
3. Map each node and connector to source files and line ranges or symbols at the recorded revision. Distinguish a route, an alternate outcome, a dependency and an independent example. Never connect unrelated examples for visual effect. For a static directory, diagram the links and label the result as navigation.
4. Identify mocks, synthetic records, simulations, inactive schedules, optional integrations, human steps and unavailable features. Separate source review, isolated tests and observed live behavior. Claims require evidence.

## Produce the views

- Use one editable graph or structured source for the canonical dark workflow. If JK explicitly requests an alternate view, use the same source and keep node order, captions, branches and decision labels identical. Choose a deterministic renderer such as Graphviz, Mermaid or scripted SVG. Keep the renderer, font licenses, versions and regeneration steps available to the owner.
- Use the pinned obsidian palette as the canonical BLACKWALL portfolio view. Do not produce a white/light duplicate unless explicitly requested; preserve existing approved assets unless removal is separately authorized. Limit crimson to accents and conditional paths. Use recognizable original or licensed icons, restrained grid dots, visible ports, clear arrowheads and named branches. Meaning must survive grayscale. Use Space Grotesk, JetBrains Mono and correctly shaped Cairo RTL where appropriate.
- Separate dense paths into lanes or additional views. Include a system architecture view when boundaries between processes, persistence, optional destinations, asynchronous work or independent applications need explanation. Explain omissions.
- Prepare an accessible square LinkedIn illustration focused on one customer question and a few concrete steps or examples. Preserve synthetic and private labels. No fabricated outcomes, performance figures or delivery claims.
- Export text-editable SVG and high-resolution PNG for each view. Target at least 2400 pixels across for a square and 3200 for a technical map. Check legibility at README and mobile viewing sizes and provide a full-size link and text equivalent.

## Integration and acceptance

Keep assets under a scoped documentation directory such as `docs/visual-architecture/`. Insert a descriptive README section after the introduction or an appropriate usage section. Provide canonical dark access (and an optional requested alternate), meaningful alt text, a link to source evidence and an expandable architecture view where useful. Keep the social graphic available separately.

Verify the rendered PNG and SVG, connector direction, labels, contrast, overlaps, bounds and parity where an alternate view exists. Inspect every composition and a grouped contact sheet. Resolve paths with exact case, including any existing media and HTML picture sources. Check the diff against the recorded base. Report checks run, failures, exclusions and remaining uncertainty.

Use only sanitized text. Exclude credentials, customer data, private hostnames, internal identifiers and runtime configuration. Keep public and private artifacts, contact sheets and delivery packages separate. A private social preview stays private. Obtain JK approval for publication, push, merge or deployment. This standard authorizes no operational change.
