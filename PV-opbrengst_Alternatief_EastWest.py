"""
Alternatief ontwerp met het plat dak in noordoost-zuidwestopstelling.

469 panelen richting NO en 469 richting ZW (265 Wp, helling 10 graden),
plus de 96 bestaande panelen op de luifel.
Berekent het AC-vermogen met 0,83 als factor voor systeemverliezen.

Invoer:  poa_luifel.csv, poa_dak_NO.csv, poa_dak_ZW.csv
Uitvoer: PV opbrengst python simulatie alternatief EastWest.csv en twee
         grafieken (.png)
"""

import pvlib  #Om de simulatie van de PV-installatie uit te voeren
import pandas as pd #Om de dataframes te gebruiken voor de simulatie
import matplotlib.pyplot as plt #Om de resultaten te plotten (moest eerstegedownload worden met pip install matplotlib)

#Haal een aantal libraries op die nodig zijn voor de simulatie
from pvlib.location import Location
from pvlib.pvsystem import PVSystem, Array, FixedMount
from pvlib.temperature import TEMPERATURE_MODEL_PARAMETERS
from pathlib import Path

############################### instralingsdata plat dak en luifel ophalen uit csv-bestanden
location = Location(latitude=51.135, longitude=5.600, tz='Europe/Brussels', altitude=63, name='Tism Bree')
start = "2025-01-01 00:00"
end = "2025-12-31 23:00"

poa_luifel = pd.read_csv(Path(__file__).parent /"poa_luifel.csv", index_col=0, parse_dates=True)
poa_luifel = poa_luifel.loc[start:end]

poa_dak_NO = pd.read_csv(Path(__file__).parent /"poa_dak_NO.csv", index_col=0, parse_dates=True)
poa_dak_NO = poa_dak_NO.loc[start:end]

poa_dak_ZW = pd.read_csv(Path(__file__).parent /"poa_dak_ZW.csv", index_col=0, parse_dates=True)
poa_dak_ZW = poa_dak_ZW.loc[start:end]
###############################


############################### Zonnepositie en invalshoek op module, berekening van effectieve instraling en celtemperatuur, aoi = angle of incidence, iam = incidence angle modifier
solarpos = location.get_solarposition(times=poa_luifel.index)
solarpos.index = poa_luifel.index

surface_tilt_luifel=15
surface_azimuth_luifel=180-41 

surface_tilt_NO = 10
surface_azimuth_NO = 180-41-90

surface_tilt_ZW = 10
surface_azimuth_ZW = 180-41+90

aoi_luifel = pvlib.irradiance.aoi(surface_tilt_luifel, surface_azimuth_luifel, solarpos.apparent_zenith, solarpos.azimuth)
iam_luifel = pvlib.iam.ashrae(aoi_luifel)
effective_irradiance_luifel = poa_luifel["poa_direct"] * iam_luifel + poa_luifel["poa_diffuse"]
temp_cell_luifel = pvlib.temperature.faiman(poa_luifel["poa_global"], poa_luifel["temp_air"], poa_luifel["wind_speed"])

aoi_dak_NO = pvlib.irradiance.aoi(surface_tilt_NO, surface_azimuth_NO, solarpos.apparent_zenith, solarpos.azimuth)
iam_dak_NO = pvlib.iam.ashrae(aoi_dak_NO)
effective_irradiance_NO = poa_dak_NO["poa_direct"] * iam_dak_NO + poa_dak_NO["poa_diffuse"]
temp_cell_NO = pvlib.temperature.faiman(poa_dak_NO["poa_global"], poa_dak_NO["temp_air"], poa_dak_NO["wind_speed"])

aoi_dak_ZW = pvlib.irradiance.aoi(surface_tilt_ZW, surface_azimuth_ZW, solarpos.apparent_zenith, solarpos.azimuth)
iam_dak_ZW = pvlib.iam.ashrae(aoi_dak_ZW)
effective_irradiance_ZW = poa_dak_ZW["poa_direct"] * iam_dak_ZW + poa_dak_ZW["poa_diffuse"]
temp_cell_ZW = pvlib.temperature.faiman(poa_dak_ZW["poa_global"], poa_dak_ZW["temp_air"], poa_dak_ZW["wind_speed"])
###############################


