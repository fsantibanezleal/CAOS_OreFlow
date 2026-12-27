# Design

Use `@fasl-work/caos-app-shell` as the sole source of page chrome and design tokens. Retire the v0.01 hero/orbit and duplicate palette. The workbench remains the landing route, but the circuit visualization must carry process-specific state and direct manipulation, with a single fixed-height instrument area and a bounded control panel. A narrow display must expose the same functions through one-row tabs and a Controls view rather than clipping them.

Document routes use a restrained page heading followed immediately by question/method tabs. The content owner scrolls; the document itself does not. Every long tab has a reachable reference end. All references and equations remain tied to their method or concept.

The workbench now has an explicit `process_family` contract because the old twelve-case display falsely reused one circuit. Rougher, gravity-plus-rougher, magnetic separation and desliming-plus-rougher are separate Python/browser branches with 72-variant parity tests. The magnetic family excludes classifier/flotation controls and marks their method records not applicable. The stage walkthrough is a sequenced inspection of calculated operations, not a physical-time simulation; it stops or resets on case changes. No glyph, animation or chart may imply measured plant performance. Computed values must come from metrics, parameters or explicit artifact arrays, and authored equipment response curves must say they are uncalibrated. The branch is not a production release until the visual and interaction walkthrough is recorded.

Risks: the shared shell's mobile header can occupy two rows; hardcoded colors remain in legacy CSS/SVG; a fixed viewport can hide controls if the pane hierarchy is wrong. These are release blockers, not acceptable caveats.

## Equipment schematic

The circuit view and Focus instrument selector offer a dimensional equipment
schematic based on the current trace topology. Select a unit to inspect its
inlet and outlet solids flows, then use Inspect equipment for a closer view.
The WebGL view renders depth-tested equipment meshes and connected pipes from
the active case topology. Drag to orbit, scroll to zoom, and shift-drag or
right-drag to pan. Arrow keys rotate the view. Camera reset and angle controls
provide repeatable views. The flowsheet is available as a non-WebGL fallback.
Flow animation follows
the trace direction and scales its visual speed with solids throughput.
The equipment shapes are illustrative and do not represent plant dimensions.
The flowsheet remains available for stream labels and balance diagnostics.
Reduced-motion preferences disable the moving flow marks.
