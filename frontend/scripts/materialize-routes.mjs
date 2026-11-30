// Postbuild (T2): write every standard route as its own page, so a static host answers a deep link with the app
// instead of a 404 (failure classes 2 and 22). Each route gets <route>/index.html (served for /route/ and, through
// the host's redirect, /route). The VPS service supplies SPA fallback from index.html; a Pages-specific 404 artifact is not deployed.
// The build fails on a partial set.
import { copyFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { STANDARD_ROUTES } from '@fasl-work/caos-app-shell/keys';

const frontend = join(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(frontend, 'dist');
const index = join(dist, 'index.html');
if (!existsSync(index)) {
  console.error('[materialize-routes] dist/index.html is missing: run vite build first');
  process.exit(1);
}
// The story routes are the product's (product.json "showcase": { "story_routes": [...] }, as gate.mjs and check_story_mode.mjs
// read them); none is written here, so a product's own steps answer a deep link like the standard routes (G4).
const product = JSON.parse(readFileSync(join(frontend, '..', 'product.json'), 'utf8'));
const declared = product.showcase?.story_routes ?? [];
if (!Array.isArray(declared) || declared.some((r) => typeof r !== 'string' || !/^\/story\/[a-z0-9-]+$/.test(r)) || new Set(declared).size !== declared.length) {
  console.error(`[materialize-routes] product.json showcase.story_routes must be a list of distinct "/story/<step>" routes; it is ${JSON.stringify(declared)}`);
  process.exit(1);
}
const routes = [...STANDARD_ROUTES.map((r) => r.path).filter((p) => p !== '/'), ...declared];
for (const route of routes) {
  const dir = join(dist, route.replace(/^\//, ''));
  mkdirSync(dir, { recursive: true });
  copyFileSync(index, join(dir, 'index.html'));
}
const html = readFileSync(index, 'utf8');
const missing = routes.filter((r) => !existsSync(join(dist, r.replace(/^\//, ''), 'index.html')));
if (missing.length || !existsSync(join(dist, 'build.json'))) {
  console.error(`[materialize-routes] incomplete: missing ${[...missing, ...(existsSync(join(dist, 'build.json')) ? [] : ['build.json'])].join(', ')}`);
  process.exit(1);
}
if (!html.includes('data-theme')) {
  console.error('[materialize-routes] index.html carries no pre-paint theme script');
  process.exit(1);
}
console.log(`[materialize-routes] ${routes.length} routes written; build.json present`);
