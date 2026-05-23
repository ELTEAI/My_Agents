# Bark Daily Weather Push

This folder sends a daily iPhone push through Bark using this project's existing IP and weather tools.

Flow:

1. Resolve approximate location with `get_ip_info`.
2. Query the 3-day QWeather forecast with `get_qweather_forecast`.
3. Fall back to Open-Meteo current weather if QWeather is unavailable.
4. Build a compact Chinese weather, clothing, and risk-advice message.
5. Push it to Bark.

## Configuration

Add one of these to the project `.env`:

```env
bark_push_url=https://api.day.app/<your_device_key>
```

or:

```env
bark_device_key=<your_device_key>
bark_server_url=https://api.day.app
```

Optional:

```env
bark_group=daily-weather
bark_level=timeSensitive
bark_timeout=15
```

## Send A Test Push Now

From the project root:

```bash
python bark/test_push.py
```

Send the real weather advice immediately:

```bash
python bark/test_push.py --daily-weather
```

Inspect the payload without sending:

```bash
python bark/test_push.py --daily-weather --dry-run
```

Override the IP-based city if the IP lookup is inaccurate:

```bash
python bark/test_push.py --daily-weather --city Budapest
```

## Daily 07:00 Schedule

Install a macOS `launchd` job:

```bash
python bark/install_launchd.py
```

The job runs `python bark/push_daily_weather.py` every day at 07:00 local time.

Uninstall it:

```bash
python bark/install_launchd.py --uninstall
```

Logs are written to:

```text
bark/logs/daily_weather.out.log
bark/logs/daily_weather.err.log
```

