"""
Weather tool for NEXUS.
Uses wttr.in - completely free, no API key needed.
"""
import requests


def register(mcp):
    @mcp.tool()
    def get_weather(location: str = "Chennai") -> str:
        """
        Get current weather for a location.

        Args:
            location: City name (e.g., 'Chennai', 'New York', 'Tokyo'). Default is Chennai.

        Returns:
            Current weather conditions including temperature, feels-like, humidity, wind
        """
        try:
            # wttr.in provides free weather with no API key
            url = f"https://wttr.in/{location}?format=j1"
            response = requests.get(url, timeout=10, headers={"User-Agent": "curl/7.68.0"})
            response.raise_for_status()
            data = response.json()

            current = data["current_condition"][0]
            area = data["nearest_area"][0]

            location_name = f"{area['areaName'][0]['value']}, {area['country'][0]['value']}"
            temp_c = current["temp_C"]
            temp_f = current["temp_F"]
            feels_c = current["FeelsLikeC"]
            desc = current["weatherDesc"][0]["value"]
            humidity = current["humidity"]
            wind_kmph = current["windspeedKmph"]
            wind_dir = current["winddir16Point"]

            # Get today's forecast
            today = data["weather"][0]
            max_c = today["maxtempC"]
            min_c = today["mintempC"]

            result = f"""WEATHER IN {location_name.upper()}

Current: {temp_c}°C ({temp_f}°F) — feels like {feels_c}°C
Condition: {desc}
Humidity: {humidity}%
Wind: {wind_kmph} km/h {wind_dir}

Today's range: {min_c}°C to {max_c}°C"""

            return result

        except Exception as e:
            return f"Couldn't fetch weather for {location}, boss. Error: {str(e)}"

    @mcp.tool()
    def get_weather_forecast(location: str = "Chennai", days: int = 3) -> str:
        """
        Get multi-day weather forecast.

        Args:
            location: City name
            days: Number of days (1-3)

        Returns:
            Multi-day forecast
        """
        try:
            url = f"https://wttr.in/{location}?format=j1"
            response = requests.get(url, timeout=10, headers={"User-Agent": "curl/7.68.0"})
            response.raise_for_status()
            data = response.json()

            area = data["nearest_area"][0]
            location_name = f"{area['areaName'][0]['value']}, {area['country'][0]['value']}"

            result = [f"FORECAST FOR {location_name.upper()}\n"]

            for day in data["weather"][:min(days, 3)]:
                date = day["date"]
                max_c = day["maxtempC"]
                min_c = day["mintempC"]
                desc = day["hourly"][4]["weatherDesc"][0]["value"]  # midday weather
                result.append(f"{date}: {desc}, {min_c}°C — {max_c}°C")

            return "\n".join(result)

        except Exception as e:
            return f"Couldn't fetch forecast for {location}. Error: {str(e)}"
