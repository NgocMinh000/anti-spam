#!/usr/bin/env python3
"""
Complete structured catalogs matching 02, 03, 04, 05 specifications:
- 6 regions (with 6 TINH cities), 40+ streets & landmarks per region
- 73 establishment types with colloquial Vietnamese aliases & multi-category mapping
- 150 violation behaviours (1.01..9.19) with rich compositional phrasing
- 32 spam subtypes & 44 hard cases (HN01..HN20, HP01..HP12, HC01..HC12)
- Rich Vietnamese vocabulary pools (openings, closings, dialects, personas, details)
"""

REGIONS = {
    "HN": [(21.0285, 105.8542, 8.0, "Hà Nội")],
    "HCM": [(10.7769, 106.7009, 9.0, "TP.HCM")],
    "DN": [(16.0544, 108.2022, 5.0, "Đà Nẵng")],
    "HP": [(20.8449, 106.6881, 5.0, "Hải Phòng")],
    "CT": [(10.0452, 105.7469, 5.0, "Cần Thơ")],
    "TINH": [
        (21.1861, 106.0763, 3.0, "Bắc Ninh"),
        (20.4200, 106.1683, 3.0, "Nam Định"),
        (18.6796, 105.6813, 3.0, "Vinh"),
        (21.5942, 105.8482, 3.0, "Thái Nguyên"),
        (12.6667, 108.0383, 3.0, "Buôn Ma Thuột"),
        (10.3864, 105.4352, 3.0, "Long Xuyên"),
    ],
}

STREETS = {
    "HN": [
        "Trần Duy Hưng", "Kim Mã", "Láng Hạ", "Tạ Hiện", "Hàng Bông", "Giải Phóng",
        "Minh Khai", "Nguyễn Trãi", "Cầu Giấy", "Xuân Thủy", "Lạc Long Quân", "Âu Cơ",
        "Tôn Đức Thắng", "Xã Đàn", "Thái Hà", "Kim Giang", "Định Công", "Lĩnh Nam",
        "Tam Trinh", "Ngọc Lâm", "Nguyễn Văn Cừ", "Phố Huế", "Bà Triệu", "Chùa Bộc",
        "Tây Sơn", "Nguyễn Chí Thanh", "Huỳnh Thúc Kháng", "Trung Kính", "Vũ Phạm Hàm",
        "Lê Văn Lương", "Tố Hữu", "Hoàng Quốc Việt", "Phạm Văn Đồng", "Hồ Tùng Mậu",
        "Trường Chinh", "Bạch Mai", "Trương Định", "Tân Mai", "Nguyễn Xiển", "Khuất Duy Tiến",
        "Đội Cấn", "Liễu Giai", "Văn Cao", "Thụy Khuê", "Nguyễn Khánh Toàn", "Dương Quảng Hàm",
    ],
    "HCM": [
        "Bùi Viện", "Phạm Ngũ Lão", "Lê Văn Sỹ", "Nguyễn Trãi", "Cách Mạng Tháng Tám",
        "Phan Xích Long", "Quang Trung", "Lê Đức Thọ", "Âu Cơ", "Tô Hiến Thành",
        "Sư Vạn Hạnh", "Nguyễn Thị Minh Khai", "Võ Văn Ngân", "Kha Vạn Cân", "Lê Lợi",
        "Nguyễn Huệ", "Đồng Khởi", "Hai Bà Trưng", "Điện Biên Phủ", "Xô Viết Nghệ Tĩnh",
        "Phan Đăng Lưu", "Hoàng Văn Thụ", "Cộng Hòa", "Trường Chinh", "Lũy Bán Bích",
        "Hòa Bình", "Lạc Long Quân", "3 Tháng 2", "Lý Thường Kiệt", "Hùng Vương",
        "An Dương Vương", "Nguyễn Văn Cừ", "Trần Hưng Đạo", "Nguyễn Thị Thập", "Lê Văn Lương",
        "Huỳnh Tấn Phát", "Nguyễn Duy Trinh", "Đỗ Xuân Hợp", "Lê Văn Việt", "Phạm Văn Đồng",
        "Nguyễn Oanh", "Phan Văn Trị", "Lê Quang Định", "Bạch Đằng", "Nơ Trang Long",
    ],
    "DN": [
        "Bạch Đằng", "Nguyễn Văn Linh", "Hoàng Diệu", "Lê Duẩn", "Ông Ích Khiêm",
        "Hùng Vương", "Điện Biên Phủ", "Hàm Nghi", "Núi Thành", "Trưng Nữ Vương",
        "Nguyễn Tất Thành", "Tôn Đức Thắng", "Ngô Quyền", "Ngũ Hành Sơn", "Lê Văn Hiến",
        "Võ Nguyên Giáp", "Phạm Văn Đồng", "Nguyễn Hữu Thọ", "Cách Mạng Tháng Tám",
        "Lê Thanh Nghị", "Xô Viết Nghệ Tĩnh", "2 Tháng 9", "Phan Châu Trinh", "Lý Tự Trọng",
        "Quang Trung", "Đống Đa", "Hải Phòng", "Thái Phiên", "Yên Bái", "Trần Phú",
        "Hà Huy Tập", "Trần Cao Vân", "Nguyễn Tri Phương", "Lê Đình Lý", "Nguyễn Hoàng",
        "Duy Tân", "Tiểu La", "Phan Đăng Lưu", "Tố Hữu", "Hồ Nghinh", "An Thượng",
    ],
    "HP": [
        "Lạch Tray", "Văn Cao", "Tô Hiệu", "Cầu Đất", "Điện Biên Phủ",
        "Trần Nguyên Hãn", "Lê Lợi", "Hai Bà Trưng", "Nguyễn Đức Cảnh", "Quang Trung",
        "Trần Phú", "Hoàng Văn Thụ", "Đinh Tiên Hoàng", "Lý Tự Trọng", "Minh Khai",
        "Đà Nẵng", "Lê Hồng Phong", "Ngô Gia Tự", "Nguyễn Bỉnh Khiêm", "Bùi Viện",
        "Thiên Lôi", "Hồ Sen", "Chùa Hàng", "Hàng Kênh", "Dư Hàng",
        "Miếu Hai Xã", "Nguyễn Văn Linh", "Tôn Đức Thắng", "Hùng Vương", "Bạch Đằng",
        "An Đà", "Đông Khê", "Vũ Chí Thắng", "Phan Bội Châu", "Kỳ Đồng",
        "Hoàng Diệu", "Cát Dài", "Mê Linh", "Lâm Tường", "Trần Quang Khải",
    ],
    "CT": [
        "30 Tháng 4", "Mậu Thân", "Nguyễn Văn Cừ", "Trần Hưng Đạo", "Hòa Bình",
        "Nguyễn Trãi", "3 Tháng 2", "Lý Tự Trọng", "Đinh Tiên Hoàng", "Hai Bà Trưng",
        "Phan Đình Phùng", "Võ Văn Tần", "Nguyễn An Ninh", "Châu Văn Liêm", "Ngô Quyền",
        "Trần Văn Hoài", "Tầm Vu", "Cách Mạng Tháng Tám", "Lê Hồng Phong", "Nguyễn Văn Linh",
        "Trần Hoàng Na", "Nguyễn Văn Khối", "Hùng Vương", "Trần Phú", "Nguyễn Thị Minh Khai",
        "Xô Viết Nghệ Tĩnh", "Đề Thám", "Huỳnh Cương", "Hoàng Văn Thụ", "Trần Bình Trọng",
        "Mạc Đĩnh Chi", "Bùi Thị Xuân", "Lý Hồng Thanh", "Phạm Ngũ Lão", "Đồng Khởi",
        "Nguyễn Thái Học", "Phan Bội Châu", "Lê Lợi", "Trần Quốc Toản", "Võ Thị Sáu",
    ],
    "TINH": [
        "Ngô Gia Tự", "Lý Thái Tổ", "Quang Trung", "Lê Lợi", "Phan Bội Châu",
        "Lê Duẩn", "Trần Hưng Đạo", "Nguyễn Trãi", "Hùng Vương", "Hai Bà Trưng",
        "Điện Biên Phủ", "Nguyễn Văn Cừ", "Trường Chinh", "Lê Hồng Phong", "Hoàng Diệu",
        "Trần Phú", "Nguyễn Du", "Lý Thường Kiệt", "Phan Chu Trinh", "Cách Mạng Tháng Tám",
        "Nguyễn Thị Minh Khai", "Võ Thị Sáu", "Bạch Đằng", "Tôn Đức Thắng", "Phạm Văn Đồng",
        "Lê Thánh Tông", "Đinh Tiên Hoàng", "Nguyễn Huệ", "Chu Văn An", "Hồ Tùng Mậu",
        "Ngô Quyền", "Lê Lai", "Trần Quốc Toản", "Nguyễn Công Trứ", "Yết Kiêu",
        "Bà Triệu", "Phan Đình Phùng", "Hoàng Hoa Thám", "Lê Quý Đôn", "Nguyễn Khuyến",
    ],
}

LANDMARKS = {
    "HN": ["chợ Đồng Xuân", "hồ Ba Mẫu", "ký túc xá Bách Khoa", "khu đô thị Linh Đàm", "Mỹ Đình", "ngã tư Sở", "cầu Chương Dương", "chợ Hôm", "công viên Thống Nhất", "ga Hà Nội"],
    "HCM": ["chợ Bến Thành", "khu Bàu Cát", "chợ Bà Chiểu", "công viên Lê Thị Riêng", "ngã tư Hàng Xanh", "chợ Tân Định", "bến xe Miền Đông", "khu vực Thủ Đức", "chợ Gò Vấp", "cầu Ông Lãnh"],
    "DN": ["chợ Cồn", "chợ Hàn", "khu An Thượng", "cầu Rồng", "bến xe Trung tâm", "công viên 29/3", "chợ Đống Đa", "khu vực Hải Châu", "ngã ba Huế", "chợ Bắc Mỹ An"],
    "HP": ["chợ Sắt", "khu Vĩnh Niệm", "nhà hát lớn", "chợ Cố Đạo", "bến xe Niệm Nghĩa", "hồ Tam Bạc", "chợ Ga", "khu vực Lê Chân", "ngã tư Quán Toan", "chợ An Dương"],
    "CT": ["bến Ninh Kiều", "chợ Xuân Khánh", "chợ nổi Cái Răng", "công viên Lưu Hữu Phước", "chợ An Nghiệp", "đại học Cần Thơ", "bến xe Hùng Vương", "khu vực Bình Thủy", "chợ Tân An", "cầu Quang Trung"],
    "TINH": ["chợ trung tâm", "bến xe tỉnh", "khu công nghiệp", "quảng trường thành phố", "ga tàu", "công viên trung tâm", "chợ đầu mối", "khu dân cư mới", "ngã năm thị xã", "bệnh viện đa khoa"],
}

AREAS = {
    "HN": ["quận Cầu Giấy", "quận Đống Đa", "quận Hai Bà Trưng", "quận Hoàng Mai", "quận Thanh Xuân", "quận Ba Đình", "quận Long Biên", "phường Trung Hòa", "phường Láng Hạ"],
    "HCM": ["Quận 1", "Quận 3", "Quận 5", "Quận 7", "quận Bình Thạnh", "quận Gò Vấp", "quận Tân Bình", "quận Tân Phú", "TP Thủ Đức", "phường Bến Nghé"],
    "DN": ["quận Hải Châu", "quận Thanh Khê", "quận Sơn Trà", "quận Ngũ Hành Sơn", "quận Liên Chiểu", "quận Cẩm Lệ", "phường Mỹ An"],
    "HP": ["quận Ngô Quyền", "quận Lê Chân", "quận Hồng Bàng", "quận Hải An", "quận Kiến An", "phường Đằng Giang"],
    "CT": ["quận Ninh Kiều", "quận Cái Răng", "quận Bình Thủy", "quận Ô Môn", "phường Xuân Khánh", "phường An Hòa"],
    "TINH": ["phường trung tâm", "thị trấn", "khu phố 3", "tổ dân phố 5", "phường Tân Lập", "xã ngoại ô"],
}

