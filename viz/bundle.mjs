// Sestaví JS a CSS vizualizace z viz/src do viz/.build (mezivýstup, negenerovat ručně).
// Spouští ho `viz/build.py`; samostatně: `node viz/bundle.mjs`.
import {build} from 'esbuild';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const root = path.dirname(fileURLToPath(import.meta.url));
const common = {
  bundle: true, target: 'es2022', charset: 'utf8', legalComments: 'none', logLevel: 'warning',
  absWorkingDir: root,
};

// Stránka: jeden samovykonávaný skript bez globálů.
await build({...common, entryPoints: ['src/main.ts'], format: 'iife', outfile: '.build/app.js'});
// Styly: index.css spojí soubory ze src/styles v zadaném pořadí (pořadí je součástí kaskády).
await build({...common, entryPoints: ['src/styles/index.css'], outfile: '.build/app.css'});
// Testy: stejné moduly jako CommonJS.
await build({...common, entryPoints: ['src/lib.ts'], format: 'cjs', platform: 'node', outfile: '.build/lib.cjs'});
