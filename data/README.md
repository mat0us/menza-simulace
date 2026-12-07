# Podklady k měření

Veřejné výkresy a ověřené informace o výdejně jsou v
[PODKLADY_MENDELU_X.md](PODKLADY_MENDELU_X.md). Projektové údaje nenahrazují měření.

CSV soubory obsahují jen hlavičky. **Žádné řádky s naměřenými údaji nejsou vymyšlené.**
Šablony slouží ke sběru a vyhodnocení dat. Simulátor CSV přímo nečte: doby obsluhy (`obsluha_sablona.csv`
→ vlastní `data/obsluha.csv`) převede `python -m menza import-data` na kalibrovanou konfiguraci s původem
parametrů; postup je v [PRACOVNI_POSTUP.md](../docs/PRACOVNI_POSTUP.md), recept „Reálná data“. Ostatní odhadnuté parametry
(rozvrh, příchody, fronty) se zatím zapisují ručně do konfigurace. Zachovej původní měření a dokumentuj, jak z nich parametry vznikly.

Doložené počty studií a přijetí i pracovní populační model jsou popsány v
[NAVSTEVNOST_MENDELU.md](NAVSTEVNOST_MENDELU.md). Nejde o měření návštěvnosti.

## Příchody

`prichody_sablona.csv`: datum, začátek a konec intervalu, počet všech zájemců,
počet přijatých a odmítnutých, počet otevřených pokladen, kapacita linky, poznámka.
Zvol intervaly 1–5 minut. Počet zájemců má být součet přijatých a odmítnutých;
samotné počítání lidí, kteří zůstali ve frontě, podhodnotí poptávku.
Pro dvě návštěvy po přibližně 30 minutách uveď i to, která část špičky nebyla zachycena.
Z krátkého úseku bez dalších podkladů nelze určit poptávku celého sledovaného okna.

## Obsluha

`obsluha_sablona.csv`: anonymní pořadové ID, typ zdroje `tray_1`, `food_1` až `food_5`, `salad`, `drink`, `regular` nebo
`self`, čas začátku a konce vlastní obsluhy a její délka v sekundách.
Zaznamenej přibližně 20–30 pozorování na měřený typ obsluhy; čekání do doby obsluhy
nezahrnuj. Pokud samoobsluha není k dispozici, její dobu ponech jako označený
předpoklad a testuj více hodnot.

U pokladny měř celý interval od zahájení odbavení po uvolnění místa, včetně
manipulace s tácem, vážení a zaúčtování. U minutek zaznamenej případné samostatné
čekání. U tácků měř samotný odběr odděleně od čekání na uvolnění průchodu;
model zatím nemá prostorové blokování ani doplňování táců. Zaznamenej počet
aktivních odběrných míst, podíly voleb jídel a návštěv salátu a pití.

Prohlédni rozptyl a histogram. Rovnoměrné rozdělení není automatická volba:
minimální a maximální pozorování jsou u malého vzorku nejisté. Pro kladná
pravostranně zešikmená data zvaž lognormální rozdělení; pro přímou práci se vzorkem
`empirical`. S 20–30 hodnotami neprezentuj jedno zvolené rozdělení jako prokázané.
Empirické rozdělení nevytváří hodnoty za hranicemi naměřeného vzorku.

## Rozvrh

`rozvrh_sablona.csv`: zdrojový odkaz IS, datum platnosti, budova, konec výuky,
odhad počtu strávníků ze skupiny, odhad pravděpodobnosti účasti a poznámka.
Čas konce výuky převeď na minuty od otevření výdejny (11:00).
Počet zapsaných studentů není počet strávníků: odhad musí zahrnout účast ve výuce
i podíl lidí jdoucích do menzy. Zpoždění zahrnuje přesun z budovy.

## Odmítání a kontrola předpokladů

`fronty_sablona.csv`: čas, délka součtu front na tácy (`fronta_linka`), délka fronty před pokladnami,
počet odchodů od posledního záznamu a poznámka. Nezapočítávej právě obsluhované.
Poznamenej, zda jsou další fronty viditelné od vstupu a zda lidé reagují na obě.
Pokud ano, současné pravidlo odmítání pouze před tácy nemusí vystihovat realitu.

Podíl odmítnutých sám o sobě neurčuje jednoznačně práh. Hledej vztah mezi
aktuální délkou fronty a rozhodnutím odejít; jinak práh ponech jako nejistý
parametr citlivostní analýzy. V dokumentaci uveď chybějící údaje a rozsah nejistoty.

`stanoviste_sablona.csv` rozlišuje jednotlivá odběrná místa a jídla: datum, čas,
zdroj, čekající, obsluhovaní a otevřená kapacita. U front se počítají pouze
čekající. Tato šablona je také prázdná; neslouží jako náhrada měření.
