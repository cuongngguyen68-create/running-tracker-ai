import os
from dotenv import load_dotenv
from google import genai

# 1. Tự động tìm và nạp API Key từ file .env ở thư mục gốc
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Chưa tìm thấy GEMINI_API_KEY trong file .env!")

# 2. Khởi tạo kết nối với Google Gemini
client = genai.Client(api_key=api_key)

def analyze_running_history(history_data: str) -> str:
    """Hàm nhận lịch sử chạy bộ dạng chữ và trả về lời khuyên từ AI Coach"""
    prompt = f"""
    Bạn là một huấn luyện viên chạy bộ cá nhân chuyên nghiệp, nhiệt tình.
    Dưới đây là lịch sử 3 buổi chạy gần nhất của học viên:
    {history_data}

    Hãy phân tích ngắn gọn (khoảng 120-150 chữ) theo 3 ý:
    1. Đánh giá tốc độ (Pace) và thể lực hiện tại.
    2. Nhận xét mức độ an toàn (có dấu hiệu quá sức không).
    3. Gợi ý 1 buổi tập tiếp theo phù hợp.
    """
    
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text

# --- PHẦN CHẠY THỬ NGHIỆM (TEST) ---
if __name__ == "__main__":
    # Tạo dữ liệu chạy bộ giả lập để test
    sample_history = """
    - Ngày 10/12: Chạy 3.0 km trong 21 phút (Pace 7:00/km) - Cảm giác: Thoải mái, thở đều.
    - Ngày 12/12: Chạy 4.0 km trong 26 phút (Pace 6:30/km) - Cảm giác: Hơi mỏi bắp chân cuối buổi.
    - Ngày 14/12: Chạy 5.0 km trong 31 phút (Pace 6:12/km) - Cảm giác: Hụt hơi nhẹ ở km cuối nhưng rất sung sức.
    """
    
    print("⏳ Đang gửi dữ liệu chạy bộ cho AI Coach phân tích...\n")
    try:
        advice = analyze_running_history(sample_history)
        print("🤖 PHẢN HỒI TỪ AI COACH:")
        print("-" * 40)
        print(advice)
        print("-" * 40)
    except Exception as e:
        print("❌ Có lỗi xảy ra:", e)
