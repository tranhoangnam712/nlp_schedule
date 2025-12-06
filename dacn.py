# ----------------------------
# Standard Library Imports
# ----------------------------
import re
from datetime import datetime, timedelta
from dateutil import parser, tz
from dateutil.relativedelta import relativedelta, SU, MO, TU, WE, TH, FR, SA

# ----------------------------
# Third-Party Library Imports
# ----------------------------
import requests

# ----------------------------
# Underthesea NLP Imports
# ----------------------------
from underthesea import (
    chunk,
    pos_tag,
    word_tokenize,
    ner
)

local_zone = tz.gettz("Asia/Ho_Chi_Minh")
url = "https://gist.githubusercontent.com/behitek/7d9441c10b3c2739499fc5a4d9ea06fb/raw/db0b7e2f1b27c68fcdc596e2049deac23777219b/teencode.txt"
text = requests.get(url).text
slang_dict = {}
for line in text.strip().split("\n"):
    parts = line.split()
    key = parts[0]
    value = " ".join(parts[1:])
    slang_dict[key] = value
def slang_preprocess(text):
    words = text.split()
    new_words = []
    for w in words:
        if w in slang_dict:
            new_words.append(slang_dict[w])
        else:
            new_words.append(w)
    return " ".join(new_words)

def default_preprocess(text):
  text = text.lower()
  return " ".join(text.split())

def ner_loc_extract(text):
    list_ban = ["lúc","vào","khoảng"]
    list_punctation = [",",".",";","_","-"," "]
    current = []
    result = []
    ner_result = ner(text)
    flag_skip = False
    for each in ner_result:
        if flag_skip:
          flag_skip = False
          continue
        word, tag = each[0], each[-1]
        if tag == 'I-LOC' or tag == 'B-LOC' or word in list_punctation:
          if word in list_ban:
            current = []
            flag_skip = True
            continue
          else:
            current.append(word)
        else:
            if current:
                result.append(" ".join(current))
                current = []
    if current:
        result.append(" ".join(current))
    return result
def rule_base_loc(text):
  pattern = re.compile(r"""
    (?:ở|tại|đến|tới|trên|đối diện|dưới|gần|cạnh|giữa|qua|về|vô)       # Match location prepositions
    \s+                     # One or more spaces
    (                       # Start capture group for location
        [A-Za-zÀ-ỹ0-9\.\-\/ ]+?   # Match letters, numbers, dots, dashes, slashes, spaces (lazy)
        (?=                 # Positive lookahead
            (?:\s+          # One or more spaces
                (?:lúc|khi|để|và|thì|nhưng|nên|với|gặp|họp)\b  # Time/connector words
            |[.!?]          # Or punctuation
            |$               # Or end of string
            )
        )
    )                       # End capture group
  """, re.VERBOSE)
  return pattern.findall(text)
def find_overlap(s1, s2):
    max_overlap = ""

    # Check s1 suffix against s2 prefix
    min_len = min(len(s1), len(s2))
    for i in range(1, min_len + 1):
        if s1[-i:] == s2[:i] and i > len(max_overlap):
            max_overlap = s1[-i:]

    # Check s2 suffix against s1 prefix
    for i in range(1, min_len + 1):
        if s2[-i:] == s1[:i] and i > len(max_overlap):
            max_overlap = s2[-i:]

    return max_overlap
def merge_strings(s1, s2):
    overlap = find_overlap(s1, s2)
    if overlap:
        # If s1 ends with overlap, append the rest of s2
        if s1.endswith(overlap):
            return s1 + s2[len(overlap):]
        # If s2 ends with overlap, append the rest of s1
        elif s2.endswith(overlap):
            return s2 + s1[len(overlap):]
    # No overlap, just join with a space
    return False
def merge_list_of_strings(ner_list,rule_list):
    final = []
    for each1 in ner_list:
        for each2 in rule_list:
            result = merge_strings(each1,each2)
            if result:
              final.append(result)
    if final:
        # Return the longest merged string
        return max(final, key=len)
    else:
        # No merges possible, return the longest single string from both lists
        combined = ner_list + rule_list
        if combined:
            return max(combined, key=len)
        else:
            return ""  # both lists are empty
def extract_location(text):
    ner_list = ner_loc_extract(text)
    rule_base_list = rule_base_loc(text)
    loc = merge_list_of_strings(ner_list,rule_base_list)
    if loc in [",",".",";","_","-"," "]:
      loc = ""
    return loc

