"""
Terugverdientijd (TV) van batterij en extra PV-panelen voor Huidig, Extra en Extra EastWest.

Invoer:  overzichtstabellen (.csv) van Batterij.py, Batterij_extra.py en Batterij_extra EastWest.py
         (afname en injectie in kWh per jaar, zonder batterij en met batterijen van 10 tot 500 kWh)
Uitvoer: Terugverdientijden.csv       (batterij en samen, per scenario en batterijgrootte)
         Terugverdientijden PV.csv    (enkel de extra panelen)
         3 grafieken (.png): batterij, samen en enkel extra panelen

Er worden drie terugverdientijden berekend:
 - batterij:      enkel de batterij, t.o.v. hetzelfde scenario zonder batterij
 - samen:         extra panelen + batterij, t.o.v. de huidige installatie zonder batterij
 - enkel panelen: enkel de extra panelen, t.o.v. de huidige installatie zonder batterij

Terugverdientijd [jaar] = investering [€] / besparing [€/jaar]
Elke terugverdientijd wordt berekend voor de laagste prijs, de hoogste prijs en het gemiddelde daarvan.
"""

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

################################# Instellingen
battery_sizes = [10, 20, 30, 50, 100, 200, 500]     # in kWh

# Energieprijzen
prijs_afname = 0.1470     # €/kWh (excl. btw)
prijs_injectie = 0.0727     # €/kWh (excl. btw)

# Investering batterij in € (excl. btw) per capaciteit in kWh: (laagste prijs, hoogste prijs) uit de prijsstudie
investering = {10: (7000, 10000), 20: (11500, 16000), 30: (16500, 22500), 50: (25000, 35000),
               100: (45000, 65000), 200: (78000, 112000), 500: (165000, 235000)}       # 200 en 500 kWh zijn extrapolaties van de trend van 10 tot 100 kWh

# Investering extra PV-panelen in € (excl. btw) per scenario: (laagste prijs, hoogste prijs) = aantal panelen x prijs per paneel
# Huidig = 0 want die panelen liggen er al
investering_pv = {"Huidig": (0, 0), "Extra": (0.55*590*125,0.85*590*125), "Extra EastWest": (0.5*590*208, 0.75*590*208)}

# Overzichtstabellen die de batterijscripts aanmaken (moeten in dezelfde map staan als dit script)
bestanden = {"Huidig": "Afname_injectie_zelfverbruik.csv",
             "Extra": "Afname_injectie_zelfverbruik met extra pv-panelen.csv",
             "Extra EastWest": "Afname_injectie_zelfverbruik met extra EastWest pv-modules.csv"}

map_ = Path(__file__).parent
#################################


############################### Afname en injectie inlezen
# In elke tabel is rij 0 "Zonder batterij", daarna volgen de batterijen van 10 tot 500 kWh (zelfde volgorde als battery_sizes)
tabellen = {s: pd.read_csv(map_ / f, index_col=0) for s, f in bestanden.items()}

# De kolomnamen verschillen per scenario ("Afname [kWh]", "Afname Extra [kWh]", ...), daarom zoeken we de kolom die met "Afname"/"Injectie" begint
afname = {s: t[[c for c in t.columns if c.startswith("Afname")][0]].to_list() for s, t in tabellen.items()}
injectie = {s: t[[c for c in t.columns if c.startswith("Injectie")][0]].to_list() for s, t in tabellen.items()}
###############################


############################### Terugverdientijd van batterij en van panelen + batterij samen
rijen = []
for s in bestanden:
    for i, size in enumerate(battery_sizes, start=1):       # i=1: index 0 is "Zonder batterij"
        laag, hoog = investering[size]                      # investering batterij
        pv_laag, pv_hoog = investering_pv[s]                # investering extra panelen van dit scenario

        # Besparing per jaar = minder afname x afnameprijs - minder injectie x injectieprijs
        # (een batterij verkoopt minder aan het net, dat is een verlies dat van de besparing afgaat)
        # batterij: vergeleken met hetzelfde scenario zonder batterij
        bat = (afname[s][0] - afname[s][i]) * prijs_afname - (injectie[s][0] - injectie[s][i]) * prijs_injectie
        # samen: vergeleken met de huidige installatie zonder batterij, dus inclusief wat de extra panelen opleveren
        samen = (afname["Huidig"][0] - afname[s][i]) * prijs_afname - (injectie["Huidig"][0] - injectie[s][i]) * prijs_injectie

        rijen.append({"Scenario": s, "Capaciteit [kWh]": size,
                      "Besparing batterij [€/jaar]": bat,
                      "TV batterij laag [jaar]": laag / bat,
                      "TV batterij hoog [jaar]": hoog / bat,
                      "TV batterij gemiddeld [jaar]": (laag + hoog) / 2 / bat,
                      "Besparing samen [€/jaar]": samen,
                      # bij samen telt de investering van de panelen mee
                      "TV samen laag [jaar]": (pv_laag + laag) / samen,
                      "TV samen hoog [jaar]": (pv_hoog + hoog) / samen,
                      "TV samen gemiddeld [jaar]": (pv_laag + pv_hoog + laag + hoog) / 2 / samen})

