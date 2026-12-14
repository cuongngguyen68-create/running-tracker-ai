import os
import requests
from dotenv import load_dotenv
from database import upsert_user, get_user, add_run

load_dotenv()

CLIENT_ID = os.getenv("STRAVA_CLIENT_ID")
CLIENT_SECRET = os.getenv("STRAVA_CLIENT_SECRET")

# Ghép URL chuẩn xác 100% (có www. và không bị lặp https://)
TOKEN_URL = "https://www.strava.com/oauth/token"
ACTIVITIES_URL = "https://www.strava.com/api/v3/athlete/activities?per_page=50"

def exchange_code_for_user(code: str):
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "code": code,
        "grant_type": "authorization_code"
    }
    res = requests.post(TOKEN_URL, data=payload)
    if res.status_code != 200:
        raise Exception(f"Lỗi Strava Token ({res.status_code}): {res.text}")
    data = res.json()

    athlete = data["athlete"]
    athlete_id = str(athlete["id"])
    fullname = f"{athlete.get('firstname', '')} {athlete.get('lastname', '')}".strip()

    upsert_user(athlete_id, fullname, data["access_token"], data["refresh_token"])
    return {"athlete_id": athlete_id, "fullname": fullname}

def refresh_user_token(athlete_id: str):
    user = get_user(athlete_id)
    if not user:
        raise ValueError("Người dùng chưa kết nối Strava!")

    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": user["refresh_token"],
        "grant_type": "refresh_token"
    }
    res = requests.post(TOKEN_URL, data=payload)
    if res.status_code != 200:
        raise Exception(f"Lỗi làm mới Token ({res.status_code}): {res.text}")
    data = res.json()

    upsert_user(athlete_id, user["fullname"], data["access_token"], data["refresh_token"])
    return data["access_token"]

def sync_strava_activities(athlete_id: str):
    access_token = refresh_user_token(athlete_id)
    headers = {"Authorization": f"Bearer {access_token}"}

    res = requests.get(ACTIVITIES_URL, headers=headers)
    if res.status_code != 200:
        raise Exception(f"Lỗi lấy danh sách buổi chạy ({res.status_code}): {res.text}")
    activities = res.json()

    added_count = 0
    total_found = len(activities)

    for act in activities:
        # Lấy tất cả hoạt động có quãng đường > 0 (Run, TrailRun, Walk...)
        distance_m = act.get("distance", 0)
        if distance_m > 0:
            strava_id = str(act["id"])
            run_date = act["start_date_local"][:10]
            distance_km = round(distance_m / 1000, 2)
            duration_min = round(act.get("moving_time", 0) / 60, 1)
            act_type = act.get("sport_type") or act.get("type") or "Run"
            notes = f"[Strava - {act_type}] {act.get('name', 'Buổi tập')}"

            if add_run(athlete_id, run_date, distance_km, duration_min, notes, strava_id):
                added_count += 1

    return {"added": added_count, "total_found": total_found}
