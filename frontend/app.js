const API_URL = "/api";
let distanceChart = null;

// Mở tab/cửa sổ Strava riêng để đăng nhập
function connectStravaPopup() {
    const loginUrl = `${API_URL}/strava/login`;
    window.open(loginUrl, "StravaAuthWindow", "width=600,height=700");
}

// Lắng nghe tín hiệu từ tab Strava gửi về sau khi người dùng đăng nhập xong
window.addEventListener("message", (event) => {
    if (event.data && event.data.type === "STRAVA_AUTH_SUCCESS") {
        const { athlete_id, fullname } = event.data;
        localStorage.setItem("athlete_id", athlete_id);
        localStorage.setItem("athlete_name", fullname);
        
        // Cập nhật trạng thái và tải ngay dữ liệu của người dùng mới
        location.reload();
    }
});

const currentAthleteId = localStorage.getItem("athlete_id") || "guest";
const currentAthleteName = localStorage.getItem("athlete_name");

// Hiển thị tên người dùng nếu đã kết nối
if (currentAthleteName) {
    document.getElementById("user-bar").innerHTML = `
        <span style="background: #dbeafe; color: #1e40af; padding: 8px 14px; border-radius: 8px; font-weight: 600;">
            👋 Xin chào, ${currentAthleteName}
        </span>
        <button onclick="logoutStrava()" style="margin-left: 8px; padding: 8px 12px; border: 1px solid #d1d5db; background: white; border-radius: 8px; cursor: pointer;">
            Đăng xuất
        </button>
    `;
}

function logoutStrava() {
    localStorage.removeItem("athlete_id");
    localStorage.removeItem("athlete_name");
    location.reload();
}

// Tự động điền ngày hôm nay vào ô chọn ngày
document.getElementById("run-date").valueAsDate = new Date();

// 3. Tải danh sách buổi chạy của đúng user hiện tại
async function loadRuns() {
    try {
        const res = await fetch(`${API_URL}/runs?athlete_id=${currentAthleteId}`);
        const runs = await res.json();
        renderTable(runs);
        updateStats(runs);
        renderChart(runs);
    } catch (error) {
        console.error("Lỗi kết nối server:", error);
    }
}

// 4. Hiển thị dữ liệu lên bảng lịch sử
function renderTable(runs) {
    const tbody = document.getElementById("runs-list");
    tbody.innerHTML = "";

    runs.forEach(run => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td>${run.run_date}</td>
            <td><b>${run.distance_km} km</b></td>
            <td>${run.duration_min} phút</td>
            <td>${run.pace} p/km</td>
            <td>${run.notes || "-"}</td>
            <td><button class="btn-delete" onclick="deleteRun(${run.id}, this)">Xóa</button></td>
        `;
        tbody.appendChild(tr);
    });
}

// 5. Cập nhật 3 thẻ thống kê trên cùng
function updateStats(runs) {
    const totalRuns = runs.length;
    const totalDist = runs.reduce((sum, r) => sum + r.distance_km, 0);
    const avgPace = totalRuns > 0 
        ? (runs.reduce((sum, r) => sum + r.pace, 0) / totalRuns) 
        : 0;

    document.getElementById("total-distance").textContent = `${totalDist.toFixed(1)} km`;
    document.getElementById("total-runs").textContent = `${totalRuns} buổi`;
    document.getElementById("avg-pace").textContent = `${avgPace.toFixed(2)} phút/km`;
}

// 6. Vẽ biểu đồ cự ly
function renderChart(runs) {
    const ctx = document.getElementById("distanceChart").getContext("2d");
    const recentRuns = [...runs].slice(0, 7).reverse();

    const labels = recentRuns.map(r => r.run_date);
    const data = recentRuns.map(r => r.distance_km);

    if (distanceChart) {
        distanceChart.destroy();
    }

    distanceChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels: labels,
            datasets: [{
                label: "Cự ly (km)",
                data: data,
                backgroundColor: "#3b82f6",
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            animation: false,
            scales: {
                y: { beginAtZero: true }
            }
        }
    });
}

// 7. Thêm buổi chạy mới (gắn với currentAthleteId)
document.getElementById("run-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
        athlete_id: currentAthleteId,
        run_date: document.getElementById("run-date").value,
        distance_km: parseFloat(document.getElementById("distance").value),
        duration_min: parseFloat(document.getElementById("duration").value),
        notes: document.getElementById("notes").value
    };

    await fetch(`${API_URL}/runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });

    document.getElementById("run-form").reset();
    document.getElementById("run-date").valueAsDate = new Date();
    loadRuns();
});

// 8. Xóa buổi chạy ngay lập tức
async function deleteRun(id, btnElement) {
    const row = btnElement.closest("tr");
    row.style.opacity = "0.4";

    try {
        await fetch(`${API_URL}/runs/${id}?athlete_id=${currentAthleteId}`, { method: "DELETE" });
        await loadRuns();
    } catch (error) {
        row.style.opacity = "1";
        alert("Lỗi khi xóa dữ liệu!");
    }
}

// 9. Đồng bộ dữ liệu Strava theo user hiện tại
document.getElementById("btn-sync-strava").addEventListener("click", async function() {
    if (currentAthleteId === "guest") {
        alert("Bạn cần bấm nút 'Kết nối tài khoản Strava' ở phía trên trước khi đồng bộ!");
        return;
    }

    const btn = this;
    btn.textContent = "⏳ Đang đồng bộ...";
    btn.disabled = true;
    try {
        const res = await fetch(`${API_URL}/sync-strava?athlete_id=${currentAthleteId}`, { method: "POST" });
        const data = await res.json();
        alert(data.message || data.error || data.detail || JSON.stringify(data));

        loadRuns();
    } catch (err) {
        alert("Lỗi kết nối khi đồng bộ Strava!");
    } finally {
        btn.textContent = "🔄 Đồng bộ Strava";
        btn.disabled = false;
    }
});

// 10. Gọi Gemini AI Coach phân tích cho user hiện tại
document.getElementById("btn-ask-ai").addEventListener("click", async () => {
    const aiBox = document.getElementById("ai-response");
    const btn = document.getElementById("btn-ask-ai");
    
    aiBox.innerHTML = "⏳ <i>AI Coach đang đọc dữ liệu và phân tích phong độ của bạn...</i>";
    btn.disabled = true;

    try {
        const res = await fetch(`${API_URL}/ai-advice?athlete_id=${currentAthleteId}`);
        const data = await res.json();
        aiBox.textContent = data.advice;
    } catch (error) {
        aiBox.textContent = "❌ Không thể kết nối với AI Coach. Hãy kiểm tra lại server!";
    } finally {
        btn.disabled = false;
    }
});

// Tải dữ liệu ngay khi mở trang
loadRuns();