# ================== TIME ==================
time_regex = r"(?P<hour>\d{1,2})\s*(?:h|giờ|g|:)(?![A-Za-zÀ-ỹ])(?:\s*(?P<minute>\d{1,2})(?:\s*(?:phút|p))?)?"
time_pattern = re.compile(time_regex)

def extract_all_times(text):
    """
    Extract all time occurrences from text.
    Returns a list of dicts: {'hour', 'minute','start_index'}
    """
    matches = []
    for m in time_pattern.finditer(text):
        matches.append({
            'hour': m.group('hour'),
            'minute': m.group('minute'),
            'start_index': m.start()
        })
    return matches

# ================== DATE ==================
date_regex = r"(?:(?P<ngay>ngày)?\s*(?P<day>\d{1,2})\s*)?(?:(?:tháng|/|-)\s*(?P<month>\d{1,2})\s*)?(?:(?:năm|/|-)\s*(?P<year>\d{4}))?"
date_pattern = re.compile(date_regex)

def extract_all_dates(text):
    """
    Extract all date occurrences from text.
    Returns a list of dicts: {'ngay', 'day', 'month', 'year', 'start_index'}
    """
    matches = []
    for m in date_pattern.finditer(text):
        # ignore empty matches
        if not m.group('day') and not m.group('month') and not m.group('year'):
            continue
        if m.group('day') and not m.group('month') and not m.group('year') and not m.group("ngay"):
            continue
        matches.append({
            'ngay': m.group('ngay'),
            'day': m.group('day'),
            'month': m.group('month'),
            'year': m.group('year'),
            'start_index': m.start()
        })
    return matches

# ================== MERIDIEM ==================
meridiem_regex = r"(?P<meridiem>sáng|trưa|chiều|tối)"
meridiem_pattern = re.compile(meridiem_regex)

def extract_all_meridiems(text):
    """
    Extract all meridiem occurrences from text.
    Returns a list of dicts: {'meridiem', 'start_index'}
    """
    matches = []
    for m in meridiem_pattern.finditer(text):
        matches.append({
            'meridiem': m.group('meridiem'),
            'start_index': m.start()
        })
    return matches

# ================== RELATIVE DATE ==================
relative_date_regex = r"(?P<relative_date>(?:hôm|bữa)?\s*nay|(?:ngày)?\s*mai|ngày hôm sau|(?:ngày)?\s*mốt|(?:chủ nhật|thứ\s*(?:[2-7]|hai|ba|tư|năm|sáu|bảy))(?:\s*(?:tuần tới|tới|tuần sau|tuần này|này))?|đầu tuần\s+(?:tới|sau)|cuối tuần(?:\s+(?:này|sau))?|tháng\s+(?:này|tới|sau)|(?:cuối|đầu)\s+tháng(?:\s+(?:1[0-2]|[1-9]|một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười(?:\s+(?:một|hai))?|sau|tới|này))?|năm\s+(?:nay|tới|sau))"
relative_date_pattern = re.compile(relative_date_regex)

def extract_all_relative_dates(text):
    """
    Extract all relative date occurrences from text.
    Returns a list of dicts: {'relative_date', 'start_index'}
    """
    matches = []
    for m in relative_date_pattern.finditer(text):
        matches.append({
            'relative_date': m.group('relative_date'),
            'start_index': m.start()
        })
    return matches
reminder_regex = r"(?:nhắc|báo|hẹn).*?(?P<reminder>\d{1,2})\s*(?P<minute>phút|p)"
reminder_pattern = re.compile(reminder_regex)
def extract_reminder(text):
    """
    Extract reminder minutes from a sentence.
    Returns a single integer if found, else None.
    """
    match = reminder_pattern.search(text)
    if match:
        return int(match.group('reminder'))
    return None

def find_connector_index(sentence):
    # Connector keywords that usually indicate end time
    pattern = r"\b(?P<connector>đến|tới)\b"
    all_matches = list(re.finditer(pattern, sentence))

    for m in all_matches:
        connector = m.group("connector")
        # Check if this connector is "tới" and is preceded by "tháng", "tuần", or "năm"
        prefix = sentence[max(0, m.start()-6):m.start()]  # look back up to 6 chars
        if len(all_matches) >1 and connector == "tới" and re.search(r"(tháng|tuần|năm)\s*$", prefix):
            continue  # skip this match
        # Split sentence at this connector
        part1 = sentence[:m.start()]
        part2 = sentence[m.end():]
        # Check if both sides have time expressions
        is_part1_have_time = (
            len(extract_all_times(part1)) +
            len(extract_all_dates(part1)) +
            len(extract_all_meridiems(part1)) +
            len(extract_all_relative_dates(part1))
        ) != 0
        is_part2_have_time = (
            len(extract_all_times(part2)) +
            len(extract_all_dates(part2)) +
            len(extract_all_meridiems(part2)) +
            len(extract_all_relative_dates(part2))
        ) != 0
        if is_part1_have_time and is_part2_have_time:
            return m.start()
    return None