############################### definiëren van module omdat we 2 verschillende modules hebben in het project; dit maakt het makkelijker later om cec parameters te berekenen
# I_L_ref = lichtstroom bij referentieomstandigheden, I_o_ref = reverse saturatie stroom bij referentieomstandigheden, R_s = seriesweerstand, 
# R_sh_ref = shuntweerstand bij referentieomstandigheden, a_ref = diode factor bij referentieomstandigheden, Adjust = aanpassing van de diode factor voor temperatuurveranderingen

#celltype = "multiSi" of "monoSi", v_mp = voltage at maximum power point, i_mp = current at maximum power point, v_oc = open circuit voltage, i_sc = short circuit current, alpha_sc = temperature coefficient of short circuit current, 
#beta_voc = temperature coefficient of open circuit voltage, gamma_pdc = temperature coefficient of power, cells_in_series = number of cells in series, temp_ref = reference temperature (default is 25°C)

def fit_module(celltype, v_mp, i_mp, v_oc, i_sc, alpha_sc, beta_voc, gamma_pdc, cells_in_series, temp_ref=25):
    I_L_ref, I_o_ref, R_s, R_sh_ref, a_ref, Adjust = pvlib.ivtools.sdm.fit_cec_sam(
        celltype=celltype, v_mp=v_mp, i_mp=i_mp, v_oc=v_oc, i_sc=i_sc,
        alpha_sc=alpha_sc, beta_voc=beta_voc, gamma_pmp=gamma_pdc,
        cells_in_series=cells_in_series, temp_ref=temp_ref)
    return dict(a_ref=a_ref, I_L_ref=I_L_ref, I_o_ref=I_o_ref, R_s=R_s,
                R_sh_ref=R_sh_ref, Adjust=Adjust, alpha_sc=alpha_sc,
                beta_voc=beta_voc, gamma_pmp=gamma_pdc,
                cells_in_series=cells_in_series, temp_ref=temp_ref)
###############################


############################### module parameters uit datasheet; berekening van CEC parameters met een single diode model en mpp voor bijhorende modules; mpp = maximum power point
params_luifel = fit_module("monoSi", 38.45, 10.28, 47.1, 10.48, 0.0005*10.48, -0.0029*47.1, -0.37, 144)
cec_params_luifel = pvlib.pvsystem.calcparams_cec(
    effective_irradiance_luifel,
    temp_cell_luifel,
    params_luifel['alpha_sc'],
    params_luifel['a_ref'],
    params_luifel['I_L_ref'],
    params_luifel['I_o_ref'],
    params_luifel['R_sh_ref'],
    params_luifel['R_s'],
    params_luifel['Adjust']
)
mpp_luifel = pvlib.pvsystem.max_power_point(*cec_params_luifel, method='newton')

params_NO = fit_module("multiSi", 30.5, 8.69, 37.8, 9.01, 0.00045*9.01, -0.00292*37.8, -0.408, 60) # Panelen dak idem origineel project maar richting NO en ZW
cec_params_NO = pvlib.pvsystem.calcparams_cec(
    effective_irradiance_NO,
    temp_cell_NO,
    params_NO['alpha_sc'],
    params_NO['a_ref'],
    params_NO['I_L_ref'],
    params_NO['I_o_ref'],
    params_NO['R_sh_ref'],
    params_NO['R_s'],
    params_NO['Adjust']
    )
mpp_NO = pvlib.pvsystem.max_power_point(*cec_params_NO, method='newton')

params_ZW = fit_module("multiSi", 30.5, 8.69, 37.8, 9.01, 0.00045*9.01, -0.00292*37.8, -0.408, 60)
cec_params_ZW = pvlib.pvsystem.calcparams_cec(
    effective_irradiance_ZW,
    temp_cell_ZW,
    params_ZW['alpha_sc'],
    params_ZW['a_ref'],
    params_ZW['I_L_ref'],
    params_ZW['I_o_ref'],
    params_ZW['R_sh_ref'],
    params_ZW['R_s'],
    params_ZW['Adjust']
    )
