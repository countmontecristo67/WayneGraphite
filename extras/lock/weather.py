"""Write an optional approximate Open-Meteo forecast for the lock screen."""
import argparse, json, time
from urllib.request import urlopen
from urllib.parse import urlencode
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('latitude',type=float)
p.add_argument('longitude',type=float)
a=p.parse_args()
q=urlencode(dict(latitude=a.latitude,longitude=a.longitude,current='temperature_2m,weather_code',timeformat='unixtime'))
with urlopen('https://api.open-meteo.com/v1/forecast?'+q,timeout=24) as response:
    now=json.loads(response.read(65536))['current']
t=round(float(now['temperature_2m']))
c=int(now['weather_code'])
stamp=int(now['time'])
if not (-90<t<70 and 0<=c<100 and abs(time.time()-stamp)<10800): raise ValueError('Stale forecast')
dest=Path.home()/'.cache/wayne-weather.ini'
tmp=dest.with_suffix('.tmp')
tmp.write_text(f'[General]\ntemperature={t}\ncode={c}\nstamp={stamp}\n')
tmp.replace(dest)