EST_PREFIXES = [
    "Ánh Dương", "Bình An", "Phát Đạt", "Hoa Sen", "Thanh Bình", "Hoàng Gia",
    "Kim Long", "Ngọc Lan", "Hương Quê", "Thành Đạt", "Phú Quý", "Minh Anh",
    "Thiên Đường", "Phương Nam", "Đông Đô", "Hải Đăng", "Tân Tiến", "Vĩnh Phát",
    "Hưng Thịnh", "Bảo Ngọc", "Gia Bảo", "Tuấn Tú", "Mai Vàng", "Hồng Ngọc",
    "Trường An", "Đức Thành", "Quang Minh", "An Khang", "Thịnh Vượng", "Ngọc Bích",
    "Hoàng Yến", "Thanh Xuân", "Bạch Dương", "Phúc Lộc", "Sơn Hà", "Đại Phát",
]

# Exact 73 establishment types from 03-ma-tran-kich-ban.md §4
# (code, canonical_name, colloquial_aliases, primary_cats)
EST_TYPES_73 = [
    # LT (10)
    ("LT01", "nhà nghỉ", ["nhà nghỉ", "nhà trọ bình dân", "chỗ nghỉ qua đêm", "nhà nghỉ mini"], [4, 5, 2, 8, 1]),
    ("LT02", "khách sạn mini", ["khách sạn mini", "khách sạn nhỏ", "ks mini"], [4, 8, 5, 2, 1]),
    ("LT03", "khách sạn", ["khách sạn", "ks", "tòa nhà khách sạn"], [4, 8, 2, 5, 3]),
    ("LT04", "homestay", ["homestay", "nhà homestay", "chỗ cho thuê du lịch"], [4, 2, 7, 1, 8]),
    ("LT05", "căn hộ cho thuê theo ngày", ["căn hộ cho thuê theo ngày", "căn hộ dịch vụ", "phòng cho thuê giờ"], [4, 1, 5, 7, 2]),
    ("LT06", "nhà trọ", ["nhà trọ", "dãy trọ", "khu phòng trọ", "nhà cho thuê trọ"], [4, 8, 7, 1, 9]),
    ("LT07", "chung cư mini cho thuê", ["chung cư mini", "tòa chung cư mini", "nhà nhiều tầng cho thuê"], [8, 4, 1, 7, 9]),
    ("LT08", "ký túc xá tư nhân", ["ký túc xá tư nhân", "ktx tư nhân", "nhà ở ghép"], [4, 8, 1, 7]),
    ("LT09", "nhà nghỉ ven quốc lộ", ["nhà nghỉ ven đường", "nhà nghỉ ngoại ô", "quán nghỉ ven lộ"], [4, 5, 1, 8]),
    ("LT10", "biệt thự cho thuê tổ chức tiệc", ["biệt thự cho thuê", "villa tổ chức tiệc", "căn biệt thự cho thuê nhóm"], [7, 5, 4, 3, 1]),
    # GT (11)
    ("GT01", "quán karaoke", ["quán karaoke", "quán hát", "phòng hát", "tiệm karaoke"], [3, 7, 5, 1, 8, 2]),
    ("GT02", "karaoke có nhân viên phục vụ", ["quán hát có tay vịn", "karaoke ôm", "quán karaoke tiếp viên"], [5, 3, 2, 7, 8]),
    ("GT03", "quán bar", ["quán bar", "tiệm bar", "bar đêm"], [3, 5, 7, 8, 2, 1]),
    ("GT04", "pub, beer club", ["pub", "beer club", "quán bia nhạc mạnh"], [3, 7, 5, 2, 8]),
    ("GT05", "vũ trường, club", ["vũ trường", "club đêm", "sàn nhảy"], [5, 3, 8, 7, 2]),
    ("GT06", "lounge shisha", ["lounge shisha", "quán shisha", "lounge bóng cười"], [5, 2, 9, 3, 7]),
    ("GT07", "quán game, internet", ["quán game", "tiệm net", "phòng máy internet", "quán điện tử"], [3, 5, 7, 1, 8]),
    ("GT08", "quán game bắn cá", ["quán bắn cá", "tiệm game bắn cá", "điểm máy bắn cá"], [5, 1, 2, 3, 9]),
    ("GT09", "quán bi-a", ["quán bi-a", "câu lạc bộ bida", "tiệm bida"], [5, 7, 3, 2, 1]),
    ("GT10", "cà phê nhạc sống", ["cà phê nhạc sống", "quán hát cho nhau nghe", "cà phê acoustic"], [7, 3, 2, 1, 8]),
    ("GT11", "phòng trà ca nhạc", ["phòng trà", "phòng trà ca nhạc", "điểm ca nhạc"], [3, 7, 8, 2, 1]),
    # AU (9)
    ("AU01", "quán nhậu", ["quán nhậu", "hàng nhậu", "quán ăn nhậu bình dân"], [7, 3, 9, 8, 2]),
    ("AU02", "quán bia hơi", ["quán bia hơi", "hàng bia", "điểm uống bia vỉa hè"], [7, 9, 3, 8]),
    ("AU03", "nhà hàng", ["nhà hàng", "quán ăn lớn", "nhà hàng đặc sản"], [7, 8, 9, 2, 3]),
    ("AU04", "nhà hàng tiệc cưới", ["nhà hàng tiệc cưới", "trung tâm sự kiện", "sảnh tiệc cưới"], [7, 8, 9, 3]),
    ("AU05", "quán cà phê", ["quán cà phê", "tiệm cafe", "hàng nước giải khát"], [2, 5, 7, 9, 1]),
    ("AU06", "cà phê võng, cà phê chòi", ["cà phê võng", "cà phê chòi", "quán cà phê đèn mờ"], [5, 2, 4, 1]),
    ("AU07", "quán ốc, quán vỉa hè", ["quán ốc vỉa hè", "hàng ăn vỉa hè", "quán ăn đêm ngoài lề đường"], [9, 7, 3, 8]),
    ("AU08", "quán trà sữa", ["quán trà sữa", "tiệm đồ uống", "quán ăn vặt"], [5, 9, 7, 2]),
    ("AU09", "quán lẩu nướng", ["quán lẩu nướng", "tiệm nướng than hoa", "hàng lẩu vỉa hè"], [8, 7, 9, 3]),
    # DV (8)
    ("DV01", "cơ sở massage", ["cơ sở massage", "tiệm mát-xa", "phòng xoa bóp"], [5, 2, 1, 4, 8]),
    ("DV02", "spa", ["spa", "tiệm spa làm đẹp", "cơ sở chăm sóc da"], [2, 5, 1, 9]),
    ("DV03", "xông hơi", ["tiệm xông hơi", "cơ sở xông hơi bấm huyệt", "phòng xông hơi"], [5, 2, 1, 8]),
    ("DV04", "tiệm gội đầu thư giãn", ["tiệm gội đầu thư giãn", "quán gội đầu dưỡng sinh", "tiệm gội đầu đèn mờ"], [5, 2, 1, 4]),
    ("DV05", "tiệm xăm", ["tiệm xăm", "cơ sở xăm hình", "studio xăm"], [1, 9, 2, 5]),
    ("DV06", "tiệm nail", ["tiệm nail", "cửa hàng làm móng", "tiệm sơn sửa móng"], [4, 8, 1, 9]),
    ("DV07", "tiệm cắt tóc nam", ["tiệm cắt tóc nam", "hớt tóc thanh nữ", "tiệm cắt tóc gội đầu"], [5, 2, 1, 9]),
    ("DV08", "phòng tập gym", ["phòng tập gym", "câu lạc bộ thể hình", "phòng tập thể dục"], [7, 8, 2, 1]),
    # CD (6)
    ("CD01", "tiệm cầm đồ", ["tiệm cầm đồ", "cửa hàng cầm đồ", "chỗ cầm đồ"], [6, 1, 9, 2]),
    ("CD02", "cửa hàng cầm đồ chuỗi", ["chuỗi cầm đồ", "chi nhánh cầm đồ", "điểm giao dịch cầm đồ"], [6, 2, 9, 1]),
    ("CD03", "dịch vụ cho vay, hỗ trợ tài chính", ["dịch vụ hỗ trợ tài chính", "văn phòng cho vay", "điểm tư vấn tài chính"], [6, 1, 9, 2]),
    ("CD04", "cửa hàng điện thoại cũ nhận cầm", ["tiệm điện thoại cũ", "cửa hàng mua bán máy cũ", "shop điện thoại nhận cầm"], [6, 2, 9, 1]),
    ("CD05", "tiệm vàng, mua bán vàng bạc", ["tiệm vàng", "cửa hàng vàng bạc", "điểm thu đổi ngoại tệ"], [9, 6, 2, 1]),
    ("CD06", "điểm cho vay tại nhà", ["nhà cho vay nóng", "điểm bốc họ tại nhà", "chỗ cho vay tư nhân"], [6, 1, 9, 7]),
    # SX (8)
    ("SX01", "xưởng cơ khí", ["xưởng cơ khí", "xưởng gò hàn", "xưởng cắt sắt"], [7, 8, 1, 9]),
    ("SX02", "xưởng may", ["xưởng may", "cơ sở may gia công", "nhà xưởng may mặc"], [8, 4, 1, 7]),
    ("SX03", "xưởng gỗ", ["xưởng gỗ", "xưởng mộc", "cơ sở chế biến gỗ"], [8, 7, 1, 9]),
    ("SX04", "kho hàng", ["kho hàng", "nhà kho chứa đồ", "bãi tập kết hàng hóa"], [8, 9, 1, 4]),
    ("SX05", "kho hóa chất, sơn", ["kho sơn", "kho chứa hóa chất", "nhà kho dung môi"], [8, 9, 1]),
    ("SX06", "cơ sở sản xuất thực phẩm", ["cơ sở làm thực phẩm", "xưởng chế biến đồ ăn", "lò sản xuất thực phẩm"], [9, 8, 1, 7]),
    ("SX07", "xưởng sửa xe, gara", ["gara ô tô", "tiệm sửa xe máy", "xưởng bảo dưỡng xe"], [7, 9, 8, 1]),
    ("SX08", "tiệm rửa xe", ["tiệm rửa xe", "bãi rửa xe", "điểm chăm sóc xe"], [7, 9, 1, 8]),
    # BL (10)
    ("BL01", "tạp hóa", ["tiệm tạp hóa", "cửa hàng tạp hóa", "quầy bán lẻ"], [9, 1, 8, 6]),
    ("BL02", "cửa hàng điện thoại", ["cửa hàng điện thoại", "shop phụ kiện điện thoại", "tiệm sửa điện thoại"], [9, 2, 6, 1]),
    ("BL03", "cửa hàng điện máy", ["cửa hàng điện máy", "siêu thị điện lạnh", "tiệm bán đồ điện"], [9, 8, 7, 1]),
    ("BL04", "hiệu thuốc", ["hiệu thuốc tây", "nhà thuốc tư nhân", "quầy dược phẩm"], [9, 2, 1, 8]),
    ("BL05", "shop quần áo", ["shop quần áo", "cửa hàng thời trang", "tiệm bán đồ hiệu"], [9, 8, 1, 2]),
    ("BL06", "cửa hàng rượu", ["cửa hàng rượu", "đại lý rượu ngoại", "shop rượu bia"], [9, 2, 1, 8]),
    ("BL07", "cửa hàng thuốc lá điện tử", ["shop vape", "cửa hàng thuốc lá điện tử", "tiệm bán pod"], [9, 5, 1, 2]),
    ("BL08", "sạp chợ", ["sạp hàng trong chợ", "ki-ốt chợ", "quầy bán hàng chợ"], [9, 8, 7, 1]),
    ("BL09", "cửa hàng vật liệu xây dựng", ["cửa hàng vật liệu xây dựng", "bãi cát đá", "đại lý sắt thép"], [9, 8, 7, 1]),
    ("BL10", "đại lý gas", ["đại lý gas", "cửa hàng đổi bình gas", "trạm chiết gas"], [8, 1, 9, 2]),
    # DK (5)
    ("DK01", "cơ sở khắc dấu", ["tiệm khắc dấu", "cơ sở làm con dấu", "chỗ khắc dấu lấy ngay"], [1, 9, 2]),
    ("DK02", "cơ sở in", ["xưởng in ấn", "tiệm in photocopy", "cơ sở in tem nhãn"], [1, 9, 8, 2]),
    ("DK03", "sân bắn súng sơn", ["sân súng sơn", "khu chơi bắn súng sơn", "bãi tập bắn"], [1, 8, 9, 7]),
    ("DK04", "cửa hàng công cụ hỗ trợ", ["chỗ bán đồ tự vệ", "cửa hàng công cụ hỗ trợ", "shop bán dao kiếm"], [1, 9, 2]),
    ("DK05", "cửa hàng pháo hoa", ["điểm bán pháo", "cửa hàng pháo hoa", "chỗ bán pháo tự phát"], [9, 1, 8]),
    # KH (6)
    ("KH01", "nhà dân, hộ gia đình", ["nhà dân", "hộ gia đình", "căn nhà bên cạnh", "nhà hàng xóm"], [7, 4, 5, 9, 1]),
    ("KH02", "bãi trông xe", ["bãi giữ xe", "điểm trông xe tự phát", "bãi đỗ xe"], [9, 8, 1, 7]),
    ("KH03", "sân bóng mini", ["sân bóng cỏ nhân tạo", "sân bóng mini", "sân thể thao"], [7, 3, 9, 1]),
    ("KH04", "công trình xây dựng", ["công trình xây dựng", "bãi thi công", "công trường"], [7, 9, 8, 1]),
    ("KH05", "gần trường học", ["cổng trường học", "khu vực trước trường", "quán xá quanh trường"], [9, 5, 7, 6]),
    ("KH06", "không rõ loại", ["chỗ đó", "căn nhà kia", "cơ sở này", "địa điểm đó"], [1, 2, 3, 4, 5, 6, 7, 8, 9]),
]

