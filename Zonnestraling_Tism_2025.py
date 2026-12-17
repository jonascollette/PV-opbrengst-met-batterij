"""
Zonnestraling op de PV-vlakken voor Tism Bree (2025).

Haalt NASA POWER-data op (straling, temperatuur, wind) en berekent de
straling op vier vlakken: plat dak, luifel, dak NO en dak ZW.

Invoer:  NASA POWER
Uitvoer: Radiation_Tism_2025.csv, poa_dak.csv, poa_luifel.csv,
         poa_dak_NO.csv, poa_dak_ZW.csv
"""

import pandas as pd
import pvlib
from pvlib.location import Location
from pathlib import Path

location = Location(latitude=51.135, longitude=5.600, tz='Europe/Brussels', altitude=63, name='Tism Bree')
latitude=51.135 
longitude=5.600
startyear = "2025-01-01"
endyear = "2025-12-31"

# surface parameters, tilt = hoek met het dak, azimuth = hoek met het zuiden, 180 = zuiden, 90 = oosten, 270 = westen
surface_tilt_dak=13
surface_azimuth_dak=180-41

surface_tilt_luifel=15
surface_azimuth_luifel=180-41

nasa, meta = pvlib.iotools.get_nasa_power(latitude, longitude, startyear, endyear, map_variables=True)      # gebruiken maken van de NASA POWER data voor het berekenen van de zonnestraling op een oppervlak en ophalen van de luchttemperatuur en windsnelheid
# De variabelen die worden opgehaald zijn: de directe normale straling (DNI), globale horizontale straling (GHI), diffuse horizontale straling (DHI), luchttemperatuur en windsnelheid.

nasa.to_csv(Path(__file__).parent / "Radiation_Tism_2025.csv")

solarpos = location.get_solarposition(times=nasa.index)     # berekenen van de positie van de zon op basis van de locatie en tijd; zenith = hoek tussen de zon en het punt recht boven je, azimuth = kompasrichting van de zon

poa_dak = pvlib.irradiance.get_total_irradiance(surface_tilt=surface_tilt_dak, surface_azimuth=surface_azimuth_dak,      #uitgelegde parameters geven uiteindelijk de totale straling op het oppervlak van het dak en de luifel
                         solar_zenith=solarpos.apparent_zenith, solar_azimuth=solarpos.azimuth,
                         dni=nasa["dni"], ghi=nasa["ghi"], dhi=nasa["dhi"])

poa_luifel = pvlib.irradiance.get_total_irradiance(surface_tilt=surface_tilt_luifel, surface_azimuth=surface_azimuth_luifel,
                         solar_zenith=solarpos.apparent_zenith, solar_azimuth=solarpos.azimuth,
                         dni=nasa["dni"], ghi=nasa["ghi"], dhi=nasa["dhi"])

poa_dak = poa_dak.join(nasa[["temp_air", "wind_speed"]])
poa_luifel = poa_luifel.join(nasa[["temp_air", "wind_speed"]])
###############################
###############################     toevoegen van de totale diffuse straling,globale straling en de luchttemperatuur en windsnelheid aan de dataframes van het dak en de luifel
poa_dak["poa_diffuse"] = poa_dak["poa_sky_diffuse"] + poa_dak["poa_ground_diffuse"]
poa_dak["poa_global"] = poa_dak["poa_diffuse"] + poa_dak["poa_direct"]

poa_luifel["poa_diffuse"] = poa_luifel["poa_sky_diffuse"] + poa_luifel["poa_ground_diffuse"]
poa_luifel["poa_global"] = poa_luifel["poa_diffuse"] + poa_luifel["poa_direct"]

poa_dak["temp_air"] = nasa["temp_air"]
poa_luifel["wind_speed"] = nasa["wind_speed"]

poa_dak.to_csv(Path(__file__).parent / "poa_dak.csv")
poa_luifel.to_csv(Path(__file__).parent / "poa_luifel.csv")
###############################


############################### idem hiervoor maar voor alternatieve situatie: andere windrichtingen
surface_tilt_NO= 10
surface_azimuth_NO = 180-41-90

surface_tilt_ZW = 10
surface_azimuth_ZW = 180-41+90

poa_dak_NO = pvlib.irradiance.get_total_irradiance(surface_tilt=surface_tilt_NO, surface_azimuth=surface_azimuth_NO,
                         solar_zenith=solarpos.apparent_zenith, solar_azimuth=solarpos.azimuth,
                         dni=nasa["dni"], ghi=nasa["ghi"], dhi=nasa["dhi"])

poa_dak_ZW = pvlib.irradiance.get_total_irradiance(surface_tilt=surface_tilt_ZW, surface_azimuth=surface_azimuth_ZW,
                         solar_zenith=solarpos.apparent_zenith, solar_azimuth=solarpos.azimuth,
                         dni=nasa["dni"], ghi=nasa["ghi"], dhi=nasa["dhi"])

poa_dak_NO.join(nasa[["temp_air", "wind_speed"]])
poa_dak_ZW.join(nasa[["temp_air", "wind_speed"]])
###############################
###############################
poa_dak_NO["poa_diffuse"] = poa_dak_NO["poa_sky_diffuse"] + poa_dak_NO["poa_ground_diffuse"]
poa_dak_NO["poa_global"] = poa_dak_NO["poa_diffuse"] + poa_dak_NO["poa_direct"]

poa_dak_ZW["poa_diffuse"] = poa_dak_ZW["poa_sky_diffuse"] + poa_dak_ZW["poa_ground_diffuse"]
poa_dak_ZW["poa_global"] = poa_dak_ZW["poa_diffuse"] + poa_dak_ZW["poa_direct"]

poa_dak_NO["temp_air"] = nasa["temp_air"]
poa_dak_NO["wind_speed"] = nasa["wind_speed"]

poa_dak_ZW["temp_air"] = nasa["temp_air"]
poa_dak_ZW["wind_speed"] = nasa["wind_speed"]

poa_dak_NO.to_csv(Path(__file__).parent / "poa_dak_NO.csv")
poa_dak_ZW.to_csv(Path(__file__).parent / "poa_dak_ZW.csv")
###############################
