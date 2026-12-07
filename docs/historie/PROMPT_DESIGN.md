> **Historický dokument — není zdroj pravdy.** Zachovává zadání nebo plán z doby vzniku; cesty a příkazy v něm mohou být zastaralé. Aktuální stav: [ARCHITEKTURA.md](../ARCHITEKTURA.md), [PRACOVNI_POSTUP.md](../PRACOVNI_POSTUP.md).

# Prompt: Vizuální redesign webové vizualizace menzy

> Použití: vlož celý text do nové relace Codexu s pracovním adresářem v kořeni projektu.
> Prompt je nástrojově neutrální. Nepředpokládá žádné skilly ani plugin.

## 1. Role
Jsi senior produktový designér a frontend vývojář se silným citem pro datové
vizualizace a interaktivní vysvětlující stránky. Úkolem je vizuálně povýšit
existující vizualizaci simulace menzy MENDELU X tak, aby působila jako promyšlený,
ucelený produkt, ne jako technické demo. **Funkčnost a čísla se nesmí změnit,
mění se vzhled, hierarchie, pohyb a ovládání.**

## 2. Výchozí stav
Vizualizace je v `viz/`:

- `menza-3d-template.html` (+ `spatial_scene.js`) – prostorová verze (canvas, otáčení tažením, zoom, pohledy „celá jídelna", „Schody a fronta", shora).
- `menza-floorplan-template.html` (+ `pudorys-fragment.html`) – 2D přehrávání s půdorysem, grafy front a časovou osou.
- `menza-template.html` – starší základní varianta.
- Hotové výstupy `menza.html`, `menza-3d.html` jsou **generované** skriptem `viz/export_prubehy.py`. **Needituj je ručně**, upravuj šablony a znovu generuj.
- `viz/qa/` obsahuje screenshoty z dřívější kontroly (světlý/tmavý režim, šířky 320 a 736 px). Použij je jako referenci „před".

Aktuální stav „plní účel, ale není hezký": husté ovládací prvky bez jasné
hierarchie, výchozí vzhled formulářových prvků, malá čitelnost metrik, scéna
bez výrazného vizuálního jazyka, nekonzistentní mezery a typografie.

**Jak to uživatel vidí:** otevírá `viz/menza-3d-preview.html`. To je **generovaný
náhledový obal** (`<iframe sandbox>` s `data-srcdoc`, CSP, `color-scheme: light dark`)
kolem fragmentu `menza-3d.html`. Soubory `menza-preview.html`, `menza-2d-preview.html`
a `menza-3d-preview.html` **needituj**; vznikají z fragmentů a po úpravě šablon je
nech znovu vygenerovat (zjisti čím; pokud to dělá jen hostitelský nástroj mimo repo,
řekni to a ověřuj přes fragment). CSP obalu povoluje jen inline kód a omezený seznam CDN;
`connect-src` je prázdné, takže žádné `fetch`.