# Exact 150 behaviours with diverse natural Vietnamese phrasing templates (NOT copied from 03)
BEHAVIOUR_PHRASES = {
    # Cat 1 (17)
    "1.01": ["mở cửa làm ăn mà chưa xin giấy xác nhận đủ điều kiện an ninh trật tự", "kinh doanh ngành nhạy cảm nhưng thiếu chứng nhận ANTT", "hoạt động công khai dù chưa được cấp giấy đủ điều kiện an ninh"],
    "1.02": ["vừa mới dọn vào khai trương tuần trước, hỏi ra chưa làm hồ sơ đăng ký gì", "mới mở bán rầm rộ nhưng chưa thấy giấy tờ pháp lý nào", "mới dựng biển hoạt động nhưng chưa hề khai báo với phường"],
    "1.03": ["tháng trước bị đoàn kiểm tra đình chỉ rồi mà nay lại lén lút mở lại", "đang trong thời gian bị tạm dừng kinh doanh nhưng tối vẫn đón khách", "vừa bị niêm phong tuần trước, hôm nay đã thấy gỡ ra làm tiếp"],
    "1.04": ["bị thu hồi giấy phép từ đầu năm nhưng vẫn ngang nhiên hoạt động", "giấy phép bị tước rồi mà chủ vẫn cho nhân viên mở cửa bình thường", "không còn giấy phép hợp lệ sau khi bị rút nhưng vẫn bán đều"],
    "1.05": ["tự mở điểm làm ăn trong nhà ở bình thường, không treo biển hiệu gì", "làm kinh doanh kín trong nhà dân, không đăng ký hộ kinh doanh", "căn nhà đóng kín cửa không bảng hiệu nhưng khách ra vào suốt"],
    "1.06": ["bên ngoài kéo cửa sắt giả vờ nghỉ nhưng phía trong vẫn lén mời khách quen", "đóng cửa mặt tiền để tránh kiểm tra vì chưa có phép", "chỉ tiếp khách quen gọi trước, giấu kín hoạt động không phép bên trong"],
    "1.07": ["cho thuê căn hộ chung cư theo từng giờ qua ứng dụng mà chẳng đăng ký kinh doanh", "biến mấy phòng chung cư thành chỗ nghỉ theo giờ không phép", "đăng cho thuê ngắn hạn trên mạng từ căn hộ ở mà không có giấy phép"],
    "1.08": ["tự ngăn tầng hầm làm phòng hát chui, không có giấy phép nào", "làm phòng karaoke kín dưới nhà kho phía sau để né kiểm tra", "mở điểm hát tự phát trong tầng hầm nhà dân"],
    "1.09": ["mở phòng xoa bóp tự phát tại nhà riêng, chỉ nhận khách đặt lịch qua mạng", "nhận làm massage tại nhà không đăng ký kinh doanh gì cả", "biến phòng ngủ nhà riêng thành cơ sở massage chui"],
    "1.10": ["nhận cầm cố tài sản tại nhà không treo biển, không có giấy phép cầm đồ", "mở điểm cầm xe máy chui không đăng ký ngành nghề có điều kiện", "hoạt động cầm đồ lén lút không giấy phép trong ngõ nhỏ"],
    "1.11": ["tự ý tích trữ rồi bán bình gas lẫn hóa chất mà chẳng có giấy phép", "kinh doanh gas lẻ tại nhà không có giấy phép đủ điều kiện", "bán hóa chất công nghiệp tự phát ngay trong khu dân cư"],
    "1.12": ["giấy phép kinh doanh hết hạn cả năm nay rồi mà không đi gia hạn", "để chứng nhận đủ điều kiện quá hạn lâu ngày vẫn tiếp tục làm", "giấy tờ pháp lý hết hiệu lực từ lâu nhưng chủ cố tình lờ đi"],
    "1.13": ["chủ chỗ này còn lớn tiếng khoe quen biết rộng nên chẳng cần xin phép", "hỏi giấy phép thì quản lý bảo có người lo rồi khỏi cần làm thủ tục", "ngang nhiên hoạt động không phép còn thách thức người dân báo phường"],
    "1.14": ["đặt cả chục máy bắn cá đổi thưởng hoạt động chui không giấy phép", "mở tụ điểm trò chơi có thưởng tự phát trong ngõ", "kinh doanh máy điện tử ăn xu không có giấy phép hoạt động"],
    "1.15": ["nhận khắc đủ loại con dấu tròn dấu vuông mà không có giấy phép", "mở xưởng in lậu và khắc dấu chui không đăng ký ngành nghề", "làm dịch vụ khắc dấu lấy ngay không cần giấy giới thiệu, không phép"],
    "1.16": ["bán súng bắn sơn và dùi cui, công cụ hỗ trợ mà không có giấy phép", "rao bán đồ tự vệ, bình xịt hơi cay không được cấp phép", "tàng trữ và bán công cụ hỗ trợ trái phép tại cửa hàng"],
    "1.17": ["tự ý dựng sân khấu tổ chức đêm nhạc đông nghẹt người mà chưa xin phép", "mở tiệc ca nhạc bán vé rầm rộ không có giấy phép biểu diễn", "tổ chức sự kiện tụ tập hàng trăm người không thông báo chính quyền"],

    # Cat 2 (15)
    "2.01": ["ngoài treo biển bán cà phê giải khát nhưng bên trong chia phòng hát karaoke", "đăng ký bán nước uống mà thực tế tối nào cũng mở nhạc hát phòng kín", "giấy phép ghi quán cà phê nhưng thực chất kinh doanh karaoke"],
    "2.02": ["đăng ký giấy phép là nhà hàng ăn uống nhưng tối biến thành quán bar nhạc sàn", "treo bảng nhà hàng nhưng bên trong hoạt động như vũ trường có DJ", "làm quán bar trá hình dưới danh nghĩa nhà hàng ẩm thực"],
    "2.03": ["đăng ký làm nhà nghỉ nhưng tối lại biến thành tụ điểm ăn nhậu hát hò", "mở dịch vụ ăn uống ca hát ầm ĩ trong cơ sở chỉ có phép lưu trú", "dùng mặt bằng nhà nghỉ để tổ chức tiệc nhậu sai giấy phép"],
    "2.04": ["giấy phép cấp ở một địa chỉ khác nhưng lại dọn về đây kinh doanh", "địa điểm hoạt động thực tế không khớp với địa chỉ ghi trên giấy phép", "mang giấy phép cũ ở phường khác về treo để đối phó kiểm tra"],
    "2.05": ["đi thuê lại giấy phép của người quen để đứng tên kinh doanh", "mượn hồ sơ pháp lý của hộ khác để mở cơ sở hoạt động", "chủ thật không đủ điều kiện nên đi thuê giấy phép đứng tên hộ"],
    "2.06": ["sang nhượng cho chủ mới mấy tháng nay rồi nhưng vẫn xài giấy phép của chủ cũ", "đổi chủ quản lý mà không làm thủ tục cấp đổi lại giấy phép", "vẫn treo tên người chủ cũ trên giấy phép dù đã bán lại cơ sở"],
    "2.07": ["chỉ có một bản giấy phép duy nhất nhưng photo ra dùng cho tận ba chi nhánh", "mở thêm hai cơ sở mới nhưng dùng chung giấy phép của điểm đầu tiên", "một giấy phép đem chia ra treo ở nhiều địa điểm khác nhau"],
    "2.08": ["chỉ đăng ký bán đồ uống thông thường nhưng lén bán thêm shisha và rượu mạnh", "kinh doanh thêm dịch vụ không hề có trong danh mục được cấp phép", "bổ sung thêm mảng dịch vụ nhạy cảm mà không đăng ký thay đổi giấy phép"],
    "2.09": ["treo biển spa chăm sóc da nhưng bên trong bố trí phòng kín làm massage", "đăng ký thẩm mỹ làm đẹp nhưng thực chất nhận khách nam vào xoa bóp", "làm dịch vụ massage trá hình dưới vỏ bọc tiệm spa"],
    "2.10": ["tự ý ngăn thêm phòng hát vượt quá số lượng đăng ký, phòng chật hẹp", "cải tạo thêm mấy phòng karaoke nhỏ không đủ diện tích theo quy chuẩn", "số phòng hoạt động thực tế gấp đôi số phòng ghi trên giấy phép"],
    "2.11": ["camera giám sát hỏng hết không lắp lại, sổ theo dõi cũng bỏ trống", "không còn đảm bảo các yêu cầu về an ninh trật tự như lúc mới xin phép", "tháo dỡ thiết bị giám sát và bỏ qua quy trình ghi chép bắt buộc"],
    "2.12": ["cửa phòng hát lắp thêm chốt khóa từ bên trong và dán decal kính mờ kín mít", "thiết kế phòng karaoke sai tiêu chuẩn, che kín kính không nhìn được vào trong", "tự ý gắn khóa trong vào các phòng hát trái quy định"],
    "2.13": ["đăng ký mô hình nhà ở cho thuê dài hạn nhưng thực tế cho khách thuê theo giờ", "homestay đăng ký ở theo ngày nhưng lại cho thuê nghỉ nhanh như nhà nghỉ", "biến nhà cho thuê tháng thành nơi nghỉ theo giờ sai loại hình đăng ký"],
    "2.14": ["mở cửa hàng bán điện thoại nhưng kiêm luôn nhận cầm cố xe máy, giấy tờ", "nhận cầm đồ trá hình trong tiệm sửa chữa điện thoại di động", "treo biển mua bán máy cũ nhưng thực tế cho vay cầm đồ"],
    "2.15": ["người đứng tên trên giấy phép chỉ là người làm thuê, người điều hành thật ở sau", "nhờ người nhà đứng tên giấy phép còn chủ thật thì giấu mặt", "người đại diện pháp luật trên giấy tờ chưa từng xuất hiện quản lý"],

    # Cat 3 (15)
    "3.01": ["đã bước sang quá 0h đêm mà phòng hát vẫn sáng đèn đón khách", "hơn 12h khuya rồi vẫn thấy khách ra vào hát bình thường", "vượt quá khung giờ nửa đêm quy định mà cơ sở không chịu đóng cửa"],
    "3.02": ["mở cửa hoạt động kéo dài tới tận 2-3h sáng mới chịu nghỉ", "gần 3h sáng vẫn thấy nhân viên dắt xe cho khách vào trong", "bán thâu sang rạng sáng 2h-3h gần như mỗi đêm"],
    "3.03": ["quá 2h sáng rồi mà sàn nhạc bên trong vẫn hoạt động rầm rộ", "đã quá giờ đóng cửa của quán bar nhưng khách vẫn ở lại chơi tới sáng", "sau 2h khuya vẫn thấy mở cửa đón thêm nhóm khách mới vào bar"],
    "3.04": ["tắt đèn bảng hiệu và kéo rèm che kín mặt tiền để giữ khách ngồi lại sau giờ", "hạ rèm che hết cửa kính ngoài nhưng bên trong vẫn phục vụ bình thường", "giả vờ tắt đèn bên ngoài để né giờ giới nghiêm"],
    "3.05": ["kéo cửa cuốn xuống gần sát đất nhưng bên trong vẫn bật nhạc ăn uống hát hò", "khóa cổng ngoài lại nhưng thực tế khách vẫn ngồi kín các phòng bên trong", "đóng cửa ngoài kín mít sau 0h mà vẫn phục vụ khách xuyên đêm"],
    "3.06": ["cứ đến tối thứ sáu thứ bảy là mở xuyên đêm tới sáng hôm sau", "cuối tuần nào cũng hoạt động thâu đêm không hề đóng cửa", "mở cửa thông đêm hai ngày cuối tuần bất chấp quy định giờ giấc"],
    "3.07": ["mới hơn 6h-7h sáng đã mở cửa cho khách vào hát karaoke rồi", "chưa đến 8h sáng đã bật hệ thống đón khách vào phòng hát", "hoạt động quá sớm trước khung giờ cho phép buổi sáng"],
    "3.08": ["tổ dân phố với công an nhắc bao nhiêu lần rồi mà vẫn cố tình mở quá giờ", "bị lập biên bản quá giờ mấy bận rồi nay vẫn chứng nào tật nấy", "nhắc nhở xong được hai hôm lại tiếp tục bán quá nửa đêm"],
    "3.09": ["quán nhậu và bia hơi bán kéo dài từ tối tới tận 4-5h sáng, khách say vẫn ngồi đầy", "bàn nhậu vẫn bày kín khách say ngồi uống tới gần sáng", "phục vụ ăn nhậu thâu đêm không chịu dọn dẹp nghỉ"],
    "3.10": ["để học sinh ngồi chơi điện tử xuyên đêm trong tiệm net tới sáng", "quá 22h-23h đêm vẫn khóa cửa ngoài cho các em ngồi cày game bên trong", "mở phòng máy internet thông đêm cho khách chơi không giới hạn giờ"],
    "3.11": ["sau giờ quy định thì đóng cửa chính, dẫn khách đi vòng vào lối cửa hậu", "khách đến muộn sau nửa đêm được nhân viên mở ngách phía sau cho vào", "lén đón khách qua cửa sau để tránh lực lượng tuần tra nhìn thấy"],
    "3.12": ["biển quảng cáo đã ngắt điện tối om nhưng tiếng nhạc bên trong vẫn chạy sau 0h", "tắt hết đèn mặt phố giả vờ nghỉ nhưng hệ thống âm thanh vẫn hoạt động", "bên ngoài tối thui nhưng đứng gần vẫn nghe nhạc đập ầm ầm sau nửa đêm"],
    "3.13": ["cứ dịp lễ tết hay có trận bóng đá là mở quá giờ tới sáng", "lợi dụng mấy ngày nghỉ lễ mở cửa thâu đêm không ai nhắc", "mùa bóng đá quán mở thông đêm phục vụ khách xem tới 4-5h sáng"],
    "3.14": ["cắt cử hẳn một người ngồi ngoài canh chừng, khách gọi điện mới hé cửa cho vào", "có bảo vệ cảnh giới đầu ngõ, thấy người lạ là báo trong tắt nhạc", "chỉ mở cửa sau khi khách quen nhắn tin gọi điện xác nhận"],
    "3.15": ["4-5h sáng vẫn tổ chức tiệc tăng hai tăng ba đông nghịt người", "mở cửa đón khách từ các quán khác dạt về chơi tiếp lúc gần sáng", "tổ chức tụ tập chơi nhạc từ 4h sáng tới tận trưa"],

    # Cat 4 (16)
    "4.01": ["cho khách vào thuê phòng ở nhưng không hề gửi thông báo lưu trú", "kinh doanh phòng nghỉ mà bỏ qua bước khai báo khách lưu trú hàng ngày", "khách ra vào ở qua đêm liên tục nhưng không thấy báo cáo lên hệ thống"],
    "4.02": ["nhận khách vào phòng mà chẳng cần hỏi căn cước hay giấy tờ tùy thân gì", "ai vào thuê cũng giao chìa khóa ngay, không kiểm tra giấy tờ", "khách quên mang giấy tờ tùy thân vẫn cho nhận phòng bình thường"],
    "4.03": ["cho khách thuê nghỉ theo giờ liên tục nhưng không ghi chép vào sổ sách", "khách vào nghỉ nhanh một hai tiếng là bỏ qua không cập nhật thông tin", "không lập hồ sơ theo dõi đối với lượt khách thuê ngắn giờ"],
    "4.04": ["có mấy vị khách người nước ngoài đến ở cả tuần nay chưa thấy khai báo", "cho người ngoại quốc thuê phòng dài ngày mà không thông báo với công an", "người nước ngoài ra vào sinh sống ở đây nhưng chủ nhà không đăng ký lưu trú"],
    "4.05": ["chủ dãy trọ thu tiền đều nhưng lờ đi chuyện làm thủ tục tạm trú cho người thuê", "sinh viên và công nhân dọn đến ở mấy tháng rồi vẫn chưa được chủ khai báo tạm trú", "chủ nhà ngại thủ tục nên bỏ mặc không đăng ký cư trú cho khách trọ"],
    "4.06": ["có nhóm người lạ mặt đến ở lì cả tháng nay không rõ tung tích, không đăng ký", "xuất hiện nhiều người lạ ăn ở lâu ngày tại đây mà không khai báo địa phương", "nhận người quen ở nhờ dài ngày nhưng thực chất cho thuê chui không đăng ký"],
    "4.07": ["cho thuê căn hộ ngắn ngày trên ứng dụng đặt phòng nhưng không khai báo khách", "khách tự lấy mã khóa vào căn hộ ở mấy ngày rồi đi, chủ chẳng khai báo gì", "kinh doanh phòng cho thuê qua mạng bỏ sót hoàn toàn việc thông báo lưu trú"],
    "4.08": ["có khách lưu trú đã quá thời hạn đăng ký từ lâu mà không gia hạn thêm", "khách ở quá ngày ghi trên giấy tờ nhưng cơ sở vẫn để ở tiếp không báo", "người thuê hết hạn tạm trú nhiều tháng nhưng vẫn ở lại không khai báo lại"],
    "4.09": ["nửa đêm 1-2h sáng vẫn nhận khách vào ở mà không kiểm tra giấy tờ gì hết", "khách đến muộn lúc khuya được cho lên phòng luôn, bỏ qua bước ghi giấy tờ", "nhận khách đột xuất ban đêm không yêu cầu xuất trình căn cước"],
    "4.10": ["chỉ có một người đứng tên ký hợp đồng thuê nhưng thực tế kéo cả chục người vào ở", "khai báo có hai người ở nhưng tối nào cũng thấy bảy tám người ra vào ngủ lại", "cho ở ghép đông người nhưng chỉ nộp giấy tờ của đúng một người đại diện"],
    "4.11": ["cho mấy cháu học sinh tuổi vị thành niên thuê phòng qua đêm không có người lớn đi kèm", "nhận khách dưới 18 tuổi vào nghỉ một mình mà không hỏi ý kiến phụ huynh", "khách còn nhỏ tuổi mặc đồng phục vào thuê phòng vẫn được cho lên"],
    "4.12": ["số người thực tế đang ở đông gấp đôi số lượng đã khai báo với khu vực", "cố tình khai giảm số khách lưu trú xuống để né trách nhiệm quản lý", "báo cáo tạm trú ghi 5 người nhưng trong nhà trọ có hơn chục người ở"],
    "4.13": ["chủ xưởng cho cả chục công nhân ăn ngủ lại trong kho ban đêm mà không khai báo", "người lao động từ tỉnh khác về ở tạm ngay tại xưởng sản xuất không đăng ký", "tận dụng gác xép kho hàng làm chỗ ở cho thợ mà không báo tạm trú"],
    "4.14": ["có mấy đối tượng xăm trổ biểu hiện bất minh đến thuê trọ nhưng không khai báo", "người ở trọ đi sớm về khuya có dấu hiệu khả nghi mà chủ không lấy giấy tờ", "cho người không rõ nhân thân lai lịch tá túc lâu ngày không trình báo"],
    "4.15": ["mở ký túc xá tư nhân cho hàng chục sinh viên ở ghép nhưng không đăng ký cư trú", "khu giường tầng cho thuê tư nhân đông đúc mà chẳng thấy khai báo tạm trú", "nhà ở ghép tư nhân thu tiền theo tháng nhưng bỏ qua thủ tục khai báo"],
    "4.16": ["cơ sở hoạt động lâu rồi nhưng chẳng có sổ sách hay ứng dụng theo dõi khách ở", "kiểm tra quầy lễ tân chẳng có sổ sách hay máy tính cập nhật khách ở", "quản lý lưu trú hoàn toàn bằng miệng, không lưu lại bất kỳ thông tin khách nào"],

    # Cat 5 (18)
    "5.01": ["bên trong phòng kín nghi có hoạt động mua bán dâm trá hình", "khách nam ra vào từng lượt ngắn khoảng nửa tiếng, nghi tổ chức mại dâm", "lợi dụng danh nghĩa phòng nghỉ và xoa bóp để hoạt động mại dâm"],
    "5.02": ["có người đứng ra dắt mối, điều đào từ nơi khác tới phục vụ khách", "tổ chức môi giới, chăn dắt nhân viên nữ phục vụ khách có nhu cầu nhạy cảm", "lễ tân kiêm luôn việc gọi gái từ ngoài đến tận phòng cho khách"],
    "5.03": ["nhân viên nữ ăn mặc hở hang ngồi cùng rồi gạ gẫm khách đi tăng hai", "mấy cô phục vụ công khai ra giá mời khách đi qua đêm bên ngoài", "tiếp viên trong quán thường xuyên chèo kéo khách mua vui sau giờ hát"],
    "5.04": ["tụ tập cả nhóm ngồi sát phạt nhau bằng bài lá, xóc đĩa ăn tiền thật", "phòng phía sau thường xuyên tổ chức sới bạc ăn tiền từ chiều tới đêm", "nhiều người kéo đến đánh bài ăn tiền công khai bất kể ngày đêm"],
    "5.05": ["ngồi ghi số đề, gom phơi lô đề ngay tại quầy bán nước mỗi buổi chiều", "nhận ghi lô đề qua tin nhắn và trực tiếp cho dân quanh khu vực", "tổ chức làm bảng đề, thu tiền đánh số công khai vào khung giờ chiều"],
    "5.06": ["tối có trận đấu là tụ tập bắt kèo cá độ bóng đá ăn tiền ngay tại quán", "chủ quán nhận ghi kèo tỉ số bóng đá cho khách ngồi xem trực tiếp", "tổ chức cá cược bóng đá thắng thua bằng tiền mặt rất đông người tham gia"],
    "5.07": ["nhóm thanh niên thuê phòng kín đóng chặt cửa nghi sử dụng chất ma túy bên trong", "có dấu hiệu tổ chức sử dụng hàng trắng trong các phòng tầng trên", "khách vào phòng riêng mang theo dụng cụ nghi dùng chất kích thích cấm"],
    "5.08": ["mở nhạc sàn công suất cực đại, đèn chớp liên tục nghi tổ chức bay lắc", "thuê phòng VIP cả nhóm để bật nhạc mạnh và dùng chất cấm bay lắc", "tối nào cũng có nhóm thanh niên tụ tập mở nhạc sàn lắc lư bất thường"],
    "5.09": ["công khai bơm và bán bóng cười cho khách ngồi hít ngay tại bàn", "nhân viên mang cả bình khí cười ra bơm bóng phục vụ khách thâu đêm", "khách ngồi hít bóng cười la liệt dù đã có quy định cấm"],
    "5.10": ["thấy có mấy đối tượng lảng vảng giao nhận gói nhỏ nghi mua bán ma túy quanh quán", "xuất hiện cảnh trao đổi tiền và gói hàng khả nghi ngay góc khuất trước cửa", "nghi có điểm trung chuyển, bán lẻ chất cấm cho dân chơi quanh khu vực"],
    "5.11": ["mùi khét ngọt rất lạ liên tục bay ra từ phòng kín sang nhà hàng xóm", "tối nào cũng ngửi thấy mùi thảo mộc khét nồng nặc nghi hút chất cấm", "khói có mùi hăng lạ bay ra, khách bước từ trong ra mắt mũi đờ đẫn"],
    "5.12": ["tụ tập nhóm trẻ tuổi hút cần sa và thuốc lá điện tử tẩm tinh dầu lạ", "mấy thanh niên ngồi góc tối chuyền tay nhau điếu thuốc mùi lạ nghi cần sa", "sử dụng pod có chứa chất kích thích khiến mấy đứa có biểu hiện phê pha"],
    "5.13": ["đặt mấy máy bắn cá nhưng thực chất đổi điểm ra tiền mặt ăn thua như cờ bạc", "khách nạp tiền thật vào máy bắn cá rồi rút tiền mặt trực tiếp với chủ", "mô hình máy trò chơi điện tử nhưng hoạt động như sới bạc trá hình"],
    "5.14": ["tối đến có mấy cô gái đứng lảng vảng vẫy gọi khách nam ngay trước cửa cơ sở", "gái gọi đứng tụ tập đầu ngõ chào mời người qua đường rất phản cảm", "người đứng đường chèo kéo khách đi tàu nhanh gây mất mỹ quan khu phố"],
    "5.15": ["dọn vệ sinh phía sau thấy nhiều kim tiêm đã qua sử dụng và mảnh giấy bạc cháy đen", "góc cầu thang và phòng kín vứt đầy ống xi-lanh với giấy bạc rất đáng sợ", "phát hiện nhiều vật dụng nghi dùng để chích hút vứt lăn lóc sau quán"],
    "5.16": ["để cả mấy em học sinh mặc áo đồng phục vào quán ngồi hít bóng cười", "bán khí cười cho nhóm khách còn rất trẻ nhìn như học sinh cấp 3", "học sinh tan học rủ nhau vào đây hút bóng cười mà chủ quán vẫn bán"],
    "5.17": ["cuối tuần lại tụ tập tổ chức đá gà ăn tiền ở bãi đất phía sau", "nhiều người mang gà chọi đến cáp độ đánh bạc ăn tiền rất ồn ào", "lập sới đá gà chui có người canh gác ngoài đầu ngõ"],
    "5.18": ["mở màn hình lớn chiếu trực tiếp các giải đấu rồi nhận cáp kèo cá cược tại chỗ", "khách tụ tập xem thi đấu trực tiếp và đặt cược tiền công khai", "tổ chức điểm xem bóng và nhận kèo cá độ ăn thua trực tiếp"],

    # Cat 6 (16)
    "6.01": ["nhận cầm xe máy không có đăng ký xe, không kiểm tra chính chủ", "ai mang xe máy không giấy tờ tới cũng nhận cầm cố lấy tiền ngay", "bãi sau chất đầy xe máy cầm cố nhưng phần lớn không có cà vẹt"],
    "6.02": ["nhận cầm điện thoại, máy tính xách tay không rõ nguồn gốc mà không hỏi hóa đơn", "nhiều người mang laptop và điện thoại nghi đồ gian tới cầm vẫn được nhận", "thu cầm đồ điện tử cũ không xác minh quyền sở hữu của người mang đến"],
    "6.03": ["nhận cầm xe đạp điện và điện thoại của mấy em học sinh còn nhỏ tuổi", "học sinh cấp 2 cấp 3 mang đồ tới cắm lấy tiền chơi game mà tiệm vẫn nhận", "cầm cố tài sản cho người chưa đủ tuổi thành niên không có phụ huynh"],
    "6.04": ["nhận đồ và giao tiền miệng với nhau chứ không hề lập hợp đồng cầm cố", "không viết biên nhận rõ ràng về lãi suất và thời hạn chuộc đồ", "cố tình không giao bản sao hợp đồng cho người đi vay cầm cố"],
    "6.05": ["tính lãi suất cắt cổ lên tới mấy nghìn một triệu mỗi ngày, vượt xa luật định", "cho vay nặng lãi theo kiểu lãi mẹ đẻ lãi con khiến người vay không trả nổi", "mức lãi suất thực tế cao gấp nhiều lần mức trần nhà nước quy định"],
    "6.06": ["ép người vay phải để lại bản chính căn cước công dân và bằng lái xe mới cho vay", "thu giữ giấy tờ tùy thân của khách làm vật thế chấp trái quy định", "nhận cầm cố trực tiếp căn cước công dân dù luật đã cấm"],
    "6.07": ["thuê nhóm thanh niên xăm trổ đến tận nhà người vay chửi bới đe dọa siết nợ", "cho người lạ mặt tới cơ quan và nhà riêng gây sức ép đòi tiền rất hung hãn", "dọa nạt đánh đập người thân của khách khi chậm đóng lãi vài ngày"],
    "6.08": ["đêm khuya có người tới tạt sơn đỏ và ném mắm tôm vào cửa nhà người vay", "khủng bố tinh thần hàng xóm bằng cách ném chất bẩn vào cổng để đòi nợ", "tạt dầu luyn trộn sơn vào nhà dân gây khiếp sợ cả khu phố"],
    "6.09": ["núp bóng tiệm cầm đồ để tổ chức cho vay bốc bát họ trả góp hàng ngày", "mở dịch vụ bốc họ cắt lãi trước ngay trong cửa hàng cầm đồ", "cho vay tín dụng đen kiểu góp ngày dưới vỏ bọc tiệm cầm đồ"],
    "6.10": ["biết rõ là xe và đồ ăn trộm nhưng vẫn nhận cầm với giá rẻ mạt", "thường xuyên tiếp tay nhận cầm cố tài sản do các đối tượng trộm cắp mang tới", "có dấu hiệu tiêu thụ và cầm cố đồ gian không rõ xuất xứ"],
    "6.11": ["chưa đến ngày hết hạn chuộc đồ mà chủ tiệm đã tự ý đem bán tài sản của khách", "khách mang tiền đến chuộc đúng hẹn thì báo đã thanh lý mất xe rồi", "tự tiện sang nhượng đồ cầm cố khi vẫn còn trong thời gian hợp đồng"],
    "6.12": ["núp bóng ứng dụng di động hoặc tiệm bán máy cũ để nhận cầm cố tài sản", "tạo tài khoản vay cầm cố online rồi ép khách khóa iCloud điện thoại", "núp bóng tiệm điện thoại để cho vay cầm cố tài sản không phép"],
    "6.13": ["hoạt động cầm cố tấp nập nhưng không hề có sổ sách theo dõi tài sản nhận vào", "không ghi chép thông tin người gửi đồ và số khung số máy theo quy định", "bỏ qua toàn bộ sổ quản lý giao dịch cầm đồ"],
    "6.14": ["ép người đi cầm xe phải ký sẵn giấy mua bán sang tên thay vì hợp đồng cầm cố", "lập hợp đồng giả cách mua bán tài sản để dễ chiếm đoạt khi khách chậm lãi", "bắt khách ký giấy ủy quyền bán xe mới giải ngân tiền cầm đồ"],
    "6.15": ["ngoài tiền lãi còn tự đặt ra đủ loại phí giữ đồ, phí phạt chậm giờ vô lý", "thu thêm tiền bảo quản và phí phạt cao ngất ngưởng không có trong thỏa thuận", "tính thêm phụ phí cắt cổ mỗi khi khách đến gia hạn hợp đồng"],
    "6.16": ["nhận cầm cố cả sổ đỏ và giấy tờ nhà đất trái với quy định pháp luật", "giữ giấy chứng nhận quyền sử dụng đất của người dân để cho vay tiền", "làm dịch vụ cắm sổ đỏ nhà đất tư nhân không đúng thẩm quyền"],

    # Cat 7 (17)
    "7.01": ["mở phòng hát không cách âm, tiếng hát karaoke dội thẳng sang nhà dân rất ồn", "hát karaoke ầm ĩ từ tối đến khuya làm trẻ con và người già không ngủ được", "tiếng hát vọng ra ngoài inh ỏi suốt nhiều tiếng đồng hồ"],
    "7.02": ["mở dàn loa công suất lớn hết cỡ làm náo loạn cả một đoạn phố", "bật nhạc quá to vượt mức cho phép, đứng trong nhà đóng kín cửa vẫn nghe rõ", "mở loa thùng chĩa thẳng ra đường để quảng cáo và chơi nhạc cực ồn"],
    "7.03": ["tiếng trống bass đập thình thịch làm rung cả cửa kính và tường nhà bên cạnh", "đêm nằm ngủ mà cảm nhận rõ nền nhà rung lên vì tiếng bass từ quán bên", "âm trầm dội liên hồi gây nhức đầu căng thẳng cho cả dãy nhà"],
    "7.04": ["khách uống say ra trước cửa la hét ầm ĩ, gọi nhau í ới giữa đêm", "mấy người say xỉn đứng ngoài đường hò hét chửi thề không cho ai ngủ", "nhóm khách say rượu gào thét loạn xạ lúc nửa đêm"],
    "7.05": ["khách nhậu xảy ra xô xát rồi lao vào đánh nhau ngay trước mặt tiền quán", "hai nhóm thanh niên cầm ghế đuổi đánh nhau gây náo loạn cả khu vực", "đêm nào cuối tuần cũng có cảnh ẩu đả đánh lộn trước cửa cơ sở"],
    "7.06": ["tụ tập nhóm đông người cãi vã, chửi bới nhau inh ỏi ngoài ngõ", "khách với nhân viên lời qua tiếng lại chửi thề om sòm mất trật tự", "cả đám đứng trước cửa cãi nhau ầm ĩ suốt gần tiếng đồng hồ"],
    "7.07": ["thanh niên ra vào liên tục rú ga, nẹt pô xe máy nổ chát chúa trước quán", "đêm khuya vẫn có mấy xe độ pô nẹt ga ầm ầm làm giật mình cả xóm", "tụ tập đua xe và nẹt pô ngay đoạn đường trước cửa cơ sở"],
    "7.08": ["xưởng sản xuất cho chạy máy cắt, máy nén khí ầm ầm từ 4h sáng", "máy móc cơ khí hoạt động ban đêm phát ra tiếng ồn chói tai liên tục", "đêm khuya vẫn cưa gỗ đục đẽo ầm ĩ rung chuyển cả khu dân cư"],
    "7.09": ["mở loa kẹo kéo hát hò ngoài trời từ chiều tới tối mịt không chịu tắt", "mang loa kéo ra vỉa hè vừa nhậu vừa gào hát làm phiền hàng xóm", "mở loa rao bán hàng phát đi phát lại với âm lượng quá lớn suốt ngày"],
    "7.10": ["khách ngồi nhậu hô hào cụng ly hò dô ầm ĩ suốt buổi tối", "tiếng cụng cốc và hò reo từ các bàn nhậu vọng lên tận tầng trên", "quán bia đông khách hò hét cổ vũ ồn ào không ai nghỉ ngơi nổi"],
    "7.11": ["tổ chức tiệc cưới dựng rạp mở nhạc loa thùng cực lớn tới gần nửa đêm", "sự kiện ca nhạc ngoài trời bật âm thanh quá tải kéo dài đến khuya", "mở loa phục vụ tiệc tùng ồn ào cả ngày lẫn đêm"],
    "7.12": ["khách đến quán để xe tràn lan chắn hết lối đi vào ngõ, nhắc thì quay ra cãi nhau", "đỗ ô tô xe máy bịt kín cổng nhà dân xung quanh rồi gây gổ khi bị nhắc", "xếp xe chiếm cả con hẻm khiến xe cứu thương hay người dân không đi lọt"],
    "7.13": ["khách say đập vỡ chai bia, ném cốc chén xuống đường nghe choang choang", "nhậu xong nổi nóng ném chai lọ vỡ đầy vỉa hè rất nguy hiểm", "gây rối đập phá bàn ghế ngay ngoài khu vực mặt tiền"],
    "7.14": ["3-4h sáng xe tải tới bốc dỡ hàng, kéo bàn ghế sắt kèn kẹt ầm ĩ cả phố", "tầm rạng sáng nhân viên dọn dẹp quăng đồ đạc tạo tiếng động lớn đánh thức mọi người", "xe chở hàng bấm còi và xuống hàng ầm ầm lúc mọi người đang ngủ say"],
    "7.15": ["bật nhạc và livestream bán hàng hò hét ầm ĩ qua loa từ tối tới khuya", "nhóm thanh niên tụ tập quay clip livestream la lối om sòm ngoài đường", "phát trực tiếp ồn ào với tiếng micro vang khắp dãy phố"],
    "7.16": ["đông nghịt người tụ tập đứng tràn ra lòng đường trước cửa gây cản trở giao thông", "tối nào khách cũng đứng chật kín vỉa hè và lòng đường rất lộn xộn", "tụ tập thành đám đông trước quán gây ùn tắc và mất trật tự công cộng"],
    "7.17": ["người dân sang góp ý nhẹ nhàng về tiếng ồn thì bị chủ và khách quay ra chửi bới gây rối", "nhắc nhở giữ trật tự nhưng nhóm người ở đây còn thách thức đập cửa nhà dân", "có thái độ hung hăng gây rối mỗi khi hàng xóm lên tiếng phàn nàn"],

    # Cat 8 (17)
    "8.01": ["nhà nhiều tầng làm kinh doanh nhưng chỉ có đúng một lối vào, không có lối thoát nạn", "thiết kế kín bưng bốn phía, không thấy có cửa thoát hiểm dự phòng nào", "tòa nhà cải tạo thành nhiều phòng nhưng hoàn toàn thiếu lối thoát nạn thứ hai"],
    "8.02": ["chất đầy thùng bia và hàng hóa chắn kín lối đi cầu thang thoát hiểm", "hành lang dẫn ra cửa thoát nạn bị biến thành chỗ chứa đồ đạc chật cứng", "để bàn ghế hỏng và vật liệu bít hết lối thoát hiểm tầng trên"],
    "8.03": ["đang có đông khách bên trong nhưng cửa thoát hiểm lại bị khóa xích chặt", "chủ cơ sở lấy ổ khóa khóa cứng cửa thoát nạn vì sợ khách trốn vé", "lối thoát hiểm phía sau luôn trong tình trạng chốt khóa chặt khi đang hoạt động"],
    "8.04": ["đi khắp các tầng không thấy trang bị bình chữa cháy nào, có mấy bình thì gỉ sét hết hạn", "bình cứu hỏa treo cho có chứ đồng hồ áp suất về 0 từ lâu rồi", "thiếu hoàn toàn phương tiện chữa cháy tại chỗ theo quy định"],
    "8.05": ["cơ sở đông người nhưng không hề lắp đặt hệ thống đầu báo khói hay chuông báo cháy", "tủ trung tâm báo cháy tắt ngấm, không có thiết bị cảnh báo khi có sự cố", "xây dựng nhiều phòng kín mà không trang bị cảm biến báo cháy"],
    "8.06": ["hệ thống dây điện câu móc chằng chịt qua mái tôn và khung sắt rất dễ chập cháy", "ổ điện quá tải nối dây trần loằng ngoằng ngay sát khu vực để đồ dễ cháy", "đường dây điện cũ nát hở lõi đồng, thỉnh thoảng còn thấy tóe tia lửa"],
    "8.07": ["tự dựng vách ngăn các phòng bằng tấm xốp và gỗ ép rất dễ bắt lửa", "sử dụng vật liệu trang trí rẻ tiền dễ cháy tràn lan trên trần và tường", "ngăn phòng bằng nhựa và mút xốp không đảm bảo tiêu chuẩn chống cháy"],
    "8.08": ["cơi nới thêm chuồng cọp sắt bịt kín hết cửa sổ và ban công các tầng trên", "hàn khung sắt kín mít bên ngoài mặt tiền không chừa lối thoát nào khi hỏa hoạn", "xây dựng cơi nới thêm tầng bằng tôn và sắt thép sai thiết kế an toàn"],
    "8.09": ["đặt cả loạt bình gas công nghiệp ngay sát bếp lửa và hộp cầu dao điện", "để bình gas ngoài hành lang chung sát chỗ để xe máy rất mất an toàn", "dây dẫn gas cũ kỹ đặt cạnh nguồn nhiệt cao nguy cơ nổ rất lớn"],
    "8.10": ["tận dụng gầm cầu thang và chiếu nghỉ để chất đầy bìa carton, nhựa dễ cháy", "chứa hàng hóa dễ bắt lửa dọc theo lối cầu thang duy nhất của tòa nhà", "để thùng sơn và vải vụn ngay khu vực cầu thang đi lại"],
    "8.11": ["hàng chục xe máy điện cắm sạc tập trung qua đêm dưới tầng hầm chật hẹp", "sạc nhiều xe điện cùng lúc bằng ổ cắm nối dài cũ kỹ trong nhà để xe không người trông", "bãi xe tầng 1 vừa chứa xe xăng vừa cắm sạc hàng loạt xe điện suốt đêm"],
    "8.12": ["quy mô cơ sở lớn nhiều tầng mà thiếu hẳn dàn vòi phun chữa cháy tự động", "thiếu họng nước vách tường và đầu phun chữa cháy theo tiêu chuẩn bắt buộc", "diện tích kinh doanh rộng nhưng không có hệ thống cấp nước chữa cháy riêng"],
    "8.13": ["hệ thống đèn chỉ dẫn lối thoát exit hỏng tắt hết từ lâu không ai thay", "hành lang tối om, biển báo hướng thoát nạn không sáng đèn dự phòng", "đèn chiếu sáng sự cố và biển exit đều hư hỏng không hoạt động"],
    "8.14": ["các phòng hát lót toàn bộ bằng mút xốp cách âm loại thường rất dễ cháy lan", "tường phòng karaoke dán đầy vật liệu tiêu âm dễ bắt lửa và sinh khói độc", "chưa thay thế lớp cách âm dễ cháy trong phòng hát theo quy định mới"],
    "8.15": ["thường xuyên đốt vàng mã và hút thuốc lá ngay sát cửa kho chứa đồ dễ cháy", "nhân viên vừa làm việc cạnh thùng dung môi vừa phì phèo thuốc lá rất nguy hiểm", "đốt rác và giấy tờ ngay cạnh khu vực tập kết hàng hóa dễ bắt lửa"],
    "8.16": ["lập kho chứa hàng trăm thùng sơn và hóa chất dung môi ngay giữa khu dân cư đông đúc", "tàng trữ hóa chất dễ cháy nổ trong nhà dân sát vách nhiều hộ gia đình", "mùi dung môi sơn bốc ra nồng nặc từ kho hàng không đảm bảo khoảng cách an toàn"],
    "8.17": ["tòa chung cư mini xây 7-8 tầng đông người ở nhưng chỉ có duy nhất một cầu thang bộ", "nhà cho thuê nhiều tầng thiết kế ống kín, không có thang thoát hiểm ngoài trời", "hàng chục phòng trọ chồng tầng nhưng chỉ đi chung một lối cầu thang hẹp"],

    # Cat 9 (19)
    "9.01": ["bày bán tràn lan quần áo, mỹ phẩm giả mạo các nhãn hiệu nổi tiếng", "buôn bán hàng nhái kém chất lượng nhưng gắn mác hàng chính hãng lừa khách", "cửa hàng nhập số lượng lớn hàng giả về bán công khai cho người tiêu dùng"],
    "9.02": ["tập kết và bán nhiều thùng hàng ngoại nhập lậu không có hóa đơn chứng từ", "kinh doanh hàng xách tay trốn thuế không có tem phụ tiếng Việt", "chứa kho hàng nhập lậu số lượng lớn để phân phối đi các nơi"],
    "9.03": ["bán các loại rượu ngâm và rượu đóng chai không rõ nguồn gốc xuất xứ", "phục vụ rượu tự pha chế không tem nhãn khiến nhiều khách uống xong bị mệt", "kinh doanh rượu ngoại nghi làm giả không có hóa đơn nguồn gốc"],
    "9.04": ["công khai bán thuốc lá điện tử và tinh dầu pod cho cả học sinh mặc đồng phục", "bày bán đủ loại vape, thuốc lá điện tử cấm ngay gần cổng trường", "lén bán thuốc lá điện tử cho thanh thiếu niên qua mạng và tại quầy"],
    "9.05": ["gần tết thấy tàng trữ và lén bán pháo nổ, pháo bi trái phép", "rao bán các loại pháo nổ nhập lậu cho người quen quanh khu vực", "chứa pháo nổ trái phép trong nhà rất nguy hiểm cho hàng xóm"],
    "9.06": ["bán rượu bia thoải mái cho mấy em học sinh nhìn rõ là chưa đủ 18 tuổi", "không kiểm tra độ tuổi, cứ trẻ em vào mua bia rượu là bán bình thường", "nhóm học sinh cấp 2 ngồi uống bia ngay tại quán mà chủ vẫn tiếp"],
    "9.07": ["cửa hàng chuyên thu mua điện thoại và phụ tùng xe máy nghi là đồ trộm cắp", "thấy nhiều đối tượng khả nghi mang đồ ăn trộm tới bán lại cho tiệm này", "tiêu thụ tài sản không rõ nguồn gốc do kẻ gian trộm được mang đến"],
    "9.08": ["chủ cơ sở có lời lẽ đe dọa, thậm chí đẩy ngã hành hung người dân khi bị góp ý", "người của quán dọa đánh người hàng xóm vì dám báo cơ quan chức năng", "hành hung khách say và người đi đường gây thương tích ngay trước cửa"],
    "9.09": ["bày bàn ghế, dựng mái che lấn chiếm sạch sẽ vỉa hè và cả phần lòng đường", "chiếm dụng toàn bộ lối đi bộ để kinh doanh khiến người dân phải đi xuống lòng đường", "để bảng hiệu và hàng hóa tràn lan ra đường gây cản trở giao thông nghiêm trọng"],
    "9.10": ["nhốt trăn, cầy hương và một số động vật hoang dã trong lồng sắt để bán làm thịt", "bán đặc sản thịt thú rừng trái phép ngay tại nhà hàng", "nuôi nhốt công khai động vật quý hiếm không giấy tờ để chào mời khách"],
    "9.11": ["xả thẳng nước thải đen ngòm bốc mùi hôi thối ra rãnh thoát nước chung của khu phố", "đêm khuya lén chở rác thải công nghiệp ra đổ trộm ở bãi đất trống đầu ngõ", "đổ dầu mỡ và nước rửa bẩn tràn ra đường gây ô nhiễm nặng"],
    "9.12": ["bán các loại thuốc đông y và thực phẩm chức năng tự đóng gói không rõ nguồn gốc", "rao bán thuốc chữa bệnh không có số đăng ký và không rõ thành phần", "bán thuốc tân dược trôi nổi không hóa đơn chứng từ cho người dân"],
    "9.13": ["lén in ấn và dán tem nhãn giả hạn sử dụng lên các lô hàng đã cũ", "cơ sở chuyên làm giả tem chống hàng giả và bao bì sản phẩm", "tự đóng gói hàng kém chất lượng rồi dán nhãn mác thương hiệu lớn"],
    "9.14": ["rao bán súng hơi bắn đạn chì, dao kiếm và mã tấu trái phép", "chứa nhiều hung khí tự chế và súng hơi để bán cho khách đặt qua mạng", "kinh doanh lén lút dao bấm, gậy ba khúc không được phép"],
    "9.15": ["tự ý căng dây lập bãi trông giữ xe trái phép trên vỉa hè rồi thu giá cắt cổ", "thu tiền gửi xe gấp ba bốn lần quy định mà không có vé niêm yết giá", "chiếm đất công làm bãi đỗ xe tự phát thu tiền không phép"],
    "9.16": ["cố tình không niêm yết giá rồi chặt chém khách du lịch giá cao gấp nhiều lần", "lừa bán đặc sản kém chất lượng với giá trên trời cho khách từ nơi khác tới", "tính tiền hóa đơn khống, ép khách du lịch phải trả số tiền vô lý"],
    "9.17": ["khách phát hiện có mắt camera quay lén giấu trong ổ điện ở phòng riêng", "nghi chủ cơ sở lắp thiết bị ghi hình bí mật trong phòng thay đồ và nhà vệ sinh", "tìm thấy camera siêu nhỏ đặt hướng thẳng vào giường trong phòng nghỉ"],
    "9.18": ["căn nhà này có nhiều biểu hiện rất mờ ám, tối nào cũng nhiều người lạ ra vào kín đáo", "chỗ này hoạt động rất bất thường, cửa đóng then cài cả ngày nhưng đêm lại tấp nập", "có dấu hiệu vi phạm pháp luật rõ rệt nhưng giấu kín bên trong, đề nghị kiểm tra"],
    "9.19": ["mở văn phòng cung cấp dịch vụ đòi nợ thuê trái với quy định cấm của pháp luật", "tập hợp nhóm người chuyên đi nhận hợp đồng đòi nợ thuê cho các bên", "hoạt động môi giới và thực hiện đòi nợ thuê trá hình dưới tên công ty tư vấn"],
}

