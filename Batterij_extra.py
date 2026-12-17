"""
Batterijsimulatie voor het scenario met extra PV-panelen.

Vergelijkt batterijen van 10 tot 500 kWh op afname, injectie en
zelfverbruik.
Aannames: C-rate 0,5, batterij start leeg.

Invoer:  Electricity.csv (kolom "Productie Extra [kWh]")
Uitvoer: overzichtstabel (.csv), staafgrafiek en maandoverzichten (.png),
         grafiek van de batterij-inhoud (op het scherm)
"""

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

################################# Batterijcapaciteiten in kWh; vergelijking van groottes
battery_sizes = [10, 20, 30, 50, 100, 200, 500]
battery_names = ["10", "20", "30", "50", "100", "200", "500"]

# c_rate 0.5 = batterij kan in 2 uur volledig laden/ontladen
# Laad- en ontlaadvermogen per batterij in W
c_rate = 0.5
battery_powers = [size * 1000 * c_rate for size in battery_sizes]
#################################


################################ Dataframe opbouwen om data uit te lezen
all_data = pd.read_csv(Path(__file__).parent / "Electricity.csv")

df = pd.DataFrame({
    "time": pd.to_datetime(all_data["start"]),
    "verbruik": all_data["Verbruik [kWh]"],
    "productie": all_data["Productie Extra [kWh]"],
})
df["power"] = (df["verbruik"] - df["productie"]) * 4000 # x 4000 omdat de data in kWh is en we het vermogen in W willen hebben
df["time_period"] = 900  # elke rij is een kwartier
###############################


############################### simulatie batterij
def simulate_battery(df, battery_size):
    last_energy_in_battery = 0
    last_total_energy_provided_by_battery = 0

    energy_in_battery = []
    energy_excess_to_grid = []
    energy_provided_by_battery = []
    total_energy_provided_by_battery = []

    for row in df.iterrows():
        # kijken naar de energie in de batterij om te bepalen hoeveel energie er in de batterij zit en hoeveel er naar het net gaat.
        this_energy_in_battery = row[1]["energy_battery"] + last_energy_in_battery
        #indien batterij vol, overschot naar net; indien batterij leeg, afname van net
        if this_energy_in_battery > battery_size:
            this_energy_excess_to_grid = this_energy_in_battery - battery_size
            this_energy_in_battery = battery_size

        # indien batterij leeg is kan deze het verbruik niet dekken, afname van het net
        elif this_energy_in_battery < 0:
            this_energy_excess_to_grid = this_energy_in_battery
            this_energy_in_battery = 0

        else:
            this_energy_excess_to_grid = 0

        energy_in_battery.append(this_energy_in_battery)
        energy_excess_to_grid.append(this_energy_excess_to_grid)

        # kijken of de batterij ontladen heeft en berekenen hoeveel energie er uit de batterij is gehaald
        if this_energy_in_battery < last_energy_in_battery:
            energy_provided_by_battery.append(last_energy_in_battery - this_energy_in_battery)
            last_total_energy_provided_by_battery = last_total_energy_provided_by_battery + last_energy_in_battery - this_energy_in_battery
            total_energy_provided_by_battery.append(last_total_energy_provided_by_battery)

        # als de batterij laadde of gelijk bleef, voeg je 0 toe en blijft het lopende totaal hetzelfde
        else:
            energy_provided_by_battery.append(0)
            total_energy_provided_by_battery.append(last_total_energy_provided_by_battery)

        last_energy_in_battery = this_energy_in_battery

    return energy_in_battery, energy_excess_to_grid, energy_provided_by_battery, total_energy_provided_by_battery
###############################


