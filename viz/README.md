# 3D vizualizace

Udržovaná je jediná vizualizace: prostorový model budovy X zasazený do okolí,
ve kterém lze sledovat simulaci. Přehrávání zobrazuje první seed jako jednotlivé
události za celou otevírací dobu, nikoli průměr 30 běhů obědové špičky. Lze přepnout
Po–Čt/Pá, rozvrh, 1–5 pokladen nebo 3 běžné a 1 samoobslužnou, zapnout/vypnout
odmítání a zvolit 1–4 samostatná místa na tácy (mění skutečnou kapacitu a kreslí
samostatné fronty). Data všech 192 kombinací vznikají při sestavení vizualizace.

Pohledy kamery:

| Tlačítko | Co ukazuje |
|---|---|
| Budova X | Celá budova s organickým obvodem patra, prosklené přízemí, dřevěné lamely, vstup a okolí. Osoby se nekreslí. |
| Menza v řezu | Stejná budova s odkrytou střechou a přední fasádou; uvnitř jídelna, výdej, pokladny a lidé ze simulace. Výchozí pohled. |
| Schody a fronta | Vstupní fronta přes předsíň, podestu a dvě ramena schodiště. Ukazatel osob na schodech je součást celkového počtu čekajících na tácy, nikoli další fronta. |
| Výdejna | Detail pultů a front. |
| Shora | Pohled shora. |

Kameru lze otáčet tažením, přibližovat kolečkem, na dotykovém zařízení a klávesnicí
posuvníky. Přehrávání začíná v 10:55 a ukazuje tvorbu fronty před otevřením.

**Přesnost modelu.** Obvod patra a polohy místností vycházejí z mapy MENDELU
(`viz/data/mendelu_x_floorplan.json`), polohy pultů z veřejného projektu modernizace
(`viz/data/mendelu_x_layout.json`, [zdroje a půdorysy](../data/PODKLADY_MENDELU_X.md)).
Terén a cesty okolí tvoří letecký snímek (ortofoto ČÚZK, `viz/data/ortofoto_x.jpg`,
zarovnaný podle obrysu budovy; zdroj a licence v `ortofoto_x.json`, kredit je ve scéně).
Okolní budovy a stromy jsou zjednodušený model z otevřených dat ČÚZK (`viz/surroundings.py`):
budovy jsou kvádry podle půdorysu ZABAGED s výškou z DMP 1G − DMR 5G; stromy mají polohu a poloměr z korun
ručně označených na ortofotu (`viz/data/stromy_x.json`, anotace autora) a výšku z DMP − DMR (jinde odhad);
stromy mimo plochu terénu scény se nekreslí. Terén je zploštěný (v mapovaném výřezu je ve skutečnosti ~5 m převýšení). Objekty, které by ze zvoleného
pohledu zakrývaly budovu X, se zprůhlední. Zdroj, dotazy a kontrolní součty: `viz/data/okoli_x.json`.
Výšky, přízemí, rozteč lamel a střešní detaily jsou
**přibližná rekonstrukce** podle fotografií a nejsou zaměřené; model není přesný
digitální dvojník. Okolní vrstva (`viz/src/scene/campus.ts`) je pouze prezentační
a nemění časy, kapacity ani statistiku SimPy. Výchozí dvě pokladny odpovídají počtu
projektovaných modulů, další jsou hypotetické rozšíření.

## Soubory a sestavení

| Cesta | Obsah |
|---|---|
| `viz/build.py` | Z kontraktu `vysledky/prubehy.json` + geometrie `viz/data/` + šablon sestaví `viz/dist/`. Neimportuje balíček `menza`. |
| `viz/check.py` | Testy vizualizace: sestavení, `tsc`, Python a JS testy (`viz/tests/`), golden HTML (`--golden` přepíše) |
| `viz/data/` | Půdorys a rozmístění pultů, ortofoto, výškopis a půdorysy okolí (ČÚZK), anotace stromů |
| `viz/surroundings.py` | Odvodí okolní budovy a stromy z `viz/data/okoli_x*` (bez sítě); volá ho `build.py` |
| `viz/src/menza-3d-template.html` | HTML kostra widgetu (značky `<!--MENZA_DATA-->`, `/*MENZA_STYLES*/`, `/*MENZA_APP*/`, `<!--MENZA_FLOORPLAN-->`) |
| `viz/src/main.ts` | Vstup stránky: načte data, vytvoří stav, napojí ovládání |
| `viz/src/app/` | Aplikace: `state.ts` (typ `App`), `draw`, `select`, `player`, `persistence` (widgetState), `shell`/`layout` (panel, bezpečná oblast), `motion`/`camera`, `events` (napojení ovládání), `presentation`/`dock`/`stats`/`numbers`/`theme`/`format` |
| `viz/src/scene/` | `space.ts` (kamera, projekce, třídění ploch, pěší trasy, kresba) a `campus.ts` (okolí budovy) |
| `viz/src/replay.ts`, `types.ts` | Rozbalení dat, civilní čas, stav v čase; typy datového kontraktu |
| `viz/src/styles/` | CSS po částech (`tokens`, `base`, `stage`, `dock`, `panel`, `layout-modes`, `final`); pořadí v `index.css` je součástí kaskády |
| `viz/src/lib.ts` | Vstup pro Node testy (stejné moduly jako stránka, bez DOM) |
| `viz/bundle.mjs`, `viz/tsconfig.json` | Sestavení esbuildem do `viz/.build/` (mezivýstup, negenerovat ručně) a typová kontrola |
| `viz/src/standalone-template.html`, `standalone_state.js`, `base-styles.html` | Obal samostatné offline stránky |
| `viz/src/pudorys-fragment.html` | Půdorys výdejny (generuje `viz/tools/prepare_floorplan.py`) |
| `viz/dist/` | **Generované**, needitovat: `menza-3d.html` (fragment, < 1 MB) a `menza-3d-preview.html` (samostatná stránka) |
| `viz/tools/` | Volitelné prohlížečové QA (Puppeteer: `MENZA_PUPPETEER`, `MENZA_CHROME`) a `stahni_okoli.py` (jednorázové stažení výškopisu a půdorysů z ČÚZK); mimo build |

Vizualizace je samostatná část projektu: s balíčkem `menza` sdílí jen soubor `vysledky/prubehy.json`
(vytvoří ho `python -m menza contract`) a není součástí odevzdání simulace.
Závislosti (`esbuild`, `typescript`) se instalují jednou: `cd viz && npm ci`.
Příkazy (sestavení, testy, obnova půdorysu) jsou v [PRACOVNI_POSTUP.md](../docs/PRACOVNI_POSTUP.md),
formát dat mezi simulací a vizualizací v [ARCHITEKTURA.md](../docs/ARCHITEKTURA.md), kap. 3.
Hlavní náhled: `viz/dist/menza-3d-preview.html`.

Pro menší soubor jsou časy v animaci zaokrouhlené dolů po 0,01 min (odchylka pod 0,6 s) a sdílené
mezi variantami pokladen; statistické výsledky se počítají z plné přesnosti SimPy. Data jsou v HTML
zabalena gzip/base64 a `viz/src/replay.ts` je rozbalí v prohlížeči bez síťových požadavků (je třeba
moderní prohlížeč s `DecompressionStream`, ověřeno v Chromium).