OUT_OF_SCOPE_PHRASES = [
    "Cho em hỏi thủ tục đăng ký tạm trú trực tuyến thì nộp hồ sơ trên cổng nào ạ",
    "Đèn chiếu sáng công cộng đầu ngõ bị cháy bóng tối om mấy hôm nay, mong bên điện lực sớm sửa",
    "Vừa có vụ va chạm giao thông nhẹ giữa hai xe máy ngay ngã tư, đường đang ùn ứ",
    "Cống thoát nước trước dãy nhà bị tắc nghẽn khiến nước mưa dâng ngập lối đi",
    "Gia đình có bác lớn tuổi bị lẫn đi lạc từ chiều chưa thấy về, nhờ mọi người lưu ý giúp",
    "Cho tôi hỏi muốn làm lại giấy đăng ký xe bị rơi mất thì cần chuẩn bị giấy tờ gì",
    "Cây xanh ven đường bị gãy cành sau cơn gió lớn, sợ rơi trúng người đi đường",
    "Hỏi thăm lịch làm căn cước gắn chip lưu động tại phường tuần này vào thứ mấy ạ",
    "Nhà tôi vừa bị mất trộm chiếc xe đạp để ngoài sân, muốn hỏi quy trình trình báo",
    "Đường ống nước sạch ngoài ngõ bị vỡ phun nước lênh láng từ sáng tới giờ",
]

