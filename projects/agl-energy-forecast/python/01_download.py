"""
01_download.py - download the raw data for the AGL energy risk project.

Saves every file exactly as received (or filtered, for the very large AEMO
archive tables) into data/raw/<source>/. Re-running skips files you already
have, so it is safe to stop and start again.

Usage (from the project root, i.e. the agl-energy-forecast folder):
    python python/01_download.py                      # everything
    python python/01_download.py --only price temp    # just some sources
    python python/01_download.py --start 2024-01 --end 2024-03   # a test run

Sources:
    price  AEMO aggregated price & demand, NSW1/VIC1/SA1 (30-min to Sep 2021, 5-min after)
    temp   Open-Meteo hourly temperature, Sydney/Melbourne/Adelaide, in AEST (NEM time)
    pv     AEMO rooftop solar actuals (MMSDM table ROOFTOP_PV_ACTUAL), our 3 regions
    scada  AEMO unit output (MMSDM table DISPATCH_UNIT_SCADA), AGL's 13 units only
    gas    AEMO Victorian gas prices, latest ~2 weeks from NEMWEB (history: see notes printed)
"""
import argparse
import csv
import io
import logging
import re
import time
import zipfile
from datetime import date
from pathlib import Path

import requests

# ---------------------------------------------------------------- settings
ROOT = Path(__file__).resolve().parents[1]          # the agl-energy-forecast folder
RAW = ROOT / "data" / "raw"
LOGS = ROOT / "data"                                 # the download log sits with the data

REGIONS = ["NSW1", "VIC1", "SA1"]
CITIES = {                                            # city: (latitude, longitude)
    "sydney": (-33.87, 151.21),
    "melbourne": (-37.81, 144.96),
    "adelaide": (-34.93, 138.60),
}
# Dispatchable units modelled on AGL's fleet (DUIDs checked against AEMO's
# Generating Unit Expected Closure Year workbook, Oct 2026).
DUIDS = {
    "BW01", "BW02", "BW03", "BW04",                   # Bayswater (NSW, coal)
    "LYA1", "LYA2", "LYA3", "LYA4",                   # Loy Yang A (VIC, brown coal)
    "TORRB1", "TORRB2", "TORRB3", "TORRB4",           # Torrens Island B (SA, gas; TORRB1 withdrawn Jun 2026)
    "TIB1",                                           # Torrens Island battery (SA)
}

HEADERS = {"User-Agent": "Mozilla/5.0"}               # AEMO rejects requests without one
PAUSE = 0.5                                           # seconds between requests, to be polite
MMSDM = "https://nemweb.com.au/Data_Archive/Wholesale_Electricity/MMSDM"

log = logging.getLogger("download")


# ---------------------------------------------------------------- helpers
def months(start, end):
    """Yield (year, month) from start to end inclusive; both are 'YYYY-MM'."""
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    while (y, m) <= (ey, em):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def get(url, **kwargs):
    """GET with a browser user agent and up to 3 retries."""
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=120, **kwargs)
            if r.status_code == 404:
                return r
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            log.warning("retry %s/3 for %s (%s)", attempt + 1, url, e)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed after 3 attempts: {url}")


# ---------------------------------------------------------------- 1. price and demand
def download_price_demand(start, end):
    out = RAW / "aemo_price_demand"
    out.mkdir(parents=True, exist_ok=True)
    for region in REGIONS:
        for y, m in months(start, end):
            name = f"PRICE_AND_DEMAND_{y}{m:02d}_{region}.csv"
            path = out / name
            if path.exists():
                continue
            r = get(f"https://www.aemo.com.au/aemo/data/nem/priceanddemand/{name}")
            if r.ok and r.text.startswith("REGION"):
                path.write_bytes(r.content)
                log.info("saved %s", name)
            else:
                log.warning("MISSING %s (HTTP %s)", name, r.status_code)
            time.sleep(PAUSE)


# ---------------------------------------------------------------- 2. temperature
def download_temperature(start, end):
    out = RAW / "temperature"
    out.mkdir(parents=True, exist_ok=True)
    ey, em = map(int, end.split("-"))
    last_day = (date(ey + (em == 12), em % 12 + 1, 1).toordinal() - 1)
    end_date = min(date.fromordinal(last_day), date.today()).isoformat()
    for city, (lat, lon) in CITIES.items():
        path = out / f"{city}_hourly_{start}_{end}.csv"
        if path.exists():
            continue
        params = {
            "latitude": lat, "longitude": lon,
            "start_date": f"{start}-01", "end_date": end_date,
            "hourly": "temperature_2m",
            "timezone": "Australia/Brisbane",   # AEST all year = NEM time, no daylight saving
            "format": "csv",
        }
        r = get("https://archive-api.open-meteo.com/v1/archive", params=params)
        if r.ok:
            path.write_bytes(r.content)        # read later with pd.read_csv(path, skiprows=3)
            log.info("saved %s", path.name)
        else:
            log.warning("MISSING temperature for %s (HTTP %s)", city, r.status_code)
        time.sleep(PAUSE)