def convert_24_format(hour,meridiem):
  if hour <=12:
    if hour ==12 :
      if meridiem == "tối":
        hour = 0
    else:
      if meridiem == "trưa":
        if hour <9:
          hour += 12
      elif meridiem == "chiều":
          hour += 12
      elif meridiem == "tối":
        if hour >4:
          hour += 12
  return hour
# Weekday mapping
weekday_map = {
    "thứ hai": MO, "thứ 2": MO,
    "thứ ba": TU, "thứ 3": TU,
    "thứ tư": WE, "thứ 4": WE,
    "thứ năm": TH, "thứ 5": TH,
    "thứ sáu": FR, "thứ 6": FR,
    "thứ bảy": SA, "thứ 7": SA,
    "chủ nhật": SU
}

# Month mapping
month_map = {
    "một":1,"1":1,"hai":2,"2":2,"ba":3,"3":3,"bốn":4,"tư":4,"4":4,
    "năm":5,"5":5,"sáu":6,"6":6,"bảy":7,"7":7,"tám":8,"8":8,
    "chín":9,"9":9,"mười":10,"10":10,"mười một":11,"11":11,"mười hai":12,"12":12
}

# Meridiem mapping for default times
meridiem_default = {"sáng":(6,0), "trưa":(12,0), "chiều":(17,0), "tối":(21,0)}

def convert_relative_date(rd):
    now = datetime.now(tz=local_zone)
    rd = rd.strip().lower()

    # Simple day offsets
    if rd in ["ngày mai","mai","ngày hôm sau"]:
        return now + timedelta(days=1)
    if rd in ["ngày mốt","mốt"]:
        return now + timedelta(days=2)
    # Weekdays
    for k, weekday in weekday_map.items():
        if rd.startswith(k):
            if rd.endswith("tuần sau") or rd.endswith("tuần tới"):
              return now + relativedelta(days=1)+ relativedelta(weekday=MO(1))+relativedelta(weekday=weekday(1))
            return now +relativedelta(days=1)+ relativedelta(weekday=weekday(1))

    # Start / end of week
    if rd.startswith("đầu tuần"):
        return now +relativedelta(days=1)+ relativedelta(weekday=MO(1))
    if rd.startswith("cuối tuần"):
      if rd.endswith("sau") or rd.endswith("tới"):
        return now +relativedelta(weekday=SU(1))+ relativedelta(days=7)
      return now + relativedelta(weekday=SU(1))

    # Start of month
    if rd.startswith("đầu tháng"):
        if rd.endswith("sau") or rd.endswith("tới"):
            return now.replace(day=1) + relativedelta(months=1)
        for k, m in month_map.items():
            if rd.endswith(k) or rd == "đầu tháng":
                return now.replace(day=1, month=m if rd != "đầu tháng" else now.month,
                                   hour=0, minute=0, second=0, microsecond=0)
        return now.replace(day=1)
    # End of month
    if rd.startswith("cuối tháng"):
        if rd.endswith("sau") or rd.endswith("tới"):
            return now.replace(day=1) + relativedelta(months=1) + relativedelta(day=31)
        for k, m in month_map.items():
            if rd.endswith(k) or rd == "cuối tháng":
                return (now.replace(day=1, month=m if rd != "cuối tháng" else now.month)
                        + relativedelta(day=31))
        return now.replace(day=1) + relativedelta(day=31)

    # Next month / year
    if rd in ["tháng tới","tháng sau"]:
        return now.replace(day=1) + relativedelta(months=1)
    if rd in ["năm tới","năm sau"]:
        return now.replace(day=1) + relativedelta(years=1)

    # Default: today
    return now
def update_if_not_none(update, fields={'day','month','year'}):
    """
    Extracts allowed fields from a dict or datetime object, skipping None values.
    Returns a dictionary ready for .update().
    """
    if isinstance(update, dict):
        # dict: filter by allowed fields and not None
        return {k: v for k, v in update.items() if k in fields and v is not None}
    elif isinstance(update, (datetime,)):
        # datetime: extract allowed fields
        result = {}
        for field in fields:
            # getattr(datetime, field) exists for 'year', 'month', 'day', 'hour', 'minute', 'second'
            if hasattr(update, field):
                result[field] = getattr(update, field)
        return result
    else:
        raise TypeError("update must be a dict or datetime object")