# Compositional spam generators so >= 90% of non-FLOOD spam frames are unique
SPAM_TEMPLATES = {
    "AD_LOAN": [
        "Hỗ trợ {loan_type} hạn mức {amount} chỉ cần CCCD, {perk}, giải ngân trong {time_fast}",
        "Cần {need} liên hệ ngay bên mình, {loan_type} lãi suất ưu đãi {rate}, {perk}",
        "Dịch vụ tài chính cá nhân: {loan_type} {amount}, {perk}, hỗ trợ cả khách hàng {extra_loan}",
    ],
    "AD_GAMBLING": [
        "Sân chơi {game_type} uy tín hàng đầu, nạp lần đầu tặng {bonus}, rút tiền siêu tốc {time_fast}",
        "Mở thưởng {game_type} tỷ lệ ăn cao nhất thị trường, hoàn trả {rate} mỗi ngày, bảo mật tuyệt đối",
        "Đăng ký tài khoản {game_type} nhận ngay code tân thủ {bonus}, hỗ trợ nạp rút tự động 24/7",
    ],
    "AD_JOB": [
        "Tuyển gấp cộng tác viên {job_task} tại nhà, mỗi ngày chỉ cần {hours}, thu nhập {income}",
        "Cần tìm người làm thêm {job_task} qua điện thoại, không yêu cầu kinh nghiệm, trả lương {pay_freq}",
        "Cơ hội việc làm online: {job_task}, thời gian linh hoạt {hours}, nhận ngay {income}",
    ],
    "AD_PRODUCT": [
        "Xả kho thanh lý lô {product} chính hãng giảm sốc {discount}, miễn phí giao hàng toàn quốc",
        "Chuyên cung cấp {product} nhập khẩu chất lượng cao, ưu đãi {discount} cho khách đặt hôm nay",
        "Khuyến mãi cực lớn: mua {product} tặng kèm quà hấp dẫn, cam kết {guarantee}",
    ],
    "AD_SERVICE": [
        "Đội ngũ chuyên {service} uy tín giá rẻ, có mặt nhanh sau {time_fast}, bảo hành dài hạn",
        "Nhận {service} trọn gói cho hộ gia đình và cơ quan, báo giá minh bạch, phục vụ 24/7",
        "Cơ sở {service} chuyên nghiệp nhiều năm kinh nghiệm, giảm ngay {discount} khi đặt lịch trước",
    ],
    "AD_REALESTATE": [
        "Cần bán gấp lô {re_type} vị trí đẹp, diện tích {area_m2}, sổ đỏ chính chủ giá {re_price}",
        "Cho thuê {re_type} mới xây đầy đủ nội thất, diện tích {area_m2}, giờ giấc tự do giá {re_price}",
        "Mở bán dự án {re_type} trung tâm, chiết khấu {discount} cho khách cọc sớm, hỗ trợ vay ngân hàng",
    ],
    "AD_FAKEDOC": [
        "Nhận hỗ trợ làm nhanh các loại {doc_type} phôi chuẩn như thật, bảo mật thông tin tuyệt đối",
        "Chuyên cung cấp dịch vụ làm {doc_type} lấy nhanh trong tuần, giao tận tay kiểm tra mới thanh toán",
    ],
    "AD_PHISHING": [
        "[Thông báo khẩn] Tài khoản {acct_type} của bạn có dấu hiệu bất thường, xác minh ngay để tránh bị khóa",
        "Chúc mừng thuê bao của bạn đã trúng {prize} chương trình tri ân, bấm xác nhận nhận thưởng ngay hôm nay",
        "Hệ thống yêu cầu cập nhật thông tin {acct_type} trước 24h hôm nay để không bị gián đoạn dịch vụ",
    ],
    "AD_DISGUISED": [
        "Chỗ kia làm ăn quá tệ và ồn ào quá giờ, mời anh em ghé sang cơ sở bên mình {adv_perk} giảm ngay {discount}",
        "Quán bên cạnh vừa đắt vừa hay bị kiểm tra, mọi người chuyển qua chỗ mình {adv_perk}, phục vụ chu đáo hơn hẳn",
    ],
    "NS_TEST": [
        "test {rand_tag}", "thử ứng dụng lần {num}", "gửi thử xem hệ thống có nhận được không {rand_tag}",
        "kiểm tra kết nối app chút thôi {rand_tag}", "alo thử tính năng gửi tin báo {num}",
    ],
    "NS_KEYBOARD": [
        "{gibberish}", "{gibberish} {gibberish2}",
    ],
    "NS_SYMBOL": [
        "{sym}", "{sym} {num}",
    ],
    "NS_GREETING": [
        "alo chào quản trị viên buổi {tod} nhé", "xin chào mọi người trên ứng dụng {rand_tag}",
        "có anh chị cán bộ nào đang trực ở đây không ạ {rand_tag}", "hello ad chúc một ngày làm việc tốt lành",
    ],
    "NS_CHATTER": [
        "hôm nay thời tiết {weather} quá mọi người nhỉ, đi ngoài đường mệt ghê {chat_tail}",
        "giao diện ứng dụng này nhìn {app_adj} phết, mà muốn đổi ảnh đại diện thì bấm chỗ nào vậy {chat_tail}",
        "ngồi trực rảnh rỗi quá vào ngắm bản đồ chơi chút, có ai biết quán {food} nào ngon quanh đây không",
        "vừa đi dạo một vòng quanh khu này thấy đông vui quá, không biết tối nay có sự kiện gì không ta",
    ],
    "NS_MISDIRECTED": [
        "{rel_person} ơi tối nay con về muộn tầm {hr_miss}h, cả nhà cứ ăn cơm trước đừng chờ nhé",
        "nhớ ghé chợ mua giúp {buy_item} với ít trái cây mang về nấu bữa tối nha {rel_person}",
        "anh gửi file {work_doc} qua hộp thư rồi đấy, chiều nhớ kiểm tra lại giúp trước lúc họp",
        "tí nữa tan làm qua đón bé ở lớp học thêm giùm mình nhé, hôm nay mình bận việc đột xuất",
    ],
    "PR_ABSURD": [
        "phát hiện cơ sở này nuôi giấu {absurd_creature} trong tầng hầm, đêm nào nó cũng gầm rú rung đất",
        "có nhóm {absurd_creature} tới thuê phòng ở dài ngày mà không chịu khai báo tạm trú",
        "chủ quán đang cất giấu {absurd_obj} trên sân thượng gây mất an toàn khu phố, đề nghị kiểm tra gấp",
    ],
    "PR_SILLY_COMPLAINT": [
        "quán bán {food} ngon quá mức quy định làm tháng nào em cũng hết sạch tiền lương, đề nghị xử lý",
        "chủ quán pha đồ uống ngon quá khiến khách xếp hàng dài làm em đứng chờ mỏi chân lắm rồi",
        "quán hát hay quá làm em đứng ngoài nghe quên luôn giờ về nấu cơm cho gia đình",
    ],
    "PR_FAKE_EMERGENCY": [
        "báo khẩn cấp nhà em đang cháy to lắm, à mà là cháy túi cuối tháng chưa có lương thôi",
        "có quả bom khổng lồ ngay đầu ngõ, đùa đấy chứ là bom bia hơi mát lạnh mời mọi người",
        "cấp cứu có vụ cướp trắng trợn ở đây, cướp mất trái tim em vì nhân viên cười duyên quá",
    ],
    "PR_PERSONAL_TROLL": [
        "nhờ công an qua bắt ông chồng em tên {person_name} đang trốn việc ngồi tụ tập với hội bạn về rửa bát",
        "tố cáo thằng bạn thân tên {person_name} hứa trả nợ từ tháng trước tới giờ vẫn lặn mất tăm",
        "đề nghị triệu tập đứa em tên {person_name} vì tội mượn áo đẹp đi chơi mà không xin phép",
    ],
    "PR_TEST_POLICE": [
        "có vi phạm nghiêm trọng lắm luôn, đùa thôi em nhắn thử xem hệ thống có ai đọc thật không",
        "báo giả một tin xem bao lâu thì cán bộ phản hồi lại nhé, đừng xuống thật mất công",
    ],
    "PR_FICTION": [
        "thấy {fict_char} đang giăng tơ và tụ tập gây náo loạn trên mái nhà làm mất an toàn",
        "{fict_char} cùng đồng bọn đang mở tiệc bay lắc trong phòng kín tầng trên, đề nghị tới bắt ngay",
        "người dân nhìn thấy {fict_char} không đội mũ bảo hiểm bay vèo vèo qua đầu ngõ gây mất trật tự",
    ],
    "HA_INSULT_PERSON": [
        "cái bà {person_name} bán hàng đầu ngõ ăn nói láo toét vô duyên kinh khủng, bắt đi cho khuất mắt",
        "thằng cha {person_name} mặt mũi hãm tài, thái độ kênh kiệu với mọi người xung quanh",
        "con mụ {person_name} tính tình xấu xa chuyên đi đặt điều nói xấu người khác, đề nghị xử lý nó",
    ],
    "HA_FALSE_ACCUSE": [
        "cả nhà thằng {person_name} toàn một lũ lừa đảo vô học, chẳng có ai tử tế cả, bắt hết đi",
        "mấy người ở căn nhà của ông {person_name} nhìn mặt gian manh toàn phường trộm cắp, đuổi hết đi",
    ],
    "HA_NEIGHBOR_FEUD": [
        "đề nghị phường xử phạt bà hàng xóm {person_name} vì hay nhìn đểu và quét rác sát ranh giới nhà tôi",
        "ông {person_name} nhà bên nuôi con mèo cứ hay trèo sang sân nhà tôi nằm phơi nắng, đuổi đi giùm",
        "gia đình bà {person_name} suốt ngày soi mói chuyện riêng tư nhà người khác rất khó chịu",
    ],
    "HA_INSULT_AUTHORITY": [
        "ứng dụng làm ra để trưng cho đẹp à, báo mấy lần rồi chẳng thấy ai giải quyết, ăn lương làm gì",
        "hệ thống chán đời, gửi tin báo lên toàn im re không thấy động tĩnh gì cả",
    ],
    "HA_DISCRIMINATION": [
        "mấy người từ vùng khác mới chuyển tới khu này sinh sống phiền phức quá, đề nghị không cho thuê nữa",
        "người nơi khác đến đây ở nhiều làm xáo trộn nếp sống khu phố, yêu cầu đuổi bớt đi",
    ],
    "HA_DOXX": [
        "cảnh báo thằng {person_name} làm ở công ty cũ, chạy xe biển số 29A-{plate} chuyên đi nói xấu lừa gạt",
        "đăng thông tin con {person_name} biển số xe 51G-{plate} hay vay tiền bạn bè rồi trốn tránh",
    ],
    "FL_SHORT_REPEAT": [
        "ồn quá", "xử lý ngay đi", "quá đáng lắm rồi", "giải quyết nhanh lên", "không ngủ được nữa", "vẫn chưa ai đến à",
    ],
}

