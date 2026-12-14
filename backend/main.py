import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

from database import init_db, add_run, get_runs_by_user, delete_run
from ai_coach import analyze_running_history
from strava_service import exchange_code_for_user, sync_strava_activities

load_dotenv()

app = FastAPI(title="Running Tracker AI - Multi-User")
init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CLIENT_ID = os.getenv("STRAVA_CLIENT_ID")
STRAVA_AUTH_BASE = "https://www.strava.com/oauth/authorize"

class RunCreate(BaseModel):
    athlete_id: str = "guest"
    run_date: str
    distance_km: float
    duration_min: float
    notes: Optional[str] = ""

# --- 1. LUỒNG ĐĂNG NHẬP ĐA NGƯỜI DÙNG STRAVA (OAUTH POPUP) ---

@app.get("/api/strava/login")
def strava_login(request: Request):
    """Tự động lấy Callback URL theo tên miền hiện tại (chạy tốt cả Local lẫn Render)"""
    callback_url = str(request.url_for("strava_callback"))
    if "onrender.com" in callback_url and callback_url.startswith("http://"):
        callback_url = callback_url.replace("http://", "https://", 1)

    auth_url = (
        f"{STRAVA_AUTH_BASE}"
        f"?client_id={CLIENT_ID}"
        f"&response_type=code"
        f"&redirect_uri={callback_url}"
        f"&approval_prompt=force"
        f"&scope=activity:read_all"
    )
    return RedirectResponse(auth_url)

@app.get("/api/strava/callback")
def strava_callback(code: str):
    """Đổi mã code lấy Token -> Đồng bộ lần đầu -> Đóng Popup và báo cho tab chính"""
    try:
        user_info = exchange_code_for_user(code)
        sync_strava_activities(user_info["athlete_id"])
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Đang kết nối Strava...</title>
        </head>
        <body style="font-family: sans-serif; text-align: center; padding-top: 60px;">
            <h2>✅ Kết nối Strava thành công!</h2>
            <p>Đang đồng bộ dữ liệu về Running Tracker AI...</p>
            <script>
                if (window.opener) {{
                    window.opener.postMessage({{
                        type: "STRAVA_AUTH_SUCCESS",
                        athlete_id: "{user_info['athlete_id']}",
                        fullname: "{user_info['fullname']}"
                    }}, "*");
                }}
                window.close();
            </script>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)
    except Exception as e:
        return HTMLResponse(
            content=f"<h3 style='color:red; font-family:sans-serif;'>❌ Lỗi kết nối Strava: {str(e)}</h3>", 
            status_code=400
        )

# --- 2. CÁC API QUẢN LÝ BUỔI CHẠY THEO TỪNG NGƯỜI DÙNG ---

@app.get("/api/runs")
def read_runs(athlete_id: str = "guest"):
    return get_runs_by_user(athlete_id)

@app.post("/api/runs")
def create_run(run: RunCreate):
    add_run(run.athlete_id, run.run_date, run.distance_km, run.duration_min, run.notes)
    return {"message": "Đã lưu buổi chạy thành công!"}

@app.delete("/api/runs/{run_id}")
def remove_run(run_id: int, athlete_id: str = "guest"):
    delete_run(run_id, athlete_id)
    return {"message": "Đã xóa buổi chạy!"}

# --- 3. API ĐỒNG BỘ STRAVA & AI COACH ---

@app.post("/api/sync-strava")
def sync_strava(athlete_id: str):
    try:
        result = sync_strava_activities(athlete_id)
        return {
            "message": f"Strava tìm thấy {result['total_found']} hoạt động. Đã thêm mới {result['added']} buổi tập!"
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/ai-advice")
def get_advice(athlete_id: str = "guest"):
    runs = get_runs_by_user(athlete_id)[:5]
    if not runs:
        return {"advice": "Bạn chưa có dữ liệu chạy bộ nào. Hãy kết nối Strava hoặc nhập buổi chạy để AI phân tích nhé!"}
    
    history_lines = [
        f"- Ngày {r['run_date']}: Chạy {r['distance_km']} km trong {r['duration_min']} phút (Pace {r['pace']} p/km) - {r['notes'] or ''}"
        for r in runs
    ]
    advice = analyze_running_history("\n".join(history_lines))
    return {"advice": advice}

# --- 4. PHỤC VỤ GIAO DIỆN FRONTEND LÀM TRANG CHỦ ---
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