def extract_start_end_time(sentence):
    now = datetime.now(tz=local_zone)
    start_h, start_m = 0,0
    end_h, end_m = 0, 0
    slot_start = None
    slot_end = None
    slot_mer_start = None
    slot_mer_end = None
    # Extracted entities (assume your extractor functions return lists of dicts)
    ext_times = extract_all_times(sentence)
    ext_meridiems = extract_all_meridiems(sentence)
    ext_dates = extract_all_dates(sentence)

    ext_relative_dates = extract_all_relative_dates(sentence)

    # Default start/end values
    start = dict(hour=start_h, minute=start_m,
                 day=now.day, month=now.month, year=now.year)
    end = dict(hour=end_h, minute=end_m,
               day=now.day, month=now.month, year=now.year)

    # Determine if the sentence has an end time
    have_end_time = find_connector_index(sentence) is not None

    # Helper: convert time + meridiem to 24h
    def get_hour_minute(time, meridiem=None):
        if meridiem:
            return convert_24_format(int(time['hour']), meridiem['meridiem']), time.get('minute',0)
        return time['hour'], time.get('minute',0)

    # Connector index in sentence
    connector_idx = find_connector_index(sentence) or float('inf')
    # Assign start/end times
    if have_end_time:
        for each in ext_times:
          if each['start_index'] < connector_idx:
            slot_start = each
          else:
            slot_end = each
        for each in ext_meridiems:
          if each['start_index'] < connector_idx:
            slot_mer_start = each
          else:
            slot_mer_end = each
        if slot_start:start_h, start_m = get_hour_minute(slot_start, slot_mer_start) if slot_mer_start else get_hour_minute(slot_start)
        elif slot_mer_start: start_h, start_m = meridiem_default[slot_mer_start['meridiem']]
        if slot_end:end_h, end_m = get_hour_minute(slot_end, slot_mer_end) if slot_mer_end else get_hour_minute(slot_end)
        elif slot_mer_end: end_h, end_m = meridiem_default[slot_mer_end['meridiem']]
        #relative date
        rdate = convert_relative_date(ext_relative_dates[0]['relative_date']) if ext_relative_dates else None
        rdate_end = convert_relative_date(ext_relative_dates[1]['relative_date']) if len(ext_relative_dates) == 2 else None
        if rdate:
          start.update(update_if_not_none(rdate))
        if rdate_end:
          end.update(update_if_not_none(rdate_end))
        elif rdate:
          end.update(update_if_not_none(rdate))
        if ext_dates:
          start.update(update_if_not_none(ext_dates[0]))
          if len(ext_dates) == 2:
            end.update(update_if_not_none(ext_dates[1]))
          else:
            end.update(update_if_not_none(ext_dates[0]))
    else:
      if ext_times:start_h, start_m = get_hour_minute(ext_times[0], ext_meridiems[0]) if ext_meridiems else get_hour_minute(ext_times[0])
      elif ext_meridiems:start_h, start_m = meridiem_default[ext_meridiems[0]['meridiem']]
      #relative date
      rdate = convert_relative_date(ext_relative_dates[0]['relative_date']) if ext_relative_dates else None
      if rdate:start.update(update_if_not_none(rdate))
      #absolute date
      if ext_dates:start.update(update_if_not_none(ext_dates[0]))
    start.update(update_if_not_none({"hour": start_h, "minute": start_m}, {"hour", "minute"}))
    end.update(update_if_not_none({"hour": end_h, "minute": end_m}, {"hour", "minute"}))
    return start, end, have_end_time

def extract_event(sentence):
    ner_result = ner(sentence)
    allowed_pos_tag = ["V","N","Nc","A","C","FW","Nb","B","Ab","Vb","Vy","P","Ny","Np","L","M"]
    ban_key_word = ["tới","lúc","có","h","phải","được","mốt"]
    exceptional_word = ['với']
    event = []
    new = True
    for each in ner_result:
        word, tag = each[0], each[1]
        if new :
          if tag == "V" or tag == "Vb" or tag == "Vy":
            event.append(word)
            new = False
        else:
          if tag in allowed_pos_tag or word in exceptional_word:
            event.append(word)
          else:
            for ban_word in ban_key_word:
              while ban_word in event:
                event.remove(ban_word)
            if len(event) == 0:
              new = True
            else:
              break
    return " ".join(event).strip()