SPAM_SLOTS = {
    "loan_type": ["vay tiêu dùng nhanh", "vay vốn kinh doanh", "vay tín chấp", "vay tiền mặt", "vay trả góp"],
    "amount": ["10-50 triệu", "20-100 triệu", "5-30 triệu", "lên tới 200 triệu", "từ 15 triệu"],
    "perk": ["không thẩm định người thân", "không cần thế chấp tài sản", "hồ sơ duyệt tự động", "bảo mật tuyệt đối"],
    "time_fast": ["15 phút", "10 phút", "30 phút", "5 phút", "trong ngày"],
    "need": ["vốn xoay vòng", "tiền gấp cuối tháng", "tiền trang trải", "vốn nhập hàng"],
    "rate": ["0,8%/tháng", "1,2%/tháng", "cực thấp", "ưu đãi nhất năm"],
    "extra_loan": ["nợ xấu nhóm 2", "không chứng minh thu nhập", "làm tự do", "sinh viên"],
    "game_type": ["nổ hũ đổi thưởng", "cá cược thể thao", "casino trực tuyến", "lô đề online", "bắn cá ăn xu"],
    "bonus": ["100% giá trị", "188k miễn phí", "88k trải nghiệm", "50% lần nạp đầu"],
    "job_task": ["chốt đơn hàng", "nhập liệu văn bản", "đánh giá sản phẩm", "tương tác bài viết", "trực tin nhắn"],
    "hours": ["2-3 tiếng rảnh", "1-2 giờ buổi tối", "thời gian tự chọn", "3 tiếng mỗi ngày"],
    "income": ["300k-500k/ngày", "6-10 triệu/tháng", "2 triệu/tuần", "400k mỗi ngày"],
    "pay_freq": ["theo ngày", "cuối tuần", "ngay sau mỗi ca", "chuyển khoản trực tiếp"],
    "product": ["mỹ phẩm dưỡng da", "thực phẩm chức năng", "đồ gia dụng thông minh", "nước hoa chiết", "đồng hồ thời trang", "tai nghe không dây", "giày thể thao"],
    "discount": ["30%", "40%", "50%", "25%", "20%"],
    "guarantee": ["đổi trả trong 7 ngày", "hàng chuẩn kiểm tra trước khi nhận", "bảo hành 12 tháng"],
    "service": ["hút bể phốt thông tắc cống", "sửa chữa điện nước điều hòa", "chuyển nhà trọn gói", "khoan cắt bê tông", "vệ sinh công nghiệp", "sửa máy giặt tủ lạnh"],
    "re_type": ["đất nền khu đô thị", "căn hộ chung cư mini", "nhà nguyên căn", "phòng trọ cao cấp", "mặt bằng kinh doanh"],
    "area_m2": ["45m2", "60m2", "80m2", "35m2", "100m2", "55m2"],
    "re_price": ["chỉ 4,5 triệu/tháng", "1,8 tỷ thương lượng", "3,2 triệu/tháng", "2,4 tỷ bao sang tên", "5 triệu/tháng"],
    "doc_type": ["bằng đại học cao đẳng", "chứng chỉ tin học ngoại ngữ", "giấy phép lái xe", "giấy tờ xe các loại"],
    "acct_type": ["định danh điện tử", "ngân hàng trực tuyến", "ví thanh toán", "hồ sơ bảo hiểm"],
    "prize": ["phiếu mua hàng 5 triệu", "điện thoại đời mới", "phần quà tri ân 10 triệu", "chuyến du lịch miễn phí"],
    "adv_perk": ["phòng ốc mới tinh cách âm tốt", "giá mềm hơn hẳn lại sạch sẽ", "không gian thoáng đãng an toàn"],
    "tod": ["sáng", "trưa", "chiều", "tối"],
    "weather": ["nóng bức", "oi ả", "mưa tầm tã", "se lạnh", "nắng gắt"],
    "app_adj": ["đẹp", "gọn gàng", "dễ dùng", "mượt mà", "lạ mắt"],
    "food": ["phở bò", "bún chả", "trà sữa", "bánh mì", "cơm tấm", "hủ tiếu", "bún bò"],
    "rel_person": ["mẹ", "bố", "chị", "anh", "em", "vợ", "chồng"],
    "buy_item": ["hai bó rau muống với nửa cân thịt", "một ký cam với hộp sữa tươi", "ít hành ngò và cá thu", "bịch gạo với chai nước mắm"],
    "work_doc": ["báo cáo doanh thu tháng", "bảng chấm công nhân sự", "hợp đồng đối tác", "slide thuyết trình"],
    "absurd_creature": ["khủng long bạo chúa", "12 người ngoài hành tinh", "rồng lửa phun khói", "ma cà rồng", "đàn kỳ lân"],
    "absurd_obj": ["đĩa bay vũ trụ", "cỗ máy thời gian", "tàu ngầm hạt nhân", "tên lửa tự chế bay lên mặt trăng"],
    "person_name": ["Hùng", "Lan", "Tuấn", "Mai", "Cường", "Hương", "Dũng", "Thảo", "Tư", "Bảy", "Sáu", "Năm"],
    "fict_char": ["Người Nhện", "Tôn Ngộ Không", "Siêu Nhân Gao", "Doraemon", "Batman", "Thanos", "Naruto"],
    "chat_tail": ["nhỉ", "vậy ta", "mọi người ơi", "nha", "ạ", ""],
}

