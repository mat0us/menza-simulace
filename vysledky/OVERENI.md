# Ověření M/M/c

Použit je stejný model pokladen jako v hlavních experimentech. Linka má nulovou dobu obsluhy, příchody jsou Poissonovy, doby platby exponenciální, odmítání vypnuté.

Zahřívání 500 min, měření 5000 min, 30 nezávislých opakování; čekání se měří pro osoby příchozí v měřicím okně a obsluha se dokončí i po jeho konci.

Kontrolní tolerance byla předem stanovena na maximum z 5% teoretického čekání a 4 standardních chyb průměru. Samotný 95% interval nemusí teorii obsáhnout v každém opakovaném experimentu.

| Model | Teorie [min] | Simulace [min] | 95% interval | Relativní chyba | Ověření |
|---|---:|---:|---|---:|---|
| M/M/1 | 1.16667 | 1.13985 | [1.10533; 1.17438] | -2.30% | OK |
| M/M/2 | 0.48039 | 0.49054 | [0.47390; 0.50718] | 2.11% | OK |
| M/M/4 | 0.17861 | 0.17921 | [0.17419; 0.18424] | 0.34% | OK |