############################### simuleert elke batterijgroottte                                            
for size, name, p in zip(battery_sizes, battery_names, battery_powers):
    d = df[["power", "time_period"]].copy()

    # Vermogen beperkt tot wat de omvormer van deze batterij aankan
    d["power_battery"] = d["power"].clip(-p, p)
    d["power_excess"] = d["power"] - d["power_battery"]

    d["energy_battery"] = - d["time_period"] * d["power_battery"] / (60 * 60 * 1000)    # W naar kWh

    # Energie die door de vermogenslimiet altijd van/naar het net gaat (per batterij bewaard)
    df["energy_inverter_excess_" + name] = - d["time_period"] * d["power_excess"] / (60 * 60 * 1000)

    energy_in_battery, energy_excess_to_grid, energy_provided, total_energy_provided = simulate_battery(d, size)

    # resultaten van de simulatie in de dataframe zetten
    df["energy_in_battery_" + name] = energy_in_battery
    df["energy_excess_to_grid_" + name] = energy_excess_to_grid
    df["energy_provided_by_battery_" + name] = energy_provided
    df["total_energy_provided_by_battery_" + name] = total_energy_provided
###############################


###############################
# energie die van het net wordt afgenomen (negatief) of naar het net wordt geïnjecteerd (positief) zonder batterij
df["energy"] = - df["time_period"] * df["power"] / (60 * 60 * 1000)
without_battery = -df.loc[df["energy"] < 0, "energy"].sum()

bat_energy = []
grid_energy = []
for bat in battery_names:
    exc = df["energy_inverter_excess_" + bat]       # energie die niet in de batterij kan en dus naar het net gaat per batterij
    total_energy_inverter_excess = exc[exc < 0].sum()
    bat_energy.append(df["energy_provided_by_battery_" + bat].sum())
    grid_energy.append(-df.loc[df["energy_excess_to_grid_" + bat] < 0, "energy_excess_to_grid_" + bat].sum() - total_energy_inverter_excess)
total_energy = [bat_energy[i] + grid_energy[i] for i in range(len(bat_energy))]
###############################


############################### Vergelijkingen van afname, injectie en zelfverbruik in kWh voor elke batterijcapaciteit
total_verbruik = df["verbruik"].sum()
total_productie = df["productie"].sum()

labels = ["Zonder batterij"] + [n + " kWh" for n in battery_names]

# Zonder batterij
afname = [without_battery]
injectie = [df.loc[df["energy"] > 0, "energy"].sum()]

# Met batterij: injectie = overschot als batterij vol is + overschot boven de laadlimiet van de omvormer
for name, grid in zip(battery_names, grid_energy):
    col = "energy_excess_to_grid_" + name
    exc = df["energy_inverter_excess_" + name]
    afname.append(grid)
    injectie.append(df.loc[df[col] > 0, col].sum() + exc[exc > 0].sum())

zelfverbruik = [total_verbruik - a for a in afname]

summary = pd.DataFrame({
    "Afname Extra [kWh]": afname,
    "Injectie Extra [kWh]": injectie,
    "Zelfverbruik Extra [kWh]": zelfverbruik,
    "Zelfverbruiksgraad Extra [%]": [100 * z / total_productie for z in zelfverbruik],   # deel van productie dat zelf gebruikt wordt
    "Zelfvoorzieningsgraad Extra [%]": [100 * z / total_verbruik for z in zelfverbruik],  # deel van verbruik dat uit eigen productie komt
}, index=labels)
print("\n", summary.round(1).to_string())
summary.round(1).to_csv(Path(__file__).parent / "Afname_injectie_zelfverbruik met extra pv-panelen.csv")

# Gegroepeerde staafgrafiek, met telkens 3 staven per batterijcapaciteit: afname, injectie en zelfverbruik
x = range(len(labels))
w = 0.27
fig, ax = plt.subplots(figsize=(16, 9))
b1 = ax.bar([i - w for i in x], afname, w, label="Afname")
b2 = ax.bar(list(x), injectie, w, label="Injectie")
b3 = ax.bar([i + w for i in x], zelfverbruik, w, label="Zelfverbruik")
ax.bar_label(b1, fmt="%.0f")
ax.bar_label(b2, fmt="%.0f")
ax.bar_label(b3, labels=[f"{z:.0f}\n({100 * z / total_productie:.1f}%)" for z in zelfverbruik])
ax.set_xticks(list(x))
ax.set_xticklabels(labels)
ax.set_ylabel("Energie [kWh]")
ax.set_title("Afname, injectie en zelfverbruik zonder en met batterij met extra PV-panelen")
ax.legend()
fig.tight_layout()
fig.savefig(Path(__file__).parent / "Afname_injectie_zelfverbruik met extra pv-panelen.png", dpi=150)
###############################


