from flask import Flask, render_template, request, redirect, flash, jsonify
from datetime import datetime, date
import calendar
import sqlite3
import os
import dacn
app = Flask(__name__)
app.secret_key = "luatne"
DB = "database.db"


# -----------------------------
# Khởi tạo database SQLite
# -----------------------------
# ... (Phần trên giữ nguyên)

# -----------------------------
# Khởi tạo database SQLite
# ... (Phần import và setup giữ nguyên)

# -----------------------------
# Khởi tạo database SQLite (Đã đúng)
# -----------------------------
def init_db():
    if not os.path.exists(DB):
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                datetime TEXT,
                endtime TEXT,                 
                location TEXT,              -- CỘT MỚI
                reminder_minutes INTEGER    -- CỘT MỚI
            )
        """)
        conn.commit()
        conn.close()

# -----------------------------
# Helpers (CẦN SỬA ĐỂ THÊM 2 CỘT MỚI)
# -----------------------------
def get_events():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # SỬA: Thêm location, reminder_minutes vào SELECT
    c.execute("SELECT id, name, datetime, endtime, location, reminder_minutes FROM events ORDER BY datetime")
    data = c.fetchall()
    conn.close()

    return [{
        "id": d[0], 
        "name": d[1], 
        "datetime": d[2], 
        "endtime": d[3],
        "location": d[4],           # Thêm key mới
        "reminder_minutes": d[5]    # Thêm key mới
    } for d in data]


def add_event(name, dt, endtime, location, reminder_minutes): # SỬA: Thêm tham số
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # SỬA: Thêm cột và giá trị vào INSERT
    c.execute("INSERT INTO events (name, datetime, endtime, location, reminder_minutes) VALUES (?, ?, ?, ?, ?)", 
              (name, dt, endtime, location, reminder_minutes))
    conn.commit()
    conn.close()


def delete_event(eid):
    # Giữ nguyên
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM events WHERE id = ?", (eid,))
    conn.commit()
    conn.close()


def update_event(eid, name, dt, endtime, location, reminder_minutes): # SỬA: Thêm tham số
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # SỬA: Thêm cột và giá trị vào UPDATE
    c.execute("UPDATE events SET name=?, datetime=?, endtime=?, location=?, reminder_minutes=? WHERE id=?", 
              (name, dt, endtime, location, reminder_minutes, eid))
    conn.commit()
    conn.close()


def get_event(eid):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # SỬA: Thêm location, reminder_minutes vào SELECT
    c.execute("SELECT id, name, datetime, endtime, location, reminder_minutes FROM events WHERE id=?", (eid,))
    d = c.fetchone()
    conn.close()
    if d:
        return {
            "id": d[0], 
            "name": d[1], 
            "datetime": d[2], 
            "endtime": d[3],
            "location": d[4],           # Thêm key mới
            "reminder_minutes": d[5]    # Thêm key mới
        }
    return None

def get_events_to_remind():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # Chỉ lấy các sự kiện CÓ reminder_minutes và chưa qua
    c.execute("SELECT id, name, datetime, location, reminder_minutes FROM events WHERE reminder_minutes IS NOT NULL AND datetime >= ?", 
              (datetime.now().strftime("%Y-%m-%d %H:%M"),))
    data = c.fetchall()
    conn.close()

    now = datetime.now()
    reminders = []

    for d in data:
        event_id, name, dt_str, location, reminder_minutes = d
        
        try:
            event_start = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
        except:
            try:
                # Nếu không có giờ, coi như sự kiện bắt đầu lúc 00:00
                event_start = datetime.strptime(dt_str, "%Y-%m-%d")
            except:
                continue # Bỏ qua nếu lỗi format

        # Tính thời điểm nhắc nhở
        remind_time = event_start - timedelta(minutes=reminder_minutes)

        # Kiểm tra: (Thời điểm nhắc nhở đã tới hoặc đã qua) VÀ (Chưa tới thời điểm bắt đầu sự kiện)
        if remind_time <= now < event_start:
            reminders.append({
                "id": event_id,
                "name": name,
                "datetime": dt_str,
                "location": location,
                "reminder_minutes": reminder_minutes
            })
            
    return reminders
from datetime import datetime, timedelta

def event_overlap(new_start_dt, new_end_str, eid=None):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id, datetime, endtime FROM events")
    rows = c.fetchall()
    conn.close()

    # === Chuẩn hóa NEW START / END ===
    new_start = new_start_dt

    if new_end_str:
        new_end = datetime.combine(new_start.date(), 
                                   datetime.strptime(new_end_str, "%H:%M").time())
    else:
        # Sự kiện không có end_time → kéo dài 1 phút cho đúng logic overlap
        new_end = new_start + timedelta(minutes=1)

    # === Duyệt từng event trong DB ===
    for event_id, dt_str, end_str in rows:

        # Bỏ qua nếu đang edit event đó
        if eid is not None and eid == event_id:
            continue  

        # Parse START cũ
        try:
            old_start = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
        except:
            continue  # Skip nếu format lỗi

        # Nếu khác ngày, không thể trùng
        if old_start.date() != new_start.date():
            continue

        # Parse END cũ
        if end_str:
            old_end = datetime.combine(old_start.date(),
                                       datetime.strptime(end_str, "%H:%M").time())
        else:
            # Sự kiện không có end → coi như 1 phút
            old_end = old_start + timedelta(minutes=1)

        # === CHECK OVERLAP CHUẨN ===
        # (new_start < old_end) AND (new_end > old_start)
        if new_start < old_end and new_end > old_start:
            return True

    return False





# -----------------------------
# ROUTES
# -----------------------------
# Trong script.py, hàm index()
# ... (Trước dòng 115)

# ... (trên dòng @app.route("/", methods=["GET", "POST"]))

@app.route("/", methods=["GET", "POST"])
def index():
    # -----------------------------------
    # 1. Xử lý POST request (Thêm sự kiện)
    # -----------------------------------
    if request.method == "POST":
        # Lấy dữ liệu từ form, dùng .get() để tránh lỗi nếu trường bị thiếu
        name = request.form.get("event_name", "")
        day = request.form.get("event_date", "")
        start = request.form.get("event_time", "")
        end = request.form.get("event_endtime", "")
        
        location = request.form.get("event_location", "")
        reminder = request.form.get("event_reminder")
        reminder_minutes = int(reminder) if reminder and reminder.isdigit() else None
        
        # Nếu thiếu tên hoặc ngày, xử lý lỗi ngay
        if not name or not day:
            flash("Lỗi: Tên và Ngày sự kiện là bắt buộc.")
            return redirect("/") # 💡 QUAN TRỌNG: return khi có lỗi

        dt = f"{day} {start}".strip()
        
        # Chuẩn bị datetime object để kiểm tra trùng lịch
        dt_obj = None
        try:
            if start:
                dt_obj = datetime.strptime(dt, "%Y-%m-%d %H:%M")
            else:
                dt_obj = datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            flash("Lỗi: Định dạng ngày/giờ không hợp lệ.")
            return redirect("/") # 💡 QUAN TRỌNG: return khi có lỗi

        # Kiểm tra trùng lịch
        if event_overlap(dt_obj, end, eid=None):
            flash("Lỗi: Sự kiện bị trùng lịch với sự kiện khác!")
            return redirect("/") # 💡 QUAN TRỌNG: return khi có lỗi

        # Thêm sự kiện thành công
        add_event(name, dt, end, location, reminder_minutes)
        flash(f"🎉 Đã thêm sự kiện: {name} vào {dt}!")
        return redirect("/")

    # -----------------------------------
    # 2. Xử lý GET request (Hiển thị danh sách)
    # -----------------------------------
    search = request.args.get("search", "").lower()
    
    events = get_events()
    filtered = events
    if search:
        filtered = [e for e in events if search in e["name"].lower() or search in e["datetime"].lower()]

    return render_template("index.html", events=filtered, search=search)
# ... (Phần code còn lại)

# ... (Phần import đầu file, đảm bảo có 'from datetime import datetime, date, timedelta, time' nếu bạn dùng timedelta hoặc time object)

# ... (Đặt route này ở cuối các route khác)

@app.route("/api/add_event", methods=["POST"])
def api_add_event():
    try:
        data = request.get_json()

        name = data.get("event")
        dt_start_str = data.get("start_time")
        dt_end_str = data.get("end_time")
        location = data.get("location", "")
        reminder = data.get("reminder_minutes")   # ĐÃ FIX tên key

        reminder_minutes = int(reminder) if reminder is not None else None

        # 1) Validate tối thiểu
        if not name or not dt_start_str:
            return jsonify({"message": "Thiếu tên sự kiện hoặc start_time."}), 400

        # 2) Parse start_time
        try:
            start_dt_obj = datetime.fromisoformat(dt_start_str)
        except ValueError:
            return jsonify({"message": "start_time phải theo ISO 8601 (YYYY-MM-DDTHH:MM:SS)."}), 400

        day = start_dt_obj.strftime("%Y-%m-%d")
        start_time_only = start_dt_obj.strftime("%H:%M")
        dt_to_save = f"{day} {start_time_only}"

        # 3) Parse end_time
        end_time_to_save = ""
        if dt_end_str:
            try:
                end_dt_obj = datetime.fromisoformat(dt_end_str)
                end_time_to_save = end_dt_obj.strftime("%H:%M")

                if end_dt_obj < start_dt_obj:
                    return jsonify({"message": "end_time < start_time!"}), 400

            except ValueError:
                return jsonify({"message": "end_time sai định dạng!"}), 400

        # 4) Check overlap
        if event_overlap(start_dt_obj, end_time_to_save):
            return jsonify({"message": f"Sự kiện '{name}' bị trùng lịch!"}), 409

        # 5) Lưu vào DB
        add_event(name, dt_to_save, end_time_to_save, location, reminder_minutes)

        return jsonify({"message": f"Đã thêm sự kiện '{name}' thành công!"}), 200

    except Exception as e:
        print("🔥 Lỗi nội bộ:", e)
        return jsonify({"message": "Lỗi nội bộ khi xử lý dữ liệu."}), 500
@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.json
    
    # 1. Nhận câu chat thô từ client (client gửi {"message": "..."})
    chat_message = data.get("message")
    
    if not chat_message:
        return jsonify({"message": "Không có tin nhắn được gửi."}), 400

    try:
        # 2. Gọi hàm extract_event_info() từ dacn.py
        # Hàm này trả về dictionary với các keys: event, start_time, end_time, location, reminder_minutes HOẶC response
        event_data = dacn.extract_event_info(chat_message) 

        # 3. Kiểm tra kết quả
        # Nếu dacn.py trả về phản hồi không phải sự kiện (có trường "response")
        if "response" in event_data:
             return jsonify({"message": event_data["response"]}), 200

        # Nếu dacn.py trả về dữ liệu sự kiện hợp lệ (cần tên sự kiện và start_time)
        event_name = event_data.get("event")
        dt_start_str_iso = event_data.get("start_time")
        
        if not event_name or not dt_start_str_iso:
            return jsonify({
                "message": "Tôi không thể trích xuất Tên sự kiện và/hoặc Thời gian Bắt đầu từ tin nhắn của bạn."
            }), 200

        # 4. Chuẩn hóa dữ liệu cho hàm add_event
        # a. Xử lý Start Time (Từ ISO 8601 sang YYYY-MM-DD HH:MM)
        start_dt_obj = datetime.fromisoformat(dt_start_str_iso)
        dt_to_save = start_dt_obj.strftime("%Y-%m-%d %H:%M")

        # b. Xử lý End Time (Từ ISO 8601 sang HH:MM)
        end_time_to_save = None
        dt_end_str_iso = event_data.get("end_time")
        if dt_end_str_iso:
            end_dt_obj = datetime.fromisoformat(dt_end_str_iso)
            end_time_to_save = end_dt_obj.strftime("%H:%M")

        # c. Các trường khác
        location = event_data.get("location") or ""
        reminder_minutes = event_data.get("reminder_minutes")
        
        # d. Kiểm tra trùng lịch trước khi thêm (sử dụng event_overlap)
        if event_overlap(start_dt_obj, end_time_to_save):
            return jsonify({"message": f"Sự kiện '{event_name}' bị trùng lịch!"}), 409

        # 5. Lưu vào DB
        add_event(
            event_name, 
            dt_to_save, 
            end_time_to_save, 
            location, 
            reminder_minutes
        )
        
        return jsonify({
            "success": True, 
            "event_name": event_name, 
            "message": f"🎉 Đã thêm sự kiện '{event_name}' thành công!"
        }), 200

    except Exception as e:
        # Xử lý lỗi parse thời gian hoặc lỗi nội bộ khác
        print(f"🔥 Lỗi xử lý chat: {e}")
        return jsonify({"message": f"Lỗi nội bộ khi xử lý tin nhắn: {e}"}), 500
@app.route("/api/reminders", methods=["GET"])
def api_reminders():
    """Trả về danh sách sự kiện cần nhắc nhở"""
    try:
        reminders = get_events_to_remind()
        
        # Lọc những sự kiện đã được nhắc trong phiên làm việc hiện tại (dùng JS)
        # Không cần làm ở đây, để logic này ở client side (JavaScript) để đơn giản cho Python
        
        return jsonify(reminders), 200
    except Exception as e:
        print("🔥 Lỗi nội bộ khi lấy nhắc nhở:", e)
        return jsonify([]), 500 # Trả về mảng rỗng nếu lỗi
@app.route("/calendar")
def calendar_view():
    today = date.today()

    year = int(request.args.get("year", today.year))
    month = int(request.args.get("month", today.month))

    cal = calendar.monthcalendar(year, month)
    events = get_events()

    # gom sự kiện theo ngày
    event_map = {}
    for e in events:
        # parse datetime
        try:
            dt = datetime.strptime(e["datetime"], "%Y-%m-%d %H:%M")
        except:
            dt = datetime.strptime(e["datetime"], "%Y-%m-%d")

        # CHỈ đưa vào lịch nếu event thuộc tháng đang xem
        if dt.year == year and dt.month == month:
            d = dt.day
            event_map.setdefault(d, []).append(e)

    # tháng trước / sau
    prev_year = year
    prev_month = month - 1
    if prev_month == 0:
        prev_month = 12
        prev_year -= 1

    next_year = year
    next_month = month + 1
    if next_month == 13:
        next_month = 1
        next_year += 1

    return render_template(
        "calendar.html",
        cal=cal,
        month=month,
        year=year,
        event_map=event_map,
        month_name=calendar.month_name[month],
        prev_year=prev_year,
        prev_month=prev_month,
        next_year=next_year,
        next_month=next_month
    )


@app.route("/day/<string:day>")
def view_day(day):
    events = get_events()
    filtered = [e for e in events if e["datetime"].startswith(day)]
    return render_template("index.html", events=filtered, search=day)


@app.route("/delete/<int:eid>")
def delete(eid):
    delete_event(eid)
    return redirect("/")


# ... (Trước dòng 115)

# ... (Trong script.py)

@app.route("/edit/<int:eid>", methods=["GET", "POST"])
def edit(eid):
    event = get_event(eid) # Biến 'event' đã được định nghĩa ở đây
    if not event:
        return redirect("/")

    if request.method == "POST":
        name = request.form.get("event_name") # Thêm dòng này để lấy name
        day = request.form.get("event_date")
        start = request.form.get("event_time") or ""
        end = request.form.get("event_endtime") or ""
        
        # LẤY THÊM LOCATION VÀ REMINDER
        location = request.form.get("event_location", "")
        reminder = request.form.get("event_reminder")
        reminder_minutes = int(reminder) if reminder and reminder.isdigit() else None

        if start and end:
            start_dt = datetime.strptime(start, "%H:%M")
            end_dt = datetime.strptime(end, "%H:%M")
            if end_dt < start_dt:
                return "Lỗi: Giờ kết thúc sớm hơn giờ bắt đầu!"
        
        # (Đã xóa các dòng name, day, time cũ và gộp lại)
        dt = f"{day} {start}".strip() # Dùng start thay vì time

        # GỌI update_event VỚI 6 THAM SỐ
        update_event(eid, name, dt, end, location, reminder_minutes)
        return redirect("/")

    # Logic cho GET request (để điền thông tin cũ vào form)
    parts = event["datetime"].split()
    d = parts[0]
    t = parts[1] if len(parts) > 1 else ""

    # Dùng event.get() hoặc event["key"] để lấy dữ liệu (đã có đủ 6 key trong event)
    return render_template(
        "edit.html", 
        event=event, 
        event_day=d, 
        event_time=t,
        event_endtime=event.get("endtime", ""),
        event_location=event.get("location", ""),           # Lấy dữ liệu location
        event_reminder=event.get("reminder_minutes")        # Lấy dữ liệu reminder
    )
@app.route("/export/json")
def export_json():
    """Lấy tất cả sự kiện và trả về dưới dạng file JSON để tải xuống."""
    
    # 1. Lấy danh sách tất cả sự kiện
    events = get_events()
    
    # 2. Dùng jsonify để chuyển danh sách events (list of dicts) thành JSON Response
    response = jsonify(events)
    
    # 3. Thêm headers để trình duyệt biết đây là file cần download (.json)
    today_str = datetime.now().strftime("%Y%m%d")
    filename = f"calendar_events_{today_str}.json"
    
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    response.headers["Content-Type"] = "application/json"
    
    return response

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
