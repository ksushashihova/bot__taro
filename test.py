import requests
from prokerala_api import ApiClient
import json

def get_coordinates(city):
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": city, "format": "json", "limit": 1}
    headers = {"User-Agent": "AstroBot/1.0 (your_email@example.com)"}
    response = requests.get(url, params=params, headers=headers)
    response.raise_for_status()
    results = response.json()
    if not results:
        raise ValueError("Город не найден!")
    lat = results[0]["lat"]
    lon = results[0]["lon"]
    return lat, lon

def filter_natal_data(natal_data: dict) -> dict:
    filtered = {}

    # Какие ключи берем из корня данных
    keys_to_keep = ['planets', 'houses', 'aspects', 'dasha']

    for key in keys_to_keep:
        if key not in natal_data:
            continue

        if key == 'planets':
            # Оставим только имя планеты, знак и градус
            planets_filtered = []
            for p in natal_data['planets'][:10]:  # макс 10 планет
                planets_filtered.append({
                    'name': p.get('name'),
                    'sign': p.get('sign'),
                    'degree': p.get('degree')
                })
            filtered['planets'] = planets_filtered

        elif key == 'houses':
            # Оставим номер дома и знак
            houses_filtered = []
            for h in natal_data['houses'][:12]:  # максимум 12 домов
                houses_filtered.append({
                    'house': h.get('house'),
                    'sign': h.get('sign')
                })
            filtered['houses'] = houses_filtered

        elif key == 'aspects':
            # Оставим между какими планетами аспект и тип аспекта
            aspects_filtered = []
            for a in natal_data['aspects'][:10]:  # максимум 10 аспектов
                aspects_filtered.append({
                    'planet1': a.get('planet1'),
                    'planet2': a.get('planet2'),
                    'aspect': a.get('aspect')
                })
            filtered['aspects'] = aspects_filtered

        elif key == 'dasha':
            # Оставим только основные периоды и лордов
            dasha_filtered = {}
            dasha_data = natal_data['dasha']
            if isinstance(dasha_data, dict):
                dasha_filtered['balance'] = dasha_data.get('balance', {})
                dasha_filtered['periods'] = []
                periods = dasha_data.get('periods', [])
                for period in periods[:5]:  # максимум 5 периодов
                    dasha_filtered['periods'].append({
                        'lord': period.get('lord'),
                        'start': period.get('start'),
                        'end': period.get('end'),
                    })
            filtered['dasha'] = dasha_filtered

    return filtered

def get_natal_chart(city, date, time, tz_offset):
    lat, lon = get_coordinates(city)
    dt_str = f"{date}T{time}:00{tz_offset}"
    client = ApiClient(
        "60c78e48-801f-4c12-90d5-522b8990584b",
        "N5HiMX20nBnBm5H5VTdrCqLVKmv8MYh9NVrRguJi"
    )
    result = client.get(
        "v2/astrology/kundli/advanced",
        {
            "ayanamsa": 1,
            "coordinates": f"{lat},{lon}",
            "datetime": dt_str
        }
    )
    return result['data']