mpp_ZW = pvlib.pvsystem.max_power_point(*cec_params_ZW, method='newton')
###############################


############################### omvormer parameters; pdc0 = maximum DC power, eta_inv_nom = nominal inverter efficiency, eta_inv_ref = reference inverter efficiency
#Fronius SYMO 10.0-3M
inverter_luifel = {
    'pdc0': 15000,
    'eta_inv_nom': 0.978,
    'eta_inv_ref': 0.9637
}

#SH25T
inverter_1 = {
    'pdc0': 50000,
    'eta_inv_nom': 0.982,
    'eta_inv_ref': 0.9637
}

#SG40CX
inverter_2 = {
    'pdc0': 44000,
    'eta_inv_nom': 0.986,
    'eta_inv_ref': 0.9637
}
###############################


############################### dc power schalen naar totaal aantal panelen per omvormer met: mpp van 1 paneel * #omvormers * #strings * #panelen/string
PDC_omvormer_luifel = mpp_luifel * 3 * 4 * 8
PDC_omvormer_NO1 = mpp_NO * 361
PDC_omvormer_NO2 = mpp_NO * 108
PDC_omvormer_ZW1 = mpp_ZW * 361
PDC_omvormer_ZW2 = mpp_ZW * 108
###############################


############################### DC naar AC omzetting met pvwatts model
results_ac_deel1 = pvlib.inverter.pvwatts(pdc=PDC_omvormer_luifel.p_mp, pdc0=15000*3, eta_inv_nom=0.978, eta_inv_ref=0.9637)
results_ac_deel2 = pvlib.inverter.pvwatts(pdc=PDC_omvormer_NO1.p_mp, pdc0=44000*2, eta_inv_nom=0.986, eta_inv_ref=0.9637) + pvlib.inverter.pvwatts(pdc=PDC_omvormer_NO2.p_mp, pdc0=50000, eta_inv_nom=0.982, eta_inv_ref=0.9637)
results_ac_deel3 = pvlib.inverter.pvwatts(pdc=PDC_omvormer_ZW1.p_mp, pdc0=44000*2, eta_inv_nom=0.986, eta_inv_ref=0.9637) + pvlib.inverter.pvwatts(pdc=PDC_omvormer_ZW2.p_mp, pdc0=50000, eta_inv_nom=0.982, eta_inv_ref=0.9637)
results_ac_totaal = results_ac_deel1 + results_ac_deel2 + results_ac_deel3
systeemverliezen = 0.83   # vuil, veroudering, etc.
results_ac_totaal = results_ac_totaal * systeemverliezen
results_ac_totaal.to_csv(Path(__file__).parent /"PV opbrengst python simulatie alternatief EastWest.csv")
###############################


############################### plotten ac-output zowel per uur als per maand, ook mogelijk in bar chart
fig, ax = plt.subplots()

results_ac_totaal.plot(label="Totale zonne-opbrengst Tism 2025 EastWest (AC)", ax=ax)
# results_ac_deel1.plot(label="AC-vermogen luifel", ax=ax)
# results_ac_deel2.plot(label="AC-vermogen pv-panelen NO", ax=ax)
# results_ac_deel3.plot(label="AC-vermogen pv-panelen ZW", ax=ax)
plt.grid()
plt.legend()
plt.ylabel("Output [W]")
fig.savefig(Path(__file__).parent / "Zonne-opbrengst Tism 2025 alternatief EastWest.png", dpi=150)

maand_kwh = results_ac_totaal.resample("MS").sum() / 1000
fig, ax = plt.subplots(figsize=(12, 6))
maand_kwh.plot(label="Totale zonne-opbrengst Tism 2025 (AC) EastWest", ax=ax)
# maand_kwh.plot(kind="bar", label="Totale zonne-opbrengst Tism 2025 (AC)", ax=ax)


plt.legend()
plt.ylabel("Output [W]")
plt.grid()
fig.savefig(Path(__file__).parent / "Zonne-opbrengst Tism 2025 per maand alternatief EastWest.png", dpi=150)
plt.show()
###############################
