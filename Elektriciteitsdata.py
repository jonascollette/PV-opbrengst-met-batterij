from pathlib import Path
import pandas as pd

############################### Data inladen, gekregen gegevens gebouw en simulatie PV-productie
electriciteit = pd.read_csv(Path(__file__).parent / "Enkel_actief_2025.csv")
Simulatie_ProductiePV = pd.read_csv(Path(__file__).parent / "PV opbrengst python simulatie.csv")
Simulatie_ProductiePV_extra = pd.read_csv(Path(__file__).parent / "PV opbrengst python simulatie extra.csv")
Simulatie_ProductiePV_extra_EastWest = pd.read_csv(Path(__file__).parent / "PV opbrengst python simulatie extra EastWest.csv")

p_kwartier = (Simulatie_ProductiePV["p_mp"]     # kwartier data voor de productie van de PV-installatie  aangezien zonnestralingsdata ook per uur is, 
                                                # wordt de productie per uur berekend en vervolgens herhaald voor elk kwartier van dat uur
              .repeat(4)                    
              .reset_index(drop=True)       
              * 0.25 / 1000) 

p_kwartier_extra = (Simulatie_ProductiePV_extra["p_mp"]
              .repeat(4)                    
              .reset_index(drop=True)       
              * 0.25 / 1000)

p_kwartier_extra_EastWest = (Simulatie_ProductiePV_extra_EastWest["p_mp"]
              .repeat(4)                    
              .reset_index(drop=True)       
              * 0.25 / 1000)
###############################

############################### Dataframe opbouwen voor alle data van 2025
Electricity = pd.DataFrame()
Electricity["start"] = electriciteit["start"]
Electricity["Verbruik [kWh]"] = electriciteit["Productie [kWh]"] + electriciteit["Afname [kWh]"] - electriciteit["Injectie [kWh]"]
Electricity["Productie [kWh]"] = p_kwartier
netto = Electricity["Verbruik [kWh]"] - Electricity["Productie [kWh]"]
Electricity["Afname [kWh]"]   = netto.clip(lower=0)                         # splitst het netto verschil per kwartier in twee kolommen, afname en injectie, die allebei positief zijn.
Electricity["Injectie [kWh]"] = (-netto).clip(lower=0)


Electricity["Productie Extra [kWh]"] = p_kwartier_extra
netto_extra = Electricity["Verbruik [kWh]"] - Electricity["Productie Extra [kWh]"]
Electricity["Afname Extra [kWh]"]   = netto_extra.clip(lower=0)
Electricity["Injectie Extra [kWh]"] = (-netto_extra).clip(lower=0)


Electricity["Productie Extra EastWest [kWh]"] = p_kwartier_extra_EastWest
netto_extra_EastWest = Electricity["Verbruik [kWh]"] - Electricity["Productie Extra EastWest [kWh]"]
Electricity["Afname Extra EastWest [kWh]"]   = netto_extra_EastWest.clip(lower=0)
Electricity["Injectie Extra EastWest [kWh]"] = (-netto_extra_EastWest).clip(lower=0)

Electricity.to_csv(Path(__file__).parent / "Electricity.csv")
###############################
