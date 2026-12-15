# Styl kódu

Cíl: kód se čte shora dolů jako text. Pravidla platí pro `menza/`; vzorem jsou `config.py` a `model.py`.
Testy (`tests/`) mají hustší zápis s řádky do ~120 znaků.
Přepis stylu **nikdy nemění chování**: stejná konfigurace dá bitově stejná CSV (`-m menza check`).

## Pravidla

1. **Délka řádku:** měkký limit 88 znaků, pevný strop asi 100. Delší smí být jen text, který nejde rozumně dělit
   (URL, chybová hláška). Výraz, který by se zalomil na 3 a víc řádků, se rozdělí pojmenovanou proměnnou nebo
   pomocnou funkcí. Dlouhý text se dělí na sousední řetězce (`"…" "…"`), hodnota zůstane stejná;
   modulový docstring `__main__.py` je zároveň nápověda příkazu, proto se nezalamuje.
2. **Prázdné řádky:** dva mezi funkcemi a třídami na nejvyšší úrovni, jeden mezi metodami. Za `def` žádný.
   Uvnitř funkce prázdný řádek odděluje logické kroky; řádky, které patří k sobě, zůstávají pohromadě.
   Před `if` a za ním se prázdný řádek nedává jen kvůli samotnému `if`.
3. **Funkce:** jedna věc, zhruba do 30 řádků. Delší se rozdělí na kroky s názvem slovesem (`_enter_rail`, `_check_waves`).
4. **Brzký návrat:** nejdřív vyřešit zvláštní případy (`if x is None: return ...`), hlavní cesta zůstává bez odsazení.
5. **Názvy:** funkce jsou slovesa, proměnné podstatná jména; žádné jednopísmenné kromě krátkých cyklů (`i`, `n`).
   Magická čísla dostanou jméno.
6. **Komentáře** vysvětlují *proč*, ne *co*, a stojí nad řádkem. Docstring je jedna věta; kratší, než se zdá nutné.
7. **Typové značky** u parametrů a návratových hodnot veřejných funkcí.
8. **Importy** ve třech skupinách (standardní knihovna, knihovny třetích stran, vlastní balíček), mezi nimi prázdný řádek.
9. **Dlouhý soubor** se dělí bannery `# === 1. Název ===` a na začátku má docstring s návodem, jak ho číst.

## Co se při přepisu nesmí změnit

- pořadí polí dataclassů, které určuje sloupce CSV, a pořadí scénářů;
- čísla RNG proudů (`random_stream`) a pořadí volání, která z nich losují;
- texty chybových hlášek a pořadí kontrol ve `validate()` (první nalezená chyba určuje hlášku);
- vyhodnocení podmínek s tzv. zkráceným vyhodnocením (`a or b`), pokud by druhá část mohla vyhodit výjimku.

## Jak se přepis ověřuje

1. porovnání se starou verzí (z gitu) na všech scénářích a seedech, nebo u validace na tisících poškozených vstupů;
2. množina textových konstant (hlášky) zůstává stejná;
3. `.venv/bin/python -m menza check`, včetně golden shody pro 2 i 30 opakování.

Pozor: `outputs.source_sha256()` počítá hash všech souborů v `menza/` a ukládá ho do `vysledky/` (např. `prubehy.json`).
Po úpravě kódu je proto potřeba výsledky znovu vygenerovat (`-m menza build`); čísla zůstanou stejná, změní se jen hash.