def format_datetime(dt_dict):
    """
    Convert a dictionary with keys: year, month, day, hour, minute
    (strings or integers) into ISO 8601 string: YYYY-MM-DDTHH:MM:SS
    """
    now = datetime.now(tz=local_zone)
    return datetime(
        year=int(dt_dict['year'] or now.year),
        month=int(dt_dict['month'] or 0),
        day=int(dt_dict['day'] or 1),
        hour=int(dt_dict['hour'] or 0),
        minute=int(dt_dict['minute'] or 0)
    ).isoformat()

def extract_event_info(sentence):
    start, end, have_end_time = extract_start_end_time(sentence)
    if have_end_time:
      end_time_value = format_datetime(end)
    else:
      end_time_value = None
    event_data = {
        "event": extract_event(sentence),
        "start_time": format_datetime(start),
        "end_time": end_time_value,
        "location": extract_location(sentence),
        "reminder_minutes": extract_reminder(sentence)
    }
    return event_data

extract_event_info("thứ 5 tuần sau đi uống cafe với sếp từ 8h đến 10 giờ 30 ,nhắc tui trước 60p")

extract_event_info("cuối tuần này từ 6h sáng đến tối đi chơi.")

extract_event_info("thứ 2 từ sáng tới 9h học yoga ở trung tâm.nhắc tui trước 20p")

extract_event_info("tháng tới ngày 15 lúc 16h họp kế hoạch.")

