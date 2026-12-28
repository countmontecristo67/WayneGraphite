"""Refresh the aggregate GitHub calendar and publish it when Plasma is ready."""
import argparse
import datetime as dt
import dbus
import json
import os
import subprocess
import sys
import tempfile
import time

from pathlib import Path
home=Path.home()
here=home/'.cache/WayneGraphite'
here.mkdir(exist_ok=True,parents=True)

cache = here / 'calendar.json'
levels = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']
query = """query { viewer { login contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    date contributionCount contributionLevel weekday
  } } }
} } }"""


def fetch():
    raw = subprocess.check_output(
        ['gh', 'api', 'graphql', '-f', 'query=' + query],
        text=True, timeout=25, stderr=subprocess.DEVNULL,
        env={**os.environ, 'GH_PROMPT_DISABLED': '1'})
    user = json.loads(raw)['data']['viewer']
    data = user['contributionsCollection']['contributionCalendar']
    out = {'name': user['login'], 'total': data['totalContributions'],
           'date': dt.date.today().isoformat(), 'weeks': []}
    for wk in data['weeks']:
        col = [None] * 7
        for day in wk['contributionDays']:
            col[day['weekday']] = [day['date'], day['contributionCount'],
                                   levels.index(day['contributionLevel'])]
        out['weeks'].append(col)
    if not 51 <= len(out['weeks']) <= 54:
        raise ValueError('Incomplete calendar')
    with tempfile.NamedTemporaryFile('w', dir=here, delete=False) as tmp:
        json.dump(out, tmp, separators=(',', ':'))
    os.replace(tmp.name, cache)


def publish(content, timeout=35):
    # Avoid exposing the calendar in process arguments or journal tracebacks.
    script = """
    var n=0, value=%s;
    desktops().forEach(d => d.widgets().filter(w => w.type==="local.graphite.github")
        .forEach(w => {
            w.currentConfigGroup=["General"];
            if (w.readConfig("calendar","") !== value) {
                w.writeConfig("calendar",value);
                w.reloadConfig();
            }
            if (w.readConfig("calendar","") === value) n++;
        }));
    print(n)
    """ % json.dumps(content)
    bus = dbus.SessionBus()
    end = time.monotonic() + timeout
    while True:
        try:
            proxy = bus.get_object('org.kde.plasmashell', '/PlasmaShell', introspect=False)
            result = proxy.evaluateScript(script, dbus_interface='org.kde.PlasmaShell', timeout=5)
            if str(result).strip().isdecimal() and int(result) > 0:
                return
        except dbus.DBusException:
            pass
        if time.monotonic() >= end:
            raise TimeoutError('Plasma calendar unavailable')
        time.sleep(2)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--cached', action='store_true')
    group.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    if not args.cached:
        try:
            fetch()
        except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError):
            if args.fetch or not cache.exists():
                sys.exit('GitHub недоступен или ответ неполный. Проверь gh auth status.')
            print('Нет обновления GitHub. Показываю последний сохранённый календарь.')
    if not args.fetch:
        publish(cache.read_text())


if __name__ == '__main__':
    main()