# ---------------------------------------------------------------- 3 & 4. AEMO MMSDM archive tables
def mmsdm_links(y, m, table):
    """Find the zip file(s) for one table in one month (file names changed over the years)."""
    folder = f"{MMSDM}/{y}/MMSDM_{y}_{m:02d}/MMSDM_Historical_Data_SQLLoader/DATA/"
    r = get(folder)
    if not r.ok:
        return []
    links = re.findall(r'HREF="([^"]+\.zip)"', r.text, flags=re.I)
    # Match e.g. PUBLIC_DVD_DISPATCH_UNIT_SCADA_2019... or PUBLIC_ARCHIVE#DISPATCH_UNIT_SCADA#FILE01#2025...
    pattern = re.compile(rf"(_|%23){table}(_\d|%23)", re.I)
    return ["https://nemweb.com.au" + link for link in links if pattern.search(link)]


def mms_rows(zip_bytes):
    """Yield (header, row) pairs from an AEMO MMS CSV inside a zip.
    MMS files mark header lines with 'I' and data lines with 'D'."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for member in z.namelist():
            with z.open(member) as f:
                header = None
                for row in csv.reader(io.TextIOWrapper(f, encoding="utf-8", errors="replace")):
                    if row and row[0] == "I":
                        header = row[4:]
                    elif row and row[0] == "D" and header:
                        yield header, row[4:]


def download_mmsdm_table(start, end, table, subfolder, keep):
    """Download one MMSDM table month by month, keep only the rows we need, save as CSV."""
    out = RAW / subfolder
    out.mkdir(parents=True, exist_ok=True)
    for y, m in months(start, end):
        path = out / f"{table}_{y}{m:02d}.csv"
        if path.exists():
            continue
        links = mmsdm_links(y, m, table)
        if not links:
            log.warning("MISSING %s %d-%02d (not published yet?)", table, y, m)
            continue
        n, header_out = 0, None
        with open(path.with_suffix(".tmp"), "w", newline="") as f:
            writer = csv.writer(f)
            for link in links:
                for header, row in mms_rows(get(link).content):
                    record = dict(zip(header, row))
                    if not keep(record):
                        continue
                    if header_out is None:
                        header_out = header
                        writer.writerow(header_out)
                    writer.writerow(row)
                    n += 1
                time.sleep(PAUSE)
        path.with_suffix(".tmp").replace(path)
        log.info("saved %s (%d rows)", path.name, n)


def download_rooftop_pv(start, end):
    download_mmsdm_table(start, end, "ROOFTOP_PV_ACTUAL", "rooftop_pv",
                         keep=lambda r: r.get("REGIONID") in REGIONS)


def download_scada(start, end):
    download_mmsdm_table(start, end, "DISPATCH_UNIT_SCADA", "aemo_generation",
                         keep=lambda r: r.get("DUID") in DUIDS)


# ---------------------------------------------------------------- 5. gas
def download_gas():
    out = RAW / "gas_dwgm"
    out.mkdir(parents=True, exist_ok=True)
    name = "int041_v4_market_and_reference_prices_1.csv"
    r = get(f"https://nemweb.com.au/Reports/CURRENT/VicGas/{name}")
    if r.ok:
        path = out / f"recent_{date.today():%Y%m%d}_{name}"
        path.write_bytes(r.content)
        log.info("saved %s", path.name)
    log.info(
        "GAS HISTORY is a manual download: AEMO's DWGM and STTM data pages block scripts.\n"
        "  DWGM: https://aemo.com.au/energy-systems/gas/declared-wholesale-gas-market-dwgm/data-dwgm\n"
        "        -> save the price files into data/raw/gas_dwgm/\n"
        "  STTM: https://aemo.com.au/energy-systems/gas/short-term-trading-market-sttm/data-sttm\n"
        "        -> save the Sydney and Adelaide price files into data/raw/gas_sttm/"
    )


# ---------------------------------------------------------------- main
SOURCES = {
    "price": download_price_demand,
    "temp": download_temperature,
    "pv": download_rooftop_pv,
    "scada": download_scada,
    "gas": lambda start, end: download_gas(),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="+", choices=SOURCES, default=list(SOURCES))
    parser.add_argument("--start", default="2019-01", help="first month, YYYY-MM")
    parser.add_argument("--end", default="2026-11", help="last month, YYYY-MM")
    args = parser.parse_args()

    LOGS.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(),
                  logging.FileHandler(LOGS / f"download_log_{date.today():%Y%m%d}.txt")],
    )
    for name in args.only:
        log.info("=== %s ===", name)
        SOURCES[name](args.start, args.end)
    log.info("done. Check the log for any MISSING lines.")


if __name__ == "__main__":
    main()
