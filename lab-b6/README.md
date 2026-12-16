# 4 i rad :D

## Beskrivning
Vi valde temat brädspel så vi har gjort en terminalbaserad version av brädspelet 4 i rad. Så två spelare turas om att lägga en bricka i en column tills en har fått 4 i rad. 

## Köra och testa
```bash
# Kör programmet
uv run python main.py

# Kör pytest-testerna
uv run pytest -v

# Kör doctest fil för fil (fungerar även i Windows cmd)
uv run python -m doctest boardgame_starter.py -v
```

## Moduler
- `main.py` – startfil: [ansvar]
- `boardgame_starter.py` – Modulen skapar spelplan och spelets tillstånd. Den håller koll på alla drag, vems tur det är, om någon vunnit osv. Här finns också funktion för att släppa en bricka och formatera spelplanen
- `check_for_win_algoritmer.py` - I den här modulen ligger alla algoritmer för att kontrollera vinst på alla olika sätt. Vertikalt, horisontellt eller på två diagonaler. Den tittar också om det är oavgjort.
- `io_utils.py` - Modulen hanterar sparning av spel tillstånd till json-filer samt inläsning av json-filer till speltillstånd.

## Våra tillägg

- Anpassningsbara spelregler: Man kan som spelare välja storlek på brädet (col och row) samt även välja hur många brickor som behövs i rad för att vinna. - Testas i test_check_for_win_algoritmer.py
- Ångra drag: Precis efter man skrivit in sitt drag har man möjlighet att ångra det, draget läggs inte till i brädet och samma spelare får välja nytt drag igen. - Har vi något som testar det???