test_sentences = [
    "Họp nhóm từ 14h đến 16h ngày mai ở phòng 302, nhắc tui trước 10 phút.",
    "Đi dã ngoại từ 7h30 đến 12h thứ Bảy tới tại công viên trung tâm.",
    "Tháng tới vào ngày 5 lúc 9h có cuộc họp với sếp ở văn phòng chính.",
    "Năm sau khoảng đầu tháng 3 tôi đi công tác Hà Nội trong 3 ngày.",
    "Đầu tháng này lúc 8h sáng họp team, chuẩn bị tài liệu trước 15p.",
    "Cuối tháng tới từ 10h đến 12h có lịch gặp khách hàng lớn.",
    "Sáng mai tầm 6h chạy bộ ở công viên Tao Đàn.",
    "Trưa ngày mốt lúc 11h30 đi ăn cùng đối tác.",
    "Ngày kia từ 9h đến 11h có lớp tập huấn ở phòng 204.",
    "Tuần sau vào thứ Ba hoặc thứ Tư lúc 15h đều họp được.",
    "Chiều nay khoảng 16h họp online với team Nhật.",
    "Tháng sau ngày 12 có workshop từ 8h đến 10h.",
    "Tối mai lúc 20h đi xem phim với đám bạn.",
    "Đầu tuần sau họp dự án lúc 9h ở văn phòng A.",
    "Cuối tuần này từ 6h sáng đến trưa đi leo núi.",
    "Thứ Sáu tuần tới 7h có buổi gặp khách quan trọng.",
    "Sáng ngày mai 8h học lập trình Python.",
    "Ngày 25 tháng này từ 14h đến 16h họp phòng nhân sự.",
    "Quý sau có cuộc họp chiến lược vào ngày 3 lúc 10h.",
    "Ngày mai lúc 17h đi bơi, nhắc tui trước 20 phút.",
    "Tối nay 19h họp zoom với nhóm.",
    "Tháng tới lúc 14h ngày 8 có buổi training.",
    "Sáng thứ Hai tới 9h học yoga ở trung tâm.",
    "Chiều nay 13h30 gặp Minh ở quán cà phê.",
    "Tối thứ Bảy này 18h đi ăn BBQ.",
    "Cuối tháng nay có cuộc họp nội bộ lúc 15h.",
    "Ngày mai trong khoảng 7h đến 8h phải đi lấy hàng.",
    "Năm sau ngày 2/1 lúc 10h có lễ khai giảng.",
    "Ngày mốt lúc 6h sáng họp khẩn cấp.",
    "Thứ Tư tuần sau từ 15h đến 16h30 tập gym.",
    "Tối mai khoảng 20h hoặc 20h30 đi dạo hồ.",
    "Thứ Bảy tới 8h họp nhanh 10 phút.",
    "Ngày kia 10h đi nộp hồ sơ.",
    "Tháng tới ngày 28 có sự kiện lớn từ 9h đến 12h.",
    "Sáng mai lúc 5h chạy bộ, báo trước 5p.",
    "Chiều mai khoảng 3h họp dự án.",
    "Ngày mai 14h họp marketing, 16h gặp khách.",
    "Cuối năm nay có hội thảo lúc 9h sáng.",
    "Tháng sau từ 7h đến 9h tổ chức tuyển dụng.",
    "Tối nay 21h họp team Mỹ.",
    "Ngày mai sáng khoảng 8h đi mua sắm.",
    "Thứ Hai tới 14h họp offline và 15h họp online.",
    "Ngày 10 tháng sau từ 13h đến 15h học kỹ năng.",
    "Sáng Chủ Nhật tuần này 7h leo núi.",
    "Trưa mai gặp đối tác lúc 12h.",
    "Ngày mốt 19h xem bóng đá với nhóm.",
    "Ngày kia sáng 9h làm bài test.",
    "Chiều thứ Sáu này lúc 17h họp phòng nhân sự.",
    "Đầu năm sau vào ngày 4 lúc 8h khai chương.",
    "Cuối quý này ngày 29 họp tổng kết.",
    "Sáng ngày 15 tháng này lúc 7h có buổi training.",
    "Ngày mai khoảng từ 10h đến 11h họp nhanh.",
    "Tháng tới 6h sáng có buổi chạy marathon.",
    "Ngày kia 18h ăn tối với khách hàng.",
    "Thứ Ba tuần sau từ 9h đến 12h hội thảo.",
    "Cuối tuần này 10h đi siêu thị.",
    "Tháng này ngày 20 lúc 13h học kỹ năng mềm.",
    "Ngày mai 6h30 đi đón bạn.",
    "Ngày mốt khoảng 14h30 họp với giám đốc.",
    "Tối mai từ 19h đến 20h tập yoga.",
    "Sáng thứ Hai này lúc 8h họp với HR.",
    "Cuối tháng này 9h phỏng vấn ứng viên.",
    "Tháng sau ngày 3 lúc 15h workshop UI/UX.",
    "Ngày kia từ 10h đến 12h gặp sếp.",
    "Tối nay 18h30 ăn tối cùng team.",
    "Thứ Sáu tuần này 7h họp dự án mới.",
    "Tuần tới vào ngày 6 lúc 14h có lớp học.",
    "Sáng mai khoảng 9h hoặc 9h30 đều được.",
    "Ngày 2 tháng sau 11h họp phòng kế toán.",
    "Thứ Bảy này từ 8h đến 11h tập võ.",
    "Ngày mốt sáng 10h đi khám bệnh.",
    "Ngày mai trong khoảng 13h đến 14h họp gấp.",
    "Cuối tuần sau 6h sáng đi phượt Đà Lạt.",
    "Tối mai lúc 21h họp khẩn.",
    "Ngày kia khoảng 15h họp nội bộ.",
    "Thứ Năm tuần tới 16h gặp đối tác Nhật.",
    "Ngày 12 tháng này 8h họp review sprint.",
    "Sáng mai lúc 4h dậy chuẩn bị hành lý.",
    "Ngày mai 18h30 live stream với team.",
    "Ngày mốt 13h học lớp nâng cao.",
    "Cuối tháng sau từ 14h đến 16h họp tổng hợp.",
    "Đầu tháng sau ngày 2 có lịch training.",
    "Ngày kia lúc 7h sáng họp nhanh.",
    "Ngày mai khoảng 17h gặp mentor.",
    "Sáng thứ Tư tới 9h học thêm.",
    "Tối nay từ 22h đến 23h họp muộn.",
    "Ngày mốt 6h chạy bộ với bạn.",
    "Ngày mai 11h ăn trưa công ty.",
    "Tháng tới ngày 15 lúc 16h họp kế hoạch.",
    "Sáng nay 8h đi học lớp TOEIC.",
    "Ngày kia 12h họp online.",
    "Cuối ngày mai khoảng 18h đi siêu thị.",
    "Thứ Sáu tuần sau 9h học kỹ năng mềm.",
    "Đầu tuần tới từ 10h đến 11h họp bàn.",
    "Ngày 7 tháng này 15h gặp coach.",
    "Tối mai 19h họp nội bộ, nhắc tui trước 30p.",
    "Ngày mốt 20h đi xem show diễn.",
    "Ngày kia từ 16h đến 18h buổi training QA.",
    "Thứ Hai tuần sau lúc 7h họp quan trọng."
]

