# 🗓️Personal Schedule Assistant
## Ứng dụng quản lý lịch trình cá nhân tích hợp xử lý tiếng Việt (NLP)

# 📌 Giới thiệu

Personal Schedule Assistant là ứng dụng giúp người dùng quản lý lịch trình cá nhân bằng tiếng Việt tự nhiên.
Hệ thống cho phép nhập câu tiếng Việt tự do như:

“Nhắc tôi họp nhóm lúc 10 giờ sáng mai ở phòng 302, nhắc trước 15 phút.”

Ứng dụng sẽ tự động trích xuất sự kiện, thời gian, địa điểm và nhắc nhở, sau đó lưu trữ vào cơ sở dữ liệu và hiển thị lịch theo ngày/tuần/tháng.

Ứng dụng hoạt động cục bộ, không cần Internet.

# 🎯 Mục tiêu

Quản lý đầy đủ các sự kiện cá nhân: thêm / sửa / xóa / tìm kiếm.

Tích hợp NLP tiếng Việt để phân tích câu lệnh tự nhiên.

Lưu trữ cục bộ bằng SQLite hoặc JSON.

Tự động nhắc nhở bằng pop-up đúng thời gian.

Hoạt động ổn định, dễ sử dụng và dễ mở rộng.

🧠 Kiến trúc NLP (Hybrid Model)

Module NLP sử dụng kiến trúc Hybrid:

Model-based: Underthesea cho POS tagging + NER để xử lý vị trí 

Rule-based: Regex, rules thủ công để xử lý thời gian,sự kiện


## ⚙️ Chức năng chính
### ✔️ 1. Nhập câu tiếng Việt tự do

Ví dụ:

“Nhắc tôi họp với team lúc 3h chiều mai.”

“10h sáng thứ Hai tới có hẹn với bác sĩ.”

### ✔️ 2. Trích xuất thông tin sự kiện

Tên sự kiện

Thời gian bắt đầu / kết thúc

Địa điểm

Nhắc trước bao nhiêu phút

### ✔️ 3. Quản lý sự kiện

Thêm/Sửa/Xóa/Tìm kiếm

Hiển thị lịch theo ngày / tuần / tháng

### ✔️ 4. Lưu trữ cục bộ

SQLite

Hoặc file JSON

### ✔️ 5. Hệ thống nhắc nhở

Kiểm tra mỗi 60 giây

Pop-up thông báo

Không làm treo app

### ✔️ 6. Xuất dữ liệu

File .ics (Google Calendar import)

File .json

## 🛠️ Công nghệ sử dụng

Python 3.10+

Underthesea (POS Tagging, NER)

dateutil (Xử lý thời gian tương đối)

SQLite3

FlaskFlask

## 📦 Cài đặt
### 1. Clone project
```bash
git clone https://github.com/tranhoangnam712/nlp_schedule.git
cd nlp_schedule
```
### 2. Cài dependencies
```bash
pip install -r requirements.txt
```
### ▶️ Chạy ứng dụng
```bash
python script.py
``` 