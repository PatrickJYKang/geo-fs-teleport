import requests
import json

def feet_to_meters(ft):
    meters = round(ft * 0.3048)   # now integer
    print(f"[DEBUG] Altitude conversion: {ft} ft → {meters} m (rounded)")
    return meters

def fetch_adsb(url):
    print(f"[DEBUG] Requesting: {url}")
    r = requests.get(url, timeout=10)
    print(f"[DEBUG] HTTP {r.status_code}")
    r.raise_for_status()
    return r.json()

def extract_state(data):
    ac_list = data.get("ac", [])
    print(f"[DEBUG] Aircraft list count: {len(ac_list)}")

    if not ac_list:
        return None

    ac = ac_list[0]
    print(f"[DEBUG] Aircraft object (truncated):")
    print(json.dumps(ac, indent=2)[:400], "...\n")

    lat = ac.get("lat")
    lon = ac.get("lon")

    # altitude handling
    alt_raw = ac.get("alt_baro") or ac.get("alt_geom")
    print(f"[DEBUG] Raw altitude from API: {alt_raw}")

    if alt_raw == "ground" or alt_raw is None:
        alt_ft = 0
        print("[DEBUG] Interpreting 'ground' altitude as 0 ft.")
    else:
        try:
            alt_ft = float(alt_raw)
        except ValueError:
            print("[DEBUG] Altitude not numeric, forcing to 0 ft.")
            alt_ft = 0

    # heading handling
    hdg_raw = ac.get("track") or ac.get("true_heading")
    print(f"[DEBUG] Raw heading: {hdg_raw}")

    if hdg_raw is None:
        return None

    try:
        hdg = round(float(hdg_raw))   # integer heading
        print(f"[DEBUG] Rounded heading: {hdg}")
    except ValueError:
        print("[DEBUG] Bad heading value, forcing to 0")
        hdg = 0

    if None in (lat, lon):
        return None

    return lat, lon, alt_ft, hdg

def get_aircraft_state(identifier):
    ident = identifier.upper()
    print(f"[INFO] Looking up: {ident}\n")

    # Try registration first
    reg_url = f"https://api.adsb.lol/v2/registration/{ident}"
    print("[DEBUG] Attempting registration lookup first...")
    try:
        data = fetch_adsb(reg_url)
        result = extract_state(data)
        if result:
            print("[DEBUG] Found aircraft via registration lookup.")
            return result
        else:
            print("[DEBUG] Registration lookup returned no aircraft.")
    except Exception as e:
        print(f"[DEBUG] Registration lookup error: {e}")

    # Fallback to callsign
    print("\n[DEBUG] Falling back to callsign lookup...")
    cs_url = f"https://api.adsb.lol/v2/callsign/{ident}"

    data = fetch_adsb(cs_url)
    result = extract_state(data)
    if result:
        print("[DEBUG] Found aircraft via callsign lookup.")
        return result

    raise ValueError("No aircraft found for registration or callsign.")

def geofs_link(lat, lon, alt_m, heading):
    link = f"https://www.geo-fs.com/fly?la={lat}&lo={lon}&al={alt_m}&h={heading}"
    print(f"[DEBUG] GeoFS link generated: {link}")
    return link

if __name__ == "__main__":
    ident = input("Enter callsign or registration: ").strip().upper()

    try:
        lat, lon, alt_ft, hdg = get_aircraft_state(ident)
        alt_m = feet_to_meters(alt_ft)
        link = geofs_link(lat, lon, alt_m, hdg)

        print("\n[RESULT] GeoFS teleport link:")
        print(link)

    except Exception as e:
        print(f"[ERROR] {type(e).__name__}: {e}")