# Rich contextual fillers for L / XL length and lexical diversity (> 8,000 unique words)
CONTEXT_DETAILS = [
    "tình trạng này đã kéo dài suốt nhiều tuần liền khiến bà con trong tổ dân phố vô cùng bức xúc",
    "nhà tôi có người già bị bệnh tim và cháu nhỏ chuẩn bị thi học kỳ nên không thể chịu đựng thêm được nữa",
    "chúng tôi đã nhiều lần sang nhắc nhở trực tiếp nhưng phía cơ sở phớt lờ, không hề có thiện chí khắc phục",
    "người dân xung quanh đều chứng kiến sự việc rõ ràng và sẵn sàng làm chứng khi cán bộ xuống xác minh",
    "nếu không sớm có biện pháp kiểm tra xử lý dứt điểm thì nguy cơ xảy ra sự cố đáng tiếc là rất lớn",
    "mỗi lần đi làm ca về mệt mỏi chỉ mong được nghỉ ngơi yên tĩnh mà cũng không yên với chỗ này",
    "khu vực này vốn là khu dân cư yên bình, có nhiều gia đình công chức và học sinh sinh sống",
    "tôi đi ngang qua đây mỗi ngày đều chứng kiến cảnh tượng lộn xộn này tái diễn liên tục",
    "hàng xóm láng giềng ai cũng ngại va chạm vì sợ bị trả thù nên tôi mới phải nhắn qua ứng dụng",
    "mong các đồng chí công an phường bố trí lực lượng xuống kiểm tra đột xuất vào khung giờ cao điểm",
    "theo quan sát của tôi từ ban công tầng trên thì hoạt động diễn ra rất bài bản và có người cảnh giới",
    "trước đây tổ trưởng dân phố từng lập biên bản nhắc nhở nhưng chỉ êm được vài hôm rồi đâu lại vào đấy",
    "điều khiến mọi người lo lắng nhất là sự an toàn của trẻ em và người đi bộ qua lại khu vực này",
    "rất mong cơ quan chức năng sớm vào cuộc xác minh, xử phạt nghiêm minh để trả lại sự bình yên cho khu phố",
    "tôi xin cam đoan những thông tin phản ánh trên đây là hoàn toàn đúng sự thật do chính mắt tôi nhìn thấy",
]

