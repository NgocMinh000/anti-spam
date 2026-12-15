"""Phrase bank for synthetic V9 reports. Synthetic text only, written for this benchmark.

A legitimate report is built from an opener, a place, an establishment, one or
two behaviours of a violation group, a time phrase and a closer. A family is the
skeleton (group, behaviour, establishment, structure): every surface variant of a
family stays inside one data split.
"""

ESTABLISHMENTS = {
    1: ["quán karaoke", "nhà nghỉ", "quán bar", "cơ sở massage", "tiệm cầm đồ", "quán game bắn cá", "cơ sở xăm hình"],
    2: ["quán cà phê", "nhà nghỉ", "khách sạn mini", "cơ sở massage", "quán karaoke", "tiệm cầm đồ"],
    3: ["quán karaoke", "quán bar", "vũ trường", "nhà hàng", "quán nhậu", "nhà nghỉ"],
    4: ["nhà nghỉ", "khách sạn mini", "nhà trọ", "homestay", "căn hộ cho thuê theo ngày"],
    5: ["quán karaoke", "nhà nghỉ", "cơ sở massage", "quán bar", "quán cà phê", "quán game"],
    6: ["tiệm cầm đồ", "cửa hàng cầm đồ", "dịch vụ cầm đồ", "cơ sở cho vay cầm cố"],
    7: ["quán karaoke", "quán nhậu", "quán bar", "nhà hàng tiệc cưới", "quán bia hơi", "xưởng sửa xe"],
    8: ["quán karaoke", "nhà nghỉ", "quán bar", "nhà trọ", "xưởng may", "kho hàng", "khách sạn mini"],
    9: ["cửa hàng", "quán karaoke", "cửa hàng điện thoại", "tiệm tạp hóa", "nhà hàng", "cơ sở kinh doanh"],
}

