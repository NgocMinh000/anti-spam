"""The nine violation groups. Codes are stable identifiers used in labels and output."""

CATEGORIES = (
    (1, "Kinh doanh không phép",
     "Kinh doanh khi chưa được cấp Giấy chứng nhận đủ điều kiện về ANTT (hoạt động chui)."),
    (2, "Kinh doanh sai phép",
     "Sai địa điểm, sai ngành nghề, cho mượn hoặc thuê giấy phép, không duy trì điều kiện ANTT."),
    (3, "Quá giờ quy định",
     "Hoạt động quá giờ cho phép, phổ biến ở karaoke, vũ trường, quán bar, cơ sở lưu trú."),
    (4, "Không khai báo cư trú",
     "Không thông báo lưu trú, nhận khách không có giấy tờ tùy thân, lưu trú quá thời hạn."),
    (5, "Tệ nạn xã hội",
     "Để xảy ra mại dâm, đánh bạc, sử dụng trái phép ma túy, bay lắc, bóng cười."),
    (6, "Vi phạm cầm đồ",
     "Cầm cố tài sản không rõ nguồn gốc, không lập hợp đồng, cho vay lãi nặng."),
    (7, "Tiếng ồn trật tự",
     "Gây tiếng ồn vượt mức, nhất là sau 22h, hoặc gây mất trật tự công cộng."),
    (8, "Vi phạm an toàn PCCC",
     "Không bảo đảm lối thoát nạn, thiếu thiết bị PCCC, tự ý thay đổi kết cấu."),
    (9, "Vi phạm pháp luật",
     "Hành vi vi phạm pháp luật khác của cơ sở kinh doanh."),
)
CODES = tuple(code for code, _, _ in CATEGORIES)
NAMES = {code: name for code, name, _ in CATEGORIES}
FALLBACK = 9
SPAM_TYPES = ("ADVERTISING", "NONSENSE", "PRANK", "FLOOD", "HARASSMENT")
