from datetime import datetime, timezone
import httpx


def fetch_observations(station_id: str, user_agent: str, limit: int = 10) -> dict:
    url = f"https://api.weather.gov/stations/{station_id}/observations"
    headers = {"User-Agent": user_agent}
    params = {"limit": limit}

    resp = httpx.get(url, headers=headers, params=params, timeout=5.0)
    resp.raise_for_status()
    return resp.json()


def parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def c_to_f(temp_c: float) -> float:
    return (temp_c * 9 / 5) + 32


def parse_observations(payload: dict, station_id: str, fetched_at: datetime) -> list[dict]:
    rows = []

    for feature in payload["features"]:
        props = feature["properties"]
        temp_c = props["temperature"]["value"]

        if temp_c is None:
            continue

        rows.append(
            {
                "obs_id": props["@id"],
                "station_id": props.get("stationId", station_id),
                "observed_at": parse_ts(props["timestamp"]),
                "fetched_at": fetched_at,
                "temp_f": c_to_f(temp_c),
                "temp_qc": props["temperature"].get("qualityControl"),
                "raw_message": props.get("rawMessage"),
            }
        )

    rows.sort(key=lambda row: row["observed_at"])
    return rows


def get_next_page(payload: dict) -> str | None:
    return payload.get("pagination", {}).get("next")


def run_weather_in(station_id: str, user_agent: str, limit: int = 10) -> tuple[list[dict], str | None]:
    fetched_at = datetime.now(timezone.utc)
    payload = fetch_observations(station_id, user_agent, limit=limit)
    rows = parse_observations(payload, station_id, fetched_at)
    next_page = get_next_page(payload)
    return rows, next_page