terugverdien = pd.DataFrame(rijen).set_index(["Scenario", "Capaciteit [kWh]"]).round(1)
print("\n", terugverdien.to_string())
terugverdien.to_csv(map_ / "Terugverdientijden.csv")
###############################


############################### Terugverdientijd van enkel de extra panelen
# Zonder batterij, dus index 0 van afname en injectie. Niet afhankelijk van de batterijgrootte.
pv_rijen = []
for s in ["Extra", "Extra EastWest"]:
    pv_laag, pv_hoog = investering_pv[s]
    besparing = (afname["Huidig"][0] - afname[s][0]) * prijs_afname - (injectie["Huidig"][0] - injectie[s][0]) * prijs_injectie
    pv_rijen.append({"Scenario": s, "Besparing [€/jaar]": besparing,
                     "TV laag [jaar]": pv_laag / besparing,
                     "TV hoog [jaar]": pv_hoog / besparing,
                     "TV gemiddeld [jaar]": (pv_laag + pv_hoog) / 2 / besparing})

terugverdien_pv = pd.DataFrame(pv_rijen).set_index("Scenario").round(1)
print("\n Enkel extra panelen:\n", terugverdien_pv.to_string())
terugverdien_pv.to_csv(map_ / "Terugverdientijden PV.csv")
###############################


############################### Grafieken
# Grafiek 1 en 2: terugverdientijd per batterijcapaciteit, voor elk scenario een lijn
# lijn = gemiddelde van laagste en hoogste prijs, gekleurde zone = bereik tussen laagste en hoogste prijs
x = range(len(battery_sizes))       # positie van elke capaciteit op de x-as
for soort in ["batterij", "samen"]:
    fig, ax = plt.subplots(figsize=(9, 6))
    for s in bestanden:
        t = terugverdien.loc[s]
        lijn = ax.plot(x, t[f"TV {soort} gemiddeld [jaar]"], marker="o", label=s)
        ax.fill_between(x, t[f"TV {soort} laag [jaar]"], t[f"TV {soort} hoog [jaar]"], color=lijn[0].get_color(), alpha=0.15)
    ax.set(xticks=x, xticklabels=battery_sizes, xlabel="Batterijcapaciteit [kWh]", ylabel="Terugverdientijd [jaar]", title="Terugverdientijd: " + soort)   # elke capaciteit op gelijke afstand, met exact zijn waarde als label
    ax.grid()
    ax.legend()
    fig.tight_layout()
    fig.savefig(map_ / f"Terugverdientijd {soort}.png", dpi=150)

# Grafiek 3: terugverdientijd van enkel de extra panelen
# staaf = gemiddelde van laagste en hoogste prijs, verticale lijn = bereik tussen laagste en hoogste prijs
fig, ax = plt.subplots(figsize=(9, 6))
tpv = terugverdien_pv
staven = ax.bar(tpv.index, tpv["TV gemiddeld [jaar]"], color=["tab:orange", "tab:green"], alpha=0.6,
                yerr=[tpv["TV gemiddeld [jaar]"] - tpv["TV laag [jaar]"],       # lengte van de lijn onder de staaf
                      tpv["TV hoog [jaar]"] - tpv["TV gemiddeld [jaar]"]],
                capsize=8)
ax.bar_label(staven, fmt="%.1f", padding=4)
ax.set(ylabel="Terugverdientijd [jaar]", title="Terugverdientijd: enkel extra panelen")
ax.grid(axis="y")
fig.tight_layout()
fig.savefig(map_ / "Terugverdientijd enkel extra panelen.png", dpi=150)
###############################

plt.show()