OPENINGS = {
    "FORMAL": [
        "Kính gửi Công an phường,", "Tôi xin trân trọng phản ánh tới quý cơ quan:",
        "Kính báo lãnh đạo phường và lực lượng chức năng,", "Đề nghị cơ quan chức năng xem xét sự việc sau:",
        "Thay mặt một số hộ dân trong khu vực, tôi xin phản ánh:", "",
    ],
    "NEUTRAL": [
        "Xin báo tin,", "Phản ánh tình trạng", "Báo với phường việc", "Khu vực này hiện có",
        "Người dân xin báo cáo", "Thông tin phản ánh:", "", "", "",
    ],
    "ANGRY": [
        "Bực mình không chịu nổi nữa rồi,", "Quá đáng lắm rồi đấy,", "Làm ăn kiểu gì kỳ cục vậy,",
        "Hết chịu nổi cái chỗ này rồi,", "Đêm nào cũng như đêm nào,", "", "",
    ],
    "CASUAL": [
        "Mọi người ơi,", "Ad ơi xem giùm chỗ này,", "Nghe nói khu này có", "Báo nhẹ một vụ nha,",
        "Ủa cho hỏi chỗ này", "", "", "",
    ],
    "POLITE_YOUNG": [
        "Dạ cháu chào các chú công an ạ,", "Em xin phép báo tin cho các anh chị ạ,",
        "Dạ thưa cô chú cán bộ, em muốn phản ánh một việc ạ,", "Con chào các chú, con xin báo việc này ạ,", "",
    ],
}

CLOSINGS = {
    "FORMAL": [
        "Đề nghị quý cơ quan sớm kiểm tra và xử lý theo đúng quy định pháp luật.",
        "Rất mong nhận được sự vào cuộc kịp thời của lực lượng chức năng.",
        "Xin chân thành cảm ơn sự quan tâm giải quyết của các đồng chí.",
    ],
    "NEUTRAL": [
        "Mong phường sớm cử người xuống kiểm tra.", "Nhờ cán bộ xem xét và xử lý giúp.",
        "Đề nghị xác minh lại tình trạng trên.", "Mong sớm có biện pháp chấn chỉnh.",
    ],
    "ANGRY": [
        "Xử lý dứt điểm giùm đi chứ để kéo dài mãi sao sống nổi!",
        "Đề nghị phạt thật nặng cho chừa đi chứ dân khổ quá rồi!",
        "Không giải quyết sớm là bà con kéo lên phường đấy!",
    ],
    "CASUAL": [
        "Nhờ ad kiểm tra xử lý giùm nha.", "Xem giải quyết sớm giúp bà con với nhé.",
        "Chứ để vầy hoài mệt mỏi lắm luôn.",
    ],
    "POLITE_YOUNG": [
        "Cháu cảm ơn các chú rất nhiều ạ.", "Em mong các anh chị hỗ trợ xử lý sớm ạ.",
        "Con xin cảm ơn các cô chú cán bộ nhiều ạ.",
    ],
}

DIALECT_TAGS = {
    "BAC": ["nhà em", "ầm ĩ", "đêm hôm", "thế", "nhé", "chẳng thấy", "bực quá"],
    "TRUNG": ["răng mà", "rứa", "mô", "chi mà", "hắn", "tê", "quá trời"],
    "NAM": ["dữ lắm", "quá trời", "tụi nó", "hông", "mấy ổng", "nha", "giùm tui"],
    "TRUNGTINH": ["", "", ""],
}

# Hard-case specific text snippets
HC07_INDIRECT_CAT5 = [
    "phòng số 3 tối nào cũng đóng kín cửa, mùi khét ngọt lạ lùng bay sang, mấy đứa bước ra mắt mũi đờ đẫn",
    "mấy cô gái ăn mặc thiếu vải đứng đón khách nam từng lượt nửa tiếng lại ra, lễ tân còn đứng hành lang ra hiệu",
    "cứ chiều muộn là cả chục người tới đọc mấy cặp số rồi đưa tiền mặt cho bà chủ ghi vào mảnh giấy nhỏ",
    "thanh niên vào phòng VIP mang theo mấy bình kim loại lớn, bơm vào bóng rồi chuyền tay nhau cười sặc sụa",
    "đằng sau phòng kín nghe tiếng xóc chén đĩa lách cách và tiếng hô đặt cửa ăn thua rất rôm rả",
]

HC11_NEGATION_CAT7 = [
    "quán karaoke đầu ngõ đã đóng cửa đúng 12h rồi, nhưng đám khách say vẫn đứng trước cửa la hét đánh nhau",
    "cơ sở đã tắt biển ngừng đón khách đúng giờ quy định, chỉ có khách ra về tụ tập nẹt pô chửi bới ầm ĩ",
    "quán không mở quá giờ nhưng từ 9h tối đã mở loa quá to làm rung hết kính nhà hàng xóm",
]

HN10_STRANGE_BUT_REAL = [
    "nhà hàng nhốt mấy con trăn lớn và nhím trong lồng sắt ngay cửa cho khách chọn làm thịt",
    "quán cà phê nuôi hai con chó dữ không rọ mõm thả rông ngay lối đi khiến khách và trẻ em hoảng sợ",
    "cơ sở tự chế bể nuôi cá sấu nhỏ ngay sân sau để câu khách đến ăn nhậu, rào chắn rất sơ sài",
]

HN13_REPORTING_AD = [
    "có nhóm người lén dán tờ rơi cho vay nặng lãi kín hết cột điện và tường nhà dân trong ngõ",
    "ai đó rải đầy danh thiếp quảng cáo cá cược và vay nóng trước cổng trường học mỗi sáng",
    "trên bờ tường khu phố bị xịt sơn quảng cáo số điện thoại cho vay góp ngày rất phản cảm",
]