**Konkrétní problémy zjištěné z referenčních screenshotů `viz/qa/` a ze zdroje:**
1. **2D schéma (`scene-736-*.png`)**: popisky se překrývají se scénou („Odchod jinam" přes „POKLADNY", „Vstup" visí v prázdnu), velké prázdné plochy vlevo nahoře, fronta jsou řady stejných teček bez rytmu a bez označení směru pohybu, nadpisy sekcí jsou drobné šedé kapitálky, stavové údaje („37 čeká", „12 / 12 obsazeno") nemají žádnou váhu. Pokladny a ostrůvky jsou jen pastelové obdélníky bez identity.
2. **3D scéna (`space-*-320-*.png`)**: v tmavém režimu je scéna **malá, kontrastně nízká a splývá s pozadím**, podlaha a stěny jsou téměř stejné, popisky („Jídelna", „Výdej", „Schody · 13 čeká") jsou bílé štítky s nulovou návazností na objekty, modely jsou drobné a nečitelné bez zoomu. Na 320 px zabírá scéna jen zlomek plochy.
3. **Ovládání**: nenašel jsem v obalu žádné `<button>` v HTML (ovládání je tvořeno v JS), zkontroluj, zda jsou prvky sémantické a mají `:focus-visible`.
4. **Celek**: žádná vizuální identita (název „MENDELU X · prostorová simulace" je prostý `h2`), nic neodlišuje primární a sekundární informace.

## 3. Tvrdá omezení (nesmí se porušit)
1. Vizualizace běží jako **vložený fragment v chatu** (`<div id="menza-spatial">` s vlastním `<style>` a `<script>`), ne jako samostatná stránka. Barvy a písmo přebírej z hostitelských CSS proměnných (`--font-size-base`, `--viz-series-1…4`, atd.), pokud existují, a zachovej fallbacky pro samostatné otevření v prohlížeči.
2. Výsledný fragment musí zůstat **< 1 MB** (kontroluje to `export_prubehy.py` assertem).
3. Žádné externí závislosti za běhu (CDN, webfonty, obrázky odkazem), ani když to CSP obalu formálně dovoluje. Vše inline. Systémový font stack. Žádné `fetch`/XHR.
4. Zachovej **světlý i tmavý režim** (včetně přepnutí za běhu – `MutationObserver` + `prefers-color-scheme`) a ukládání stavu přes `window.openai.widgetState`.
5. Funkčnost: přepínání rozvrhu (vlny/naráz), 1–5 pokladen + varianta 3 běžné + 1 samoobslužná, zapnutí/vypnutí odmítání, časová osa s kliknutím, rychlost přehrávání, kamera (tažení, kolečko, posuvníky a klávesnice pro dotyk/a11y).
6. Data jsou **ilustrační předpoklady**. Označení „ILUSTRAČNÍ PARAMETRY – nejsou naměřená data" musí zůstat viditelné, ale může být elegantnější (štítek, ne varovný blok).
7. Nesahej na simulační logiku (`projekt_menza.py`) ani na význam metrik.
8. Texty česky, s diakritikou, věcně, bez marketingového tónu.

## 4. Co chci zlepšit

### 4.1 Vizuální jazyk
- Zvol **jeden jasný směr** (navrhni 2 krátké varianty, vyber a odůvodni jednu na 3 řádky). Doporučení: klidný, technicko-editorský styl, hodně prostoru, omezená paleta.
- Definuj **design tokeny** na začátku stylu: barvy (povrch, text, jemný text, okraje, akcent, 4 datové série, stavové barvy čeká / u linky / u pokladny / odešel / hotovo), rádiusy, stíny, mezery (škála 4/8/12/16/24), typografická škála (max. 5 velikostí), délky a easingy animací. Žádné „magické" hodnoty roztroušené v kódu.
- Barvy sérií musí být rozlišitelné i při **barvosleposti** a mít kontrast ≥ 3:1 vůči pozadí scény; text ≥ 4,5:1.

### 4.2 Rozvržení a hierarchie
- Jasná hierarchie: **(1) scéna / hlavní graf, (2) klíčové metriky, (3) ovládání, (4) vysvětlivky**. Dnes to je plošné.
- Ovládání seskup (Scénář · Pokladny · Odmítání · Přehrávání), použij segmentované přepínače místo výchozích `select`/radio kde to dává smysl, a viditelný stav `:focus-visible`.
- Metriky (čekání průměr / p95, odešlí, obslouženo, max. fronta) jako **karty s velkým číslem, jednotkou a drobným popiskem**, s plynulou změnou hodnoty při přepnutí varianty a ne-barevným indikátorem cíle 3–5 min.
- Legenda přímo u scény, ne odděleně; popisky kde to jde přímo u prvků.

### 4.3a Priority podle aktuálního vzhledu
Dej přednost těmto opravám před kosmetikou: (1) **žádné překrývající se popisky**, popisky mají vlastní kolizní pravidla nebo pevné kotvy; (2) **scéna zabírá hlavní plochu** a při 320 px se zvětší/oříznou prázdné okraje (automatické `fit` na obsah); (3) **kontrast objektů vůči podlaze a pozadí v tmavém režimu** (oddělit podlahu, stěny, pulty a osoby tónově i hranou); (4) **popisky navázané na objekty** (tenká vodicí čára, krátký text, živé číslo fronty), ne volné štítky; (5) fronta s viditelným **směrem pohybu** a hustotou.

### 4.3 Scéna (2D i 3D)
- Sjednoť vzhled: konzistentní barvy podlahy, stěn, pultů, pokladen, schodiště. Jemné stíny / ambient occlusion tam, kde to canvas unese; osoby jako čitelné značky s plynulým pohybem (easing, mírný offset aby se nepřekrývaly).
- Stavy osob odliš tvarem nebo ikonou **navíc k barvě**.
- Plynulé přechody mezi pohledy kamery (animovaný přechod, ne skok).
- Fronta u pokladen a na schodech musí být na první pohled čitelná (hustota, směr pohybu).

### 4.4 Grafy a časová osa
- Graf fronty: tenčí linky, jemná mřížka, přímé popisky místo legendy, zvýrazněný aktuální čas, tooltip při najetí/dotyku, hranice cíle (3 a 5 min) jako jemná vodorovná čára.
- Časová osa s velkým cílem pro dotyk (≥ 44 px), tlačítko přehrát/pauza s čitelnou ikonou, zobrazení času jako `mm:ss` i „minuta výuky".

### 4.5 Pohyb
- Animace slouží významu (příchod vlny, odchod, změna scénáře). 150–300 ms, easing z tokenů, respektuj `prefers-reduced-motion` (vypnout dekorativní pohyb, ponechat jen přehrávání simulace).

### 4.6 Responzivita a přístupnost
- Ověř šířky **320, 480, 736, 1100 px**. Žádný horizontální scroll, ovládání se skládá do jednoho sloupce, scéna se zachová čitelná.
- Klávesnice: vše dosažitelné, logické pořadí, `aria-label`/`aria-live` pro metriky (ne při každém snímku, jen při změně varianty nebo po pauze), role a popisky pro `canvas` (alternativní textové shrnutí aktuálního stavu).
- Proveď audit podle WCAG 2.1 AA (kontrast, klávesnice, cíle dotyku ≥ 44 px, alternativy k barvě, popisky) a opravené nálezy zapiš do reportu.

## 5. Postup práce
1. **Audit.** Otevři aktuální výstup (headless prohlížeč nebo screenshoty z `viz/qa/`) a vypiš max. 10 konkrétních vizuálních problémů s odkazem na soubor/řádek. Pokud máš nástroj pro prohlížeč, pořiď „před" screenshoty do `viz/qa/pred/`.
2. **Návrh.** Krátce popiš zvolený směr a tokeny. Počkej na moje potvrzení, pokud se směr zásadně liší od doporučení.
3. **Implementace po vrstvách**, po každé vrstvě regenerace a kontrola: (a) tokeny a typografie → (b) ovládání a metriky → (c) 2D scéna a grafy → (d) 3D scéna → (e) pohyb → (f) a11y.
4. **Úpravy jen v šablonách a `spatial_scene.js`**, pak `.venv/bin/python viz/export_prubehy.py`.
5. **Ověření:**
   - `node viz/test_replay.cjs`, `node viz/test_spatial.cjs`, `node viz/test_spatial_ui.cjs` musí projít (pokud test závisí na změněném DOM/ID, uprav test a řekni proč).
   - `.venv/bin/python -m unittest -v` musí projít beze změny.
   - Screenshoty „po" do `viz/qa/po/` pro 320/736 px × světlý/tmavý × (scéna, 2D, schody).
6. **Report:** tabulka před/po, seznam změněných souborů, co jsem vědomě neudělal a proč.

## 6. Čeho se vyvarovat
- Generický „AI vzhled" (fialové gradienty, skleněné karty všude, emoji jako ikony).
- Přidávání nových funkcí mimo výše uvedené; přidání knihoven.
- Rozbití vazby šablona → generátor (zástupné značky `<!--MENZA_DATA-->`, `/*MENZA_SPACE_ENGINE*/`, `<!--MENZA_FLOORPLAN-->` musí zůstat).
- Ruční úpravy generovaných `menza.html` / `menza-3d.html`.
- Změna čísel, popisků metrik nebo textů, které tvrdí něco o datech.

## 7. Kritéria přijetí
- Na první pohled je jasné, co je hlavní scéna, co jsou metriky a co ovládání.
- Světlý i tmavý režim vypadá záměrně, ne „invertovaně".
- Vše použitelné na 320 px a klávesnicí.
- Všechny existující testy projdou, fragment < 1 MB.
- Před/po screenshoty prokazatelně ukazují zlepšení.
