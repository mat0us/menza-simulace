# Parametry a interpretace výsledků

Zdroj pravdy o významu klíčů `konfigurace.json` a sloupců výstupů. Příkazy a recepty: [PRACOVNI_POSTUP.md](PRACOVNI_POSTUP.md).

## Úprava parametrů

Výdejna má podle [SKM MENDELU](https://skm.mendelu.cz/stravovani/stravovaci-zarizeni/28003-vydejna-jidel-v-arealu-univerzity-objekt-x)
otevřeno **Po–Čt 11:00–15:00, Pá 11:00–13:30** (ověřeno 10. 11. 2026).
`opening_hours` ukládá civilní časy v minutách od půlnoci; `operating_day`
vybírá výchozí skupinu dnů. Nula modelu je okamžik otevření.
Konfigurace nepovolí horizont přesahující zavření. `arrival_start: -5` povoluje
příchody od 10:55. Do 11:00 všichni čekají; doba před otevřením se započítává
do čekání, nikoli do jmenovatele využití zdrojů. Příchod přesně při zavření je
mimo okno. Nejde o kalendář svátků a mimořádných změn provozu.

Hlavní experimenty sledují příchody **10:55–13:30** (`horizon: 150`, tedy minuty
od otevření). Obsahují hlavní nápor a vlnu po 12:50. Animace používá celý provoz:
240 minut Po–Čt a 150 minut v pátek, vždy s pěti minutami před otevřením navíc.
Pozadí zachovává stejnou intenzitu, pátek nepřesouvá pozdní návštěvy do dopoledne.
Celodenní průměr animace není totožný se statistikou špičky. Po zavření
se dokončí pouze přijaté osoby; tato možnost doběhu je předpoklad modelu.

Jednotkou dob a relativních časů jsou **minuty**. Doby naměřené v sekundách vyděl 60.
V `konfigurace.json` lze měnit:

- `population_demand`: doložené počty prezenčních studií a oddělené odhady
  korekce souběhů, přítomnosti, volby X a rozdělení příchodů. Podíly vln a
  průběžných studentů dávají 100 %. Příchody ostatních skupin mají vlastní intenzitu.
- `waves`: konce výuky relativně k otevření: −10, 110 a 230 minut znamenají
  10:50, 12:50, 14:50. S populačním modelem je `mean_size: null`; průměry
  dopočítává `wave_means`. Průběžnou intenzitu počítá `background_periods`.
- `wave_delay`, `individual_spread`: společný přesun a individuální rozptýlení.
  Původní rozvrh určí kohortu v příchodovém okně, varianta naráz přesune stejné osoby.
- Přímé zadání naměřených intenzit: nastav `population_demand: null`, doplň
  `waves.mean_size` a intervaly `background`. První interval pozadí začíná při
  otevření; poslední končí v `horizon`. Prázdný seznam v tomto režimu vypne pozadí.
- `service_network`: pět nezaměnitelných jídel a jejich pravděpodobnosti;
  doby odběru tácu, salátu a pití; podíly návštěv doplňků a jejich kapacity.
  Pití 50 % a salát 1/3 jsou nezávislé náhodné volby podle návrhu uživatele.
- `tray_stations`: výchozí počet samostatných míst na tácy. Každé má FIFO frontu,
  příchozí volí nejméně obsazenou a potom ji nemění. `tray_options` určuje
  experimenty 1–4 míst. Dvě fronty znamenají dvě současné obsluhy.
- `rail_capacity`: nejvýše tolik osob s tácem může být současně v L-liště (od převzetí
  tácu po opuštění linky za posledním pultem); další čekají před tácy. Výchozí 22 je střed odhadu „20–25“
  (neměřeno), `null` kapacitu vypíná. `rail_options` určuje experimenty (15, 30, bez limitu).
- `pass_through`: `true` = u pultů nikdo nepředběhne toho před sebou (jeden proud); `false`
  vrací nezávislá okna (scénář `independent_windows`). Pravidlo je odhad, ne měření.
- `line_time`: pouze odběr jednoho jídla; `payment_time`, `self_payment_time`: platba.
- `line_places`, `cashiers`, `balk_limit`: základní varianta. `balk_limit: null`
  vypíná odmítání. `line_places` je součet kapacit pěti jídel: 5 = jedno místo
  u každého, 10 = dvě u každého. Různá jídla se navzájem nezastupují. Práh
  odmítnutí se vztahuje k součtu všech front na tácy, nikoli ke každé zvlášť. Hodnota 0 přijímá pouze osoby, které nemusí čekat na tác.
- `*_options`, `*_multipliers`: rozsahy experimentů. Násobení poptávky mění
  střední velikost vln i intenzitu pozadí; násobení platby se týká obou typů pokladen.
- `seed`, `replications`: reprodukovatelnost. Výchozí experimenty používají
  seedy 20261110–20261139. Každé opakování je nezávislé; varianty se stejným seedem
  sdílejí náhodné vstupy pro párové porovnání.

Rozdělení mají tvar `{"kind": "uniform", "parameters": [0.3, 0.6]}`:

| `kind` | `parameters` |
|---|---|
| `constant` | `[hodnota]` |
| `uniform` | `[minimum, maximum]` |
| `exponential` | `[aritmetický_průměr]` |
| `lognormal` | `[aritmetický_průměr, variační_koeficient]` |
| `empirical` | Seznam skutečně pozorovaných hodnot; výběr s vracením |

Rozdělení definuje třída `Distribution` v `menza/distributions.py` (tabulka výše je její přehled).

Zpoždění a rozptyl vln musí mít konečnou horní mez (`constant`, `uniform` nebo `empirical`). To zajišťuje,
že posun rozvrhu nevyřadí část strávníků mimo okno. Při přímém zadání intenzit aktualizuj s horizontem
i poslední interval pozadí. Nové rozdělení se přidává jednou větví v `Distribution` (`menza/distributions.py`).

Původ parametrů (`provenance`) a `data_status` zapisuje `python -m menza import-data`; `data_status`,
který tvrdí „naměřeno“, konfigurace odmítne, pokud to nedokládá původ všech dob obsluhy.
Podrobnosti: [PRACOVNI_POSTUP.md](PRACOVNI_POSTUP.md), recept „Reálná data“.

Nové scénáře lze zadat jako data v `custom_scenarios` (viz recept „Jak přidat scénář“); každý scénář může mít vlastní
`config_overrides` (např. jiný počet vln) a `compare_to` pro párové porovnání.

## Interpretace výsledků

Čekání se vztahuje pouze k obslouženým, proto vždy čti i počet a podíl odmítnutých.
Průměr maxim front přes opakování může být desetinný. `p95_wait_mean` je průměr
95. percentilů z jednotlivých běhů, nikoliv 95. percentil společného souboru osob.
`*_n` udává počet běhů, ve kterých byla metrika definována.

`mean_wait` nezahrnuje žádnou dobu obsluhy, jen součet čekání ve všech frontách.
`mean_tray_wait` (včetně čekání na místo v L-liště), `mean_food_wait`, `mean_salad_wait`,
`mean_drink_wait`, `mean_exit_wait` (hotov, ale nesmí předběhnout) a
`mean_checkout_wait` dávají dohromady celkové čekání; vynechaná zastávka přispívá nulou.
`max_food_queue` je maximum součtu front na pět jídel; každé jídlo má navíc
vlastní `food_N_max_queue` a `food_N_utilization`. Historické `max_line_queue`
je nyní fronta na tácy, `mean_line_wait` součet všech čekání před pokladnou. Využití se měří v pevném
obědovém okně, zatímco čekání a maxima front zahrnují úplné dokončení obsluhy.
U přetížených variant proto může čekání přesáhnout délku vstupního okna.
`drain_time` ukazuje potřebný čas navíc. Model předpokládá, že pokladny zůstávají
otevřené do obsloužení všech přijatých osob.

Varianty `staggered` rozkládají plánované konce výuky; `simultaneous` je přesouvají
na společný čas. Zachovávají stejné osoby, velikosti skupin, zpoždění, rozptyly a
doby obsluhy. Název „naráz“ tedy znamená současný konec výuky, nikoli nezbytně
příchod všech osob v jediném časovém okamžiku.

Odmítání sleduje počet osob **před linkou** (čekajících na místo v L-liště a na tác). V tomto
zjednodušení proto samotné přidání pokladny nemění počet odmítnutých. Pro rozhodování lidí podle
viditelné fronty u jídel či pokladen by bylo nutné rozšířit model.

## Odborné podklady

- [SimPy: sdílené zdroje a Store](https://simpy.readthedocs.io/en/latest/topical_guides/resources.html)
  pro omezenou kapacitu linky a frontu k pokladnám.
- [SimPy: monitoring](https://simpy.readthedocs.io/en/latest/topical_guides/monitoring.html)
  jako podklad pro záznam stavů a časové využití zdrojů.
- [SciPy: Studentovo rozdělení](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.t.html)
  pro kvantil použitý v intervalech spolehlivosti.
- [NPTEL: M/M/m a Erlang C](https://archive.nptel.ac.in/content/storage2/courses/117103017/module3/lec2/1.html)
  pro analytické ověření zjednodušené fronty.

Tyto zdroje podkládají metodu, nikoli ilustrační parametry menzy.
