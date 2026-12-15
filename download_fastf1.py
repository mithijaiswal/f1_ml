"""Download and cache FastF1 data for the 2026 Formula 1 season."""

import argparse
from pathlib import Path
import fastf1


def download_season(
    year: int,
    sessions: list[str],
    cache_dir: Path,
    output_dir: Path,
    export_csv: bool = True,
) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache_dir))

    schedule = fastf1.get_event_schedule(year, include_testing=False)
    print(f"Found {len(schedule)} events for {year}.")

    for _, event in schedule.iterrows():
        round_num = int(event["RoundNumber"])
        event_name = event["EventName"]
        slug = f"{round_num:02d}_{event_name.lower().replace(' ', '_')}"

        for session_code in sessions:
            # Skip Sprint if the event format doesn't include it
            if session_code == "S" and "sprint" not in str(event.get("EventFormat", "")).lower():
                continue

            print(f"[{slug}] Loading {session_code}...")
            try:
                session = fastf1.get_session(year, round_num, session_code)
                session.load()
            except Exception as exc:
                print(f"[{slug}] Skipping {session_code}: {exc}")
                continue

            if export_csv:
                session_dir = output_dir / str(year) / slug / session_code
                session_dir.mkdir(parents=True, exist_ok=True)
                saved = []

                for name, attr in (("results", "results"), ("laps", "laps"), ("weather", "weather_data")):
                    try:
                        df = getattr(session, attr)
                    except Exception:
                        continue
                    if df is not None and not df.empty:
                        df.to_csv(session_dir / f"{name}.csv", index=False)
                        saved.append(name)

                if saved:
                    print(f"[{slug}] Saved {session_code} ({', '.join(saved)}) to {session_dir}")
                else:
                    print(f"[{slug}] No exportable data for {session_code}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download FastF1 season data.")
    parser.add_argument("--year", type=int, default=2026, help="Season year (default: 2026)")
    parser.add_argument(
        "--sessions",
        nargs="+",
        default=["R", "Q", "S"],
        help="Session codes to download (default: R Q S)",
    )
    parser.add_argument("--cache-dir", type=Path, default=Path("cache"), help="FastF1 cache directory")
    parser.add_argument("--output-dir", type=Path, default=Path("data"), help="CSV output directory")
    parser.add_argument("--no-csv", action="store_true", help="Only populate FastF1 cache without exporting CSVs")
    args = parser.parse_args()

    download_season(
        year=args.year,
        sessions=args.sessions,
        cache_dir=args.cache_dir,
        output_dir=args.output_dir,
        export_csv=not args.no_csv,
    )


if __name__ == "__main__":
    main()
