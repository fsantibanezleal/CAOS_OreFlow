// Compatibility entry point for the repository's existing bootstrap workflows.
// New frontend commands use the template-owned scripts/copy-data.mjs directly.
if (process.env.OF_DERIVED?.trim()) process.env.CAOS_DATA_ROOT = process.env.OF_DERIVED.trim();
else delete process.env.CAOS_DATA_ROOT; // the global selector is the raw-source cache, not the browser's derived bake
await import('./scripts/copy-data.mjs');
