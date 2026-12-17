 PV-installatie en batterijsimulatie 2025

Python-scripts voor ons bachelorproject over de bestaande PV-installatie op een gebouw.

De scripts doen vier dingen:

1. De zonne-instraling op de daken berekenen uit NASA POWER-data.

2. De PV-opbrengst simuleren met `pvlib` voor de huidige installatie en voor drie uitbreidingsscenario's:
   - **Huidig**: de huidige installatie.
   - **Extra**: nieuwe panelen bijleggen in dezelfde richting als de huidige panelen.
   - **Extra EastWest**: nieuwe panelen bijleggen richting noordoost en zuidwest.
   - **Alternatief EastWest**: een dak met panelen van hetzelfde type, maar volledig gelegd richting noordoost en zuidwest.
   
3. Nieuw dataframe opstellen voor elektriciteitsdata voor batterij.

4. Het effect van een batterij (10 tot 500 kWh) doorrekenen op afname, injectie en zelfverbruik.
   - Batterijen zijn enkel gesimuleerd voor de eerste drie situaties (Huidig, Extra en Extra EastWest).

5. Terugverdientijden berekenen van extra panelen en batterijen.