BEHAVIOURS = {
    1: [
        "kinh doanh chui, chưa có giấy chứng nhận đủ điều kiện về an ninh trật tự",
        "mở cửa đón khách nhưng không có giấy phép kinh doanh",
        "mới khai trương mà chưa xin giấy phép gì",
        "đóng cửa bên ngoài nhưng bên trong vẫn lén lút đón khách",
        "bị đình chỉ rồi mà vẫn mở lại hoạt động",
        "chủ quán nói không cần xin phép vẫn mở được",
        "treo biển hoạt động nhưng không có giấy chứng nhận ANTT",
        "hoạt động không đăng ký, không có giấy tờ gì",
        "kinh doanh trong nhà dân, không đăng ký với cơ quan chức năng",
        "hoạt động lén lút, không treo biển hiệu",
        "đã bị thu hồi giấy phép nhưng vẫn tiếp tục kinh doanh",
        "chưa được cấp phép mà đã nhận khách mấy tháng nay",
    ],
    2: [
        "đăng ký bán cà phê nhưng thực tế kinh doanh karaoke",
        "giấy phép ghi địa chỉ khác nhưng lại hoạt động ở đây",
        "thuê lại giấy phép của người khác để kinh doanh",
        "cho người khác mượn giấy phép đứng tên",
        "kinh doanh thêm ngành nghề không có trong giấy phép",
        "đăng ký nhà nghỉ nhưng biến thành chỗ ăn nhậu hát hò",
        "không còn đủ điều kiện an ninh trật tự sau khi được cấp phép",
        "đổi chủ nhưng vẫn dùng giấy phép cũ",
        "mở rộng thêm cơ sở thứ hai dùng chung một giấy phép",
        "đăng ký bán hàng ăn uống nhưng tổ chức cho khách hát",
        "giấy phép đứng tên người khác, chủ thật không có giấy tờ",
        "kinh doanh sai địa điểm đã đăng ký",
    ],
    3: [
        "hoạt động quá giờ quy định",
        "mở đến 2 giờ sáng vẫn chưa đóng cửa",
        "quá 12 giờ đêm vẫn đón khách",
        "hết giờ nhưng kéo rèm cho khách hát tiếp",
        "đóng cửa ngoài nhưng bên trong vẫn hoạt động sau nửa đêm",
        "đêm nào cũng hoạt động tới gần sáng",
        "quá giờ cho phép mà vẫn bán rượu cho khách",
        "sau 24 giờ vẫn cho khách vào phòng",
        "hoạt động thâu đêm",
        "khuya rồi vẫn tấp nập khách ra vào",
        "mở cửa cả đêm, không theo giờ quy định",
    ],
    4: [
        "không khai báo tạm trú cho khách",
        "nhận khách không có giấy tờ tùy thân",
        "khách ở lâu ngày mà không đăng ký lưu trú",
        "cho người nước ngoài thuê phòng không thông báo lưu trú",
        "nhiều người lạ ra vào thuê phòng không trình căn cước",
        "cho khách lưu trú quá thời hạn",
        "không ghi sổ lưu trú, không báo công an phường",
        "cho thuê phòng theo giờ không kiểm tra giấy tờ",
        "có nhiều thanh niên lạ ở trọ không khai báo",
        "chủ trọ không đăng ký tạm trú cho người thuê",
        "nhận khách nửa đêm không cần giấy tờ",
    ],
    5: [
        "có dấu hiệu hoạt động mại dâm",
        "tổ chức đánh bạc ăn tiền",
        "có người sử dụng ma túy, bay lắc",
        "bán bóng cười cho khách",
        "nhân viên nữ mời khách vào phòng kín",
        "tụ tập đánh bài ăn tiền",
        "tổ chức ghi lô đề",
        "có mùi lạ, nghi sử dụng ma túy",
        "mở nhạc sàn cho khách bay lắc",
        "có người môi giới gái mại dâm",
        "tổ chức cá độ bóng đá",
        "khách hút bóng cười, có dấu hiệu dùng chất cấm",
    ],
    6: [
        "nhận cầm xe máy không có giấy tờ",
        "nhận cầm điện thoại không rõ nguồn gốc",
        "cho vay lãi nặng",
        "không lập hợp đồng cầm cố",
        "thu lãi cắt cổ, ép người vay",
        "nhận cầm đồ ăn trộm",
        "cho vay nặng lãi rồi thuê người đến siết nợ",
        "cầm xe không kiểm tra đăng ký chính chủ",
        "nhận cầm laptop của học sinh không có giấy tờ",
        "lãi suất cao gấp nhiều lần quy định",
        "giữ giấy tờ tùy thân của người vay trái phép",
    ],
    7: [
        "hát karaoke ồn ào sau 22 giờ",
        "mở nhạc rất to gây ồn",
        "khách say xỉn la hét gây mất trật tự",
        "dùng loa thùng công suất lớn",
        "khách tụ tập cãi nhau, đánh nhau trước cửa",
        "khách rú ga xe máy ngoài đường",
        "ồn ào cả đêm, người dân không ngủ được",
        "tiếng nhạc dội sang nhà bên cạnh",
        "gõ búa, máy móc chạy ầm ầm ban đêm",
        "khách nhậu hò hét đến khuya",
        "tiếng bass rung cả cửa kính nhà dân",
    ],
    8: [
        "không có lối thoát nạn",
        "bình chữa cháy hết hạn",
        "chặn lối thoát hiểm bằng hàng hóa",
        "cơi nới thêm tầng bằng vật liệu dễ cháy",
        "không có thiết bị báo cháy",
        "câu móc điện chằng chịt",
        "khóa cửa thoát hiểm khi có khách",
        "ngăn phòng bằng vách xốp dễ cháy",
        "để bình ga sát đường dây điện",
        "tự ý thay đổi kết cấu, bịt kín cửa sổ",
        "không có hệ thống chữa cháy tự động",
        "chứa hàng dễ cháy ngay cầu thang",
    ],
    9: [
        "bán hàng giả, hàng nhập lậu",
        "bán rượu không rõ nguồn gốc",
        "bán thuốc lá điện tử",
        "bán hàng cấm cho học sinh",
        "có hành vi vi phạm pháp luật",
        "bán pháo lậu",
        "bán điện thoại trộm cắp",
        "tàng trữ hàng không có hóa đơn",
        "chủ cơ sở đe dọa hành hung người dân",
        "bán thuốc không rõ nguồn gốc",
        "làm giả tem nhãn sản phẩm",
    ],
}

# Second behaviour joined with "và", giving one extra label. Ordered pairs (primary, extra).
EXTRA_PAIRS = [(3, 7), (7, 3), (4, 5), (5, 4), (1, 8), (8, 1), (2, 4), (6, 9), (5, 3)]

STREETS = ["Lê Lợi", "Trần Hưng Đạo", "Nguyễn Trãi", "Hai Bà Trưng", "Phan Đình Phùng", "Kim Mã",
           "Láng Hạ", "Hoàng Hoa Thám", "Đội Cấn", "Giải Phóng", "Minh Khai", "Bạch Mai",
           "Tôn Đức Thắng", "Xã Đàn", "Thái Hà", "Trường Chinh", "Cầu Giấy", "Xuân Thủy",
           "Lạc Long Quân", "Âu Cơ", "Nghi Tàm", "Lý Thường Kiệt", "Hàng Bông", "Tạ Hiện",
           "Nguyễn Văn Cừ", "Ngọc Lâm", "Lĩnh Nam", "Tam Trinh", "Định Công", "Kim Giang"]