############################### Jaaroverzicht per maand: afname, injectie, zelfverbruik, batterij en PV-productie
te_plotten = None       #[] = niks plotten, ["naam1", "naam2"] = enkel deze namen plotten, None = alles plotten

nul = pd.Series(0.0, index=df.index)

net = {"Zonder batterij": (df["energy"], nul)}
for n in battery_names:                             # netto uitwisseling met het net en batterijgebruik per batterijcapaciteit
    net[n + " kWh"] = (df["energy_excess_to_grid_" + n] + df["energy_inverter_excess_" + n],
                       df["energy_provided_by_battery_" + n])

for naam, (x, bat) in net.items():
    if te_plotten is not None and naam not in te_plotten:       # kijken of we deze batterijcapaciteit willen plotten, anders overslaan
        continue
    maandoverzicht = pd.DataFrame({"afname": (-x).clip(lower=0), "injectie": x.clip(lower=0), "batterij": bat,      # teken omdraaiing indien negatief
                      "verbruik": df["verbruik"], "productie": df["productie"]})
    maandoverzicht.index = df["time"]
    maandoverzicht = maandoverzicht.resample("MS").sum()
    maandoverzicht["zelfverbruik"] = maandoverzicht["verbruik"] - maandoverzicht["afname"]
    maandoverzicht.index = maandoverzicht.index.strftime("%b")
         
    ax = maandoverzicht[["afname", "injectie", "zelfverbruik", "batterij", "productie"]].plot(kind="bar", figsize=(16, 9))
    # ax.set_xticklabels(maandoverzicht.index.strftime("%b"), rotation=0)
    ax.set_ylabel("Energie [kWh]")
    ax.set_title(f"Afname, injectie, zelfverbruik, batterij en PV-productie per maand ({naam} met extra PV-panelen)")
    ax.grid(axis="y")
    for c in ax.containers:     # elke reeks staven zijn een "container" en we willen de labels van elke staaf in de container tonen
        ax.bar_label(c, fmt="%.0f", fontsize=7, rotation=90, padding=2)
    ax.figure.tight_layout()
    ax.figure.savefig(Path(__file__).parent / f"Maandoverzicht {naam} met extra pv-panelen.png", dpi=150)
###############################


############################### Plotten van batterij-inhoud, keuze uit hele jaar, per maand, per dag, per uur
d = df.set_index("time")

def toon_batterij(dag, uur=None, naam="50", plot=True): # je kiest een dag (YYYY-MM-DD) of een maand (YYYY-MM) en eventueel een uur (0-23) en de naam van de batterijcapaciteit,
                                                        # en of je een grafiek wil plotten of enkel de tabel wil zien
    kol = "energy_in_battery_" + naam
    sel = d.loc[dag] if uur is None else d.loc[f"{dag} {uur:02d}"]

    if plot:
        fig, ax = plt.subplots(figsize=(12, 5))
        sel["verbruik"].plot(ax=ax, label="Verbruik [kWh/kwartier]", color="tab:blue")
        ax.set_ylabel("Energie per kwartier [kWh]")
        ax.grid()

        ax2 = ax.twinx() # 2e y-as voor dezelfde x-as
        sel[kol].plot(ax=ax2, label="Batterij-inhoud [kWh]", color="tab:green", linestyle="--")
        ax2.set_ylabel("Batterij [kWh]")

        # legenda's van beide assen samenvoegen
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, loc="upper left")

        ax.set_title(f"Batterij {naam} kWh op {dag}" + (f" om {uur:02d}u" if uur is not None else ""))

toon_batterij("2025-06", naam="500")             # # toont een hele maand (hier juni 2025) met grafiek, aan te passen naar dag of uur door de functie aan te roepen met andere parameters zoals hieronder
# toon_batterij("2025-07-15", uur=14, naam="500")     # enkel dat uur
# toon_batterij("2025-07-15", naam="500", plot=False) # enkel tabel
###############################

plt.show()