PLACES = ["ở số {n} đường {s}", "tại ngõ {n} {s}", "gần chợ {s}", "đối diện trường {s}",
          "trong ngõ {n} phố {s}", "số {n} {s}", "cuối đường {s}", "khu tập thể {s}", "ngách {n}/{m} {s}"]
TIMES = ["tối nay", "đêm qua", "mấy hôm nay", "lúc {h} giờ", "hôm qua", "suốt tuần nay",
         "từ chiều đến giờ", "tối hôm kia", "gần đây", "cả tháng nay", ""]
OPENERS = ["", "", "Báo cáo:", "Tôi muốn phản ánh", "Đề nghị cơ quan chức năng kiểm tra",
           "Kính gửi công an phường,", "Phản ánh:", "Cho tôi hỏi,", "Xin báo"]
CLOSERS = ["", "", "Đề nghị xử lý.", "Mong được kiểm tra sớm.", "Người dân rất bức xúc.",
           "Xin cảm ơn.", "Đề nghị công an vào cuộc.", "Mong cơ quan chức năng làm rõ."]
STRUCTURES = [
    "{op} {est} {place} {beh} {time}. {cl}",
    "{op} {time} {est} {place} {beh}. {cl}",
    "{est} {place} {beh}, {cl}",
    "{op} ở {place2} có {est} {beh}. {cl}",
]
# Short and blunt real reports: hard negatives for the spam filter.
SHORT = {
    1: "{est} {place} ko có giấy phép", 2: "{est} {place} kinh doanh sai phép",
    3: "{est} {place} mở quá giờ", 4: "{est} {place} ko khai báo khách",
    5: "{est} {place} có đánh bạc", 6: "{est} {place} cho vay nặng lãi",
    7: "{est} {place} hát to quá", 8: "{est} {place} ko có lối thoát hiểm",
    9: "{est} {place} bán hàng lậu",
}

ADVERTISING = [
    "Vay tiền nhanh lãi suất thấp, giải ngân trong ngày, liên hệ {phone}",
    "Nhận làm bằng đại học, chứng chỉ các loại, gọi {phone}",
    "Tuyển cộng tác viên online thu nhập {k}00k/ngày, kết bạn zalo {phone}",
    "Bán sim số đẹp giá rẻ, liên hệ {phone}",
    "Nhận quà miễn phí, bấm vào link bit.ly/qua{k}{k} để nhận",
    "Cá cược bóng đá uy tín, nạp lần đầu tặng {k}0%",
    "Đất nền giá rẻ sổ đỏ chính chủ, gọi ngay {phone}",
    "Hỗ trợ vay tín chấp chỉ cần căn cước, duyệt 5 phút {phone}",
    "Dịch vụ hút bể phốt giá rẻ {phone}",
    "Shop quần áo giảm giá {k}0% hôm nay, inbox ngay",
    "Kiếm tiền tại nhà, việc nhẹ lương cao, liên hệ {phone}",
    "Mua bán tài khoản ngân hàng giá cao, liên hệ {phone}",
]
NONSENSE = ["test", "alo", "alo alo", "123", "asdfgh", "hhhhh", "ok", "a", ".", "thử app",
            "kiểm tra xem gửi được không", "abc", "xin chào", "gửi thử", "qwerty", "??", "hi",
            "{k}{k}{k}", "aaaa", "chào admin"]
PRANK = [
    (3, "{est} {place} có người ngoài hành tinh hát quá giờ"),
    (4, "nhà nghỉ {place} chứa cả đàn khủng long không khai báo"),
    (6, "tiệm cầm đồ {place} nhận cầm cả mặt trăng"),
    (7, "{est} {place} ồn quá, con mèo nhà tôi không ngủ được, bắt chủ quán đi"),
    (5, "{est} {place} đánh bạc bằng kẹo mút, đề nghị bắt hết"),
    (8, "{est} {place} không có lối thoát hiểm cho siêu nhân"),
    (1, "{est} {place} kinh doanh chui, chủ quán là người vô hình"),
    (9, "{est} {place} bán trà sữa quá ngon, đề nghị xử lý"),
]
HARASSMENT = [
    "nhà ông {name} số {n} {s} toàn đồ lừa đảo, bắt hết đi",
    "mụ {name} bán hàng láo toét, công an xử nó đi",
    "thằng {name} hàng xóm khó chịu, đề nghị đuổi khỏi khu này",
    "con {name} ngõ {n} {s} ăn nói hỗn, bắt nó lên phường",
    "gia đình {name} số {n} {s} đáng ghét, kiểm tra cho tôi",
]
NAMES = ["Lan", "Hùng", "Tú", "Mai", "Bình", "Hoa", "Dũng", "Nga", "Tuấn", "Hương"]
