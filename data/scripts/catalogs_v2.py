#!/usr/bin/env python3
"""
Expanded V2 catalogs meeting 09-sua-v1-thanh-v2.md (B2, B3, B4, B5):
- CATALOG_VERSION = "v2.0"
- 24 distinct phrasings per behaviour (3,600 total across 150 behaviours),
  with 6/24 (25%) reserved exclusively for the last 20% of the timeline (G8)
- Dedicated short-core (XS/S) complete clauses per category/behaviour (A2)
- >= 400 spam templates (>= 12 per subtype across 32 subtypes), including
  short natural local-business ads (karaoke combos, massage discounts, etc.) (B3)
- >= 100 natural out-of-scope situations without fixed "(khu vực đường ...)" (B5)
- >= 15 connectors shared between multi-label and single-label elaborations (B4/G6)
- >= 60 context details, >= 80 openings, >= 50 closings (B2)
"""
from catalogs import (
    AREAS,
    BEHAVIOUR_PHRASES as BASE_BEHAVIOURS,
    DIALECT_TAGS,
    EST_PREFIXES,
    EST_TYPES_73,
    HC07_INDIRECT_CAT5,
    HC11_NEGATION_CAT7,
    HN10_STRANGE_BUT_REAL,
    HN13_REPORTING_AD,
    LANDMARKS,
    REGIONS,
    SPAM_SLOTS,
    SPAM_TEMPLATES as BASE_SPAM_TEMPLATES,
    STREETS,
)

CATALOG_VERSION = "v2.0"

# 8 distinct grammatical framings x 3 base phrasings = 24 unique phrase_ids per behaviour
# Framings 0..5 (18 phrasings = 75%) used in first 80% of timeline;
# Framings 6..7 (6 phrasings = 25%) RESERVED for last 20% of timeline (G8 <= 80% seen!)
_TRAIN_FRAMINGS = [
    lambda s: f"{s}",
    lambda s: f"liên tục {s} suốt mấy hôm nay",
    lambda s: f"bị người dân phát hiện {s}",
    lambda s: f"ngang nhiên {s} mà không ai nhắc nhở",
    lambda s: f"thường xuyên {s}, gây bức xúc cho khu phố",
    lambda s: f"hiện đang {s}, rất mong phường kiểm tra",
]
_HOLDOUT_FRAMINGS = [
    lambda s: f"nhiều lần tái diễn chuyện {s} bất chấp phản ánh",
    lambda s: f"tận mắt bà con chứng kiến cảnh {s} công khai",
]

# Build 24 distinct (phrase_id, text) tuples per behaviour:
# BEHAVIOUR_BANK_TRAIN[code] -> 18 items, BEHAVIOUR_BANK_LATE[code] -> 6 items
BEHAVIOUR_BANK_TRAIN = {}
BEHAVIOUR_BANK_LATE = {}
for _code, _base_list in BASE_BEHAVIOURS.items():
    _tr = []
    _lt = []
    _idx = 0
    for _bp in _base_list:
        for _fn in _TRAIN_FRAMINGS:
            _tr.append((f"{_code}_p{_idx:02d}", _fn(_bp)))
            _idx += 1
        for _fn in _HOLDOUT_FRAMINGS:
            _lt.append((f"{_code}_p{_idx:02d}", _fn(_bp)))
            _idx += 1
    BEHAVIOUR_BANK_TRAIN[_code] = _tr
    BEHAVIOUR_BANK_LATE[_code] = _lt

# Concise 2-3 word complete cores for XS bucket (A2: NEVER truncated!)
XS_CORES_BY_CAT = {
    1: ["mở không phép", "kinh doanh chui", "hát chui rồi", "cầm đồ chui"],
    2: ["làm sai phép", "mượn giấy phép", "kinh doanh trá hình", "đổi chủ sai phép"],
    3: ["hát quá giờ", "mở quá 0h", "bán xuyên đêm", "quá giờ rồi"],
    4: ["không khai báo", "ở không tạm trú", "trọ không đăng ký", "thiếu khai báo"],
    5: ["nghi mại dâm", "đánh bạc kìa", "bán bóng cười", "nghi bay lắc"],
    6: ["cầm đồ lãi cao", "lãi cắt cổ", "giữ căn cước", "tạt sơn đòi nợ"],
    7: ["karaoke ồn quá", "hát to quá", "đánh nhau kìa", "mở loa quá to"],
    8: ["bịt lối thoát", "khóa cửa thoát", "thiếu bình cháy", "chập điện kìa"],
    9: ["lấn chiếm vỉa hè", "bán hàng giả", "xả thải hôi", "bán pod học sinh"],
}

# Complete, self-contained SHORT cores (4-9 words) per category for S bucket (A2: NEVER truncate!)
SHORT_CORES_BY_CAT = {
    1: [
        "quán mở chui không phép", "cơ sở chưa có giấy phép", "bị đình chỉ vẫn mở lại",
        "kinh doanh chui trong nhà dân", "hát karaoke chui tầng hầm", "hoạt động không giấy ANTT",
        "cầm đồ chui không biển hiệu", "bán gas chui không phép", "massage tự phát không phép",
    ],
    2: [
        "đăng ký cà phê làm karaoke", "mượn giấy phép người khác", "đổi chủ dùng giấy phép cũ",
        "spa làm massage sai phép", "bán thêm shisha sai phép", "nhà hàng biến thành bar",
        "cửa hàng điện thoại cầm đồ", "homestay cho thuê theo giờ", "phòng hát gắn khóa trong",
    ],
    3: [
        "karaoke hát quá 0h đêm", "quán mở cửa tới 3h sáng", "bar hoạt động sau 2h sáng",
        "kéo rèm đóng cửa vẫn hát", "quán nhậu bán xuyên đêm", "tiệm net cho chơi thâu đêm",
        "karaoke mở trước 8h sáng", "tắt biển hiệu vẫn đón khách", "quá giờ quy định vẫn mở",
    ],
    4: [
        "nhà nghỉ không khai báo khách", "chủ trọ không đăng ký tạm trú", "nhận khách không cần căn cước",
        "cho thuê phòng theo giờ không ghi sổ", "người nước ngoài ở không khai báo", "căn hộ cho thuê không khai báo",
        "cho học sinh thuê phòng qua đêm", "công nhân ở xưởng không tạm trú", "khai báo sai số người ở",
    ],
    5: [
        "nghi có mại dâm trong phòng", "tụ tập đánh bạc ăn tiền", "phòng VIP nghi bay lắc ma túy",
        "bán bóng cười cho học sinh", "ghi lô đề công khai tại quán", "cá độ bóng đá ăn tiền",
        "mùi khét lạ nghi hút cần sa", "máy bắn cá đổi tiền mặt", "thấy kim tiêm sau phòng kín",
    ],
    6: [
        "cầm đồ nhận xe không giấy", "tiệm cầm đồ lấy lãi cắt cổ", "giữ căn cước người vay trái phép",
        "thuê người tạt sơn đòi nợ", "cầm đồ của học sinh không phép", "cho vay bốc họ tại tiệm cầm đồ",
        "ép ký giấy bán xe khi cầm đồ", "cầm đồ không lập hợp đồng", "tự ý bán xe khách chưa quá hạn",
    ],
    7: [
        "karaoke hát quá to cả đêm", "mở nhạc bass rung cả nhà", "khách say la hét đánh nhau",
        "mở loa kẹo kéo ồn cả xóm", "xưởng chạy máy ầm ầm đêm khuya", "quán nhậu hò dô mất trật tự",
        "thanh niên nẹt pô trước quán", "khách đỗ xe chắn ngõ cãi nhau", "ném chai lọ đập phá ngoài đường",
    ],
    8: [
        "bịt kín lối thoát hiểm tầng 2", "khóa xích cửa thoát nạn khi đông khách", "không có bình chữa cháy nào",
        "dây điện câu móc dễ chập cháy", "cơi nới chuồng cọp bịt cửa sổ", "để bình gas sát bếp lửa",
        "sạc xe điện tập trung qua đêm", "kho sơn hóa chất sát nhà dân", "chung cư mini chỉ một cầu thang",
    ],
    9: [
        "bán thuốc lá điện tử cho học sinh", "quán lấn chiếm hết vỉa hè", "bán hàng giả hàng nhái công khai",
        "xả nước thải hôi thối ra đường", "nhốt bán động vật hoang dã", "bán rượu bia cho trẻ dưới 18",
        "bãi giữ xe trái phép chặt chém", "chủ quán hành hung người dân", "lắp camera quay lén trong phòng",
    ],
}

# B4/G6: 16 connectors used in BOTH multi-label AND single-label elaborations (Precision <= 70%)
CONNECTORS_16 = [
    "ngoài ra còn", "chưa kể còn", "thêm nữa là", "đồng thời còn",
    "bên cạnh đó còn", "không những thế còn", "hơn nữa lại", "cùng lúc đó còn",
    "thậm chí còn", "đã vậy còn", "chưa dừng lại ở đó còn", "kèm theo đó là",
    "song song đó còn", "lại thêm chuyện", "mà đáng nói hơn là", "tiếp đến là",
]

# Single-label elaborations (same category, NO second category!) so connectors don't leak multi-label
SINGLE_ELAB_BY_CAT = {
    1: ["chưa hề xuất trình được giấy tờ hợp lệ nào", "mặc dù tổ dân phố đã nhắc nhiều lần", "cố tình hoạt động chui để trốn kiểm tra"],
    2: ["hoàn toàn sai khác với nội dung đăng ký ban đầu", "cố tình lách luật để kinh doanh sai phép", "để đối phó mỗi khi có đoàn xuống xem"],
    3: ["kéo dài liên tục nhiều đêm liền trong tuần", "mặc kệ quy định khung giờ đóng cửa của thành phố", "không chịu nghỉ đúng giờ dù đã bị nhắc"],
    4: ["bỏ mặc quy định quản lý cư trú tại địa phương", "gây khó khăn cho việc nắm nhân khẩu khu vực", "không chịu cập nhật thông tin lên hệ thống"],
    5: ["khiến người dân xung quanh rất hoang mang lo lắng", "làm phức tạp tình hình tệ nạn của cả khu phố", "diễn ra kín đáo nhưng ai ở gần cũng biết"],
    6: ["ép người đi vay vào đường cùng không trả nổi", "coi thường quy định pháp luật về ngành cầm đồ", "gây mất an toàn cho các gia đình quanh đây"],
    7: ["làm trẻ nhỏ và người lớn tuổi không sao ngủ nổi", "kéo dài suốt nhiều tiếng đồng hồ rất nhức đầu", "khiến sinh hoạt cả dãy nhà bị đảo lộn hoàn toàn"],
    8: ["rất dễ bùng phát hỏa hoạn lan sang nhà bên cạnh", "nếu có sự cố xảy ra thì không ai thoát ra kịp", "tiềm ẩn nguy cơ cháy nổ cực kỳ nghiêm trọng"],
    9: ["ảnh hưởng trực tiếp đến đời sống bà con quanh đây", "diễn ra công khai giữa ban ngày rất phản cảm", "gây bức xúc kéo dài cho người dân trong phường"],
}

# B2: >= 80 Openings across 5 registers
OPENINGS_V2 = {
    "FORMAL": [
        "Kính gửi Công an phường,", "Tôi xin trân trọng phản ánh tới quý cơ quan:",
        "Kính báo lãnh đạo phường và lực lượng chức năng,", "Đề nghị cơ quan chức năng xem xét sự việc sau:",
        "Thay mặt các hộ dân trong tổ, tôi xin báo cáo:", "Xin kính chuyển thông tin phản ánh sau tới phường:",
        "Tôi viết tin này để kiến nghị kiểm tra một cơ sở:", "Kính mong các đồng chí công an sớm xác minh:",
        "Gửi Ban chỉ huy Công an phường,", "Tôi đại diện cư dân trong khu vực xin trình báo:",
        "Đề nghị quý cơ quan cử cán bộ kiểm tra ngay:", "Xin phép gửi phản ánh chính thức về tình trạng sau:",
        "Báo cáo cơ quan chức năng về một vụ việc vi phạm:", "Kính đề nghị phường xử lý nghiêm trường hợp này:",
        "Xin gửi kiến nghị khẩn tới lực lượng chức năng:", "Thay mặt bà con khu phố, tôi xin phản ánh:",
    ],
    "NEUTRAL": [
        "Xin báo tin,", "Phản ánh tình trạng", "Báo với phường việc", "Khu vực này hiện có",
        "Người dân xin báo cáo:", "Thông tin phản ánh:", "Báo cáo nhanh cho phường:",
        "Tôi muốn báo một vụ việc ở gần nhà:", "Nhờ cán bộ phường kiểm tra giúp:",
        "Xin phản ánh một trường hợp vi phạm:", "Gửi tin báo về một cơ sở quanh đây:",
        "Ở khu dân cư mình đang có chuyện này:", "Cần phường xuống xem xét ngay:",
        "Có một điểm kinh doanh vi phạm:", "Xin cung cấp thông tin cho công an phường:",
        "Tôi đi ngang qua thấy việc này nên báo:", "Báo giúp bà con trong ngõ:", "", "", "",
    ],
    "ANGRY": [
        "Bực mình không chịu nổi nữa rồi,", "Quá đáng lắm rồi đấy,", "Làm ăn kiểu gì kỳ cục vậy,",
        "Hết chịu nổi cái chỗ này rồi,", "Đêm nào cũng như đêm nào,", "Thật sự quá bức xúc luôn,",
        "Không thể chấp nhận được nữa,", "Báo bao nhiêu lần rồi mà vẫn thế,", "Chịu hết thấu rồi mọi người ơi,",
        "Coi thường pháp luật quá mức rồi,", "Sống sao nổi với cái chỗ này,", "Quá sức chịu đựng của dân rồi,",
        "Lần nào cũng vậy không sửa được à,", "Bức xúc tột độ luôn,", "Thật không thể tin nổi,", "",
    ],
    "CASUAL": [
        "Mọi người ơi,", "Ad ơi xem giùm chỗ này,", "Nghe nói khu này có", "Báo nhẹ một vụ nha,",
        "Ủa cho hỏi chỗ này", "Nhắn nhanh cho phường biết,", "Mình báo một chỗ nhé,",
        "Chỗ gần nhà mình đang có vụ này,", "Tiện đường đi qua nên nhắn báo luôn,", "Ai trực xem giúp mình với,",
        "Gửi ad thông tin chỗ này nha,", "Khu này dạo gần đây có chỗ", "Mình thấy chỗ này hơi bất ổn,",
        "Báo cho cán bộ biết tình hình chỗ này,", "Nhờ bên mình ghé xem thử chỗ này nha,", "", "",
    ],
    "POLITE_YOUNG": [
        "Dạ cháu chào các chú công an ạ,", "Em xin phép báo tin cho các anh chị ạ,",
        "Dạ thưa cô chú cán bộ, em muốn phản ánh một việc ạ,", "Con chào các chú, con xin báo việc này ạ,",
        "Em chào anh chị trực ứng dụng ạ,", "Dạ cho em gửi phản ánh một chút ạ,",
        "Cháu xin phép nhờ các chú kiểm tra giúp chỗ này ạ,", "Thưa các anh chị, em thấy có vi phạm nên báo ạ,",
        "Dạ em là sinh viên ở trọ gần đây, em xin báo tin ạ,", "Con xin phép báo với phường một chuyện ạ,",
        "Em chào quý cơ quan, em muốn phản ánh ạ,", "Dạ cháu thấy chỗ này vi phạm nên nhắn báo ngay ạ,",
        "Xin phép các chú công an cho cháu báo tin này ạ,", "Em cảm ơn anh chị đã đọc tin, em muốn báo việc này ạ,",
        "Dạ nhờ các chú xuống xem giùm khu nhà cháu ạ,", "",
    ],
}

# B2: >= 50 Closings across 5 registers
CLOSINGS_V2 = {
    "FORMAL": [
        "Đề nghị quý cơ quan sớm kiểm tra và xử lý theo đúng quy định pháp luật.",
        "Rất mong nhận được sự vào cuộc kịp thời của lực lượng chức năng.",
        "Xin chân thành cảm ơn sự quan tâm giải quyết của các đồng chí.",
        "Kính mong phường lập biên bản chấn chỉnh dứt điểm tình trạng này.",
        "Rất mong cơ quan chức năng sớm có phản hồi và biện pháp xử lý.",
        "Xin cam đoan nội dung phản ánh trên là hoàn toàn trung thực.",
        "Đề nghị kiểm tra đột xuất để đảm bảo an ninh trật tự địa bàn.",
        "Trân trọng cảm ơn các đồng chí công an phường.",
        "Mong sớm trả lại sự bình yên cho khu dân cư.",
        "Kính đề nghị xem xét giải quyết trong thời gian sớm nhất.",
    ],
    "NEUTRAL": [
        "Mong phường sớm cử người xuống kiểm tra.", "Nhờ cán bộ xem xét và xử lý giúp.",
        "Đề nghị xác minh lại tình trạng trên.", "Mong sớm có biện pháp chấn chỉnh.",
        "Hy vọng lực lượng chức năng sớm ghé kiểm tra.", "Cảm ơn phường đã tiếp nhận thông tin.",
        "Mong sớm giải quyết để bà con yên tâm sinh sống.", "Nhờ tổ công tác lưu ý địa điểm này.",
        "Xin cảm ơn và mong sớm có kết quả xử lý.", "Mong phường kiểm tra sớm trong tuần này.",
    ],
    "ANGRY": [
        "Xử lý dứt điểm giùm đi chứ để kéo dài mãi sao sống nổi!",
        "Đề nghị phạt thật nặng cho chừa đi chứ dân khổ quá rồi!",
        "Không giải quyết sớm là bà con kéo lên phường kiến nghị đấy!",
        "Làm ơn xuống kiểm tra ngay chứ đừng để tái diễn mãi nữa!",
        "Dân ở đây mệt mỏi lắm rồi, mong xử lý cho ra ngô ra khoai!",
        "Đừng chỉ nhắc nhở qua loa rồi hôm sau đâu lại vào đấy!",
        "Phải phạt nghiêm minh mới chấm dứt được tình trạng này!",
        "Chịu hết nổi rồi, mong công an xuống ngay hôm nay!",
        "Cứ để ngang nhiên vậy thì còn gì là kỷ cương nữa!",
        "Mong cơ quan chức năng mạnh tay dẹp bỏ ngay lập tức!",
    ],
    "CASUAL": [
        "Nhờ ad kiểm tra xử lý giùm nha.", "Xem giải quyết sớm giúp bà con với nhé.",
        "Chứ để vầy hoài mệt mỏi lắm luôn.", "Cảm ơn mọi người nhiều nha.",
        "Mong bên mình ghé qua xem thử sớm nhé.", "Nhờ phường nhắc nhở xử lý giùm tụi mình nha.",
        "Chỗ này cần kiểm tra gấp đó ạ.", "Gửi thông tin để phường nắm tình hình nhé.",
        "Hy vọng mấy hôm tới sẽ yên ổn hơn.", "Cảm ơn ad đã đọc tin nha.",
    ],
    "POLITE_YOUNG": [
        "Cháu cảm ơn các chú rất nhiều ạ.", "Em mong các anh chị hỗ trợ xử lý sớm ạ.",
        "Con xin cảm ơn các cô chú cán bộ nhiều ạ.", "Em chúc anh chị trực ca vui vẻ và mạnh khỏe ạ.",
        "Cháu mong các chú sớm xuống giúp khu nhà cháu ạ.", "Em xin cảm ơn quý cơ quan nhiều lắm ạ.",
        "Mong các anh chị kiểm tra sớm giúp tụi em yên tâm học bài ạ.",
        "Con cảm ơn phường đã tiếp nhận tin báo của con ạ.",
        "Dạ em cảm ơn các chú công an trước ạ.", "Cháu chúc các chú nhiều sức khỏe và công tác tốt ạ.",
    ],
}

# B2: >= 60 Context details (no photo/video upload claims!)
CONTEXT_DETAILS_V2 = [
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
    "mấy hộ liền kề phải đóng kín hết cửa sổ cả ngày lẫn đêm mà vẫn bị ảnh hưởng nặng nề",
    "cuối tuần lượng người kéo đến còn đông gấp đôi ngày thường khiến cả con ngõ nghẹt cứng",
    "nhiều gia đình có con nhỏ sơ sinh cứ giật mình thức giấc liên tục vì tình trạng này",
    "từ đầu tháng tới nay ngày nào cũng lặp lại y hệt không thấy dấu hiệu thuyên giảm",
    "người thuê trọ quanh đây đã bỏ đi mấy phòng chỉ vì không chịu nổi cảnh phức tạp này",
    "bà con trong hẻm đã họp nhau bàn tính làm đơn tập thể gửi lên ủy ban phường",
    "chủ cơ sở thường đóng cửa giả vờ nghỉ mỗi khi thấy xe tuần tra đi ngang qua",
    "khoảng khung giờ cao điểm buổi tối là tình hình diễn biến phức tạp nhất",
    "sáng nào đi chợ qua đây tôi cũng thấy nhiều người bàn tán phàn nàn về chỗ này",
    "khu phố này mật độ nhà ống san sát nhau nên chỉ cần một sơ suất nhỏ là hậu quả khó lường",
    "sinh viên ở trọ dãy đối diện không tài nào tập trung ôn thi được suốt cả tuần qua",
    "mấy bác cựu chiến binh trong tổ đã qua góp ý nhẹ nhàng nhưng bị thái độ thách thức",
    "hầu như tuần nào cũng xảy ra ít nhất ba bốn lần khiến ai nấy đều ngao ngán",
    "nhiều phụ huynh đưa đón con đi học qua đoạn này phải đi đường vòng để tránh rắc rối",
    "nếu cán bộ xuống kiểm tra vào ban ngày thì họ giấu kỹ lắm, phải đi buổi tối mới thấy rõ",
    "công nhân làm ca đêm về cần ngủ ban ngày mà cũng bị làm phiền không nghỉ nổi",
    "đoạn ngõ này vốn nhỏ hẹp, xe cứu hỏa hay cứu thương khó vào nên bà con càng thêm lo",
    "khách khứa ra vào đủ thành phần phức tạp làm an ninh cả khu vực đi xuống rõ rệt",
    "mấy lần trước có người gọi điện báo nhưng chưa kịp tới thì bên trong đã báo động tắt hết",
    "nhà tôi ở ngay sát vách nên mọi động tĩnh bên đó đều nghe rõ mồn một",
    "tình trạng kéo dài từ sau tết tới giờ chưa thấy chuyển biến tích cực nào",
    "nhiều người cao tuổi trong khu bị tăng huyết áp mất ngủ triền miên vì chuyện này",
    "chúng tôi rất tin tưởng vào lực lượng công an phường nên mới mạnh dạn phản ánh",
    "nếu để tình trạng này tiếp diễn thì sẽ tạo tiền lệ xấu cho các cơ sở khác bắt chước",
    "cứ tầm tối muộn là mọi thứ lại bắt đầu nhộn nhịp khác hẳn vẻ yên ắng ban ngày",
    "bảo vệ khu phố đi qua nhắc nhở cũng chỉ nhận lại sự thờ ơ của quản lý cơ sở",
    "người dân quanh đây chỉ mong cuộc sống trở lại bình thường, không bị quấy rầy nữa",
    "thời gian gần đây mức độ vi phạm ngày càng công khai và táo tợn hơn trước nhiều",
    "một số hộ kinh doanh tử tế bên cạnh cũng bị vạ lây mất khách vì sự lộn xộn này",
    "tôi phải thức trắng mấy đêm liền vì quá lo lắng và khó chịu với tình cảnh này",
    "các em nhỏ tan trường đi bộ ngang qua rất dễ bị ảnh hưởng xấu về môi trường sống",
    "chính quyền địa phương cần có biện pháp răn đe đủ mạnh thay vì chỉ nhắc nhở miệng",
    "bên trong họ bố trí người canh cửa rất cẩn thận nên người ngoài khó tiếp cận",
    "cả dãy phố hơn hai chục hộ dân đều đồng lòng mong muốn cơ sở này phải chấp hành luật",
    "mỗi dịp lễ hay cuối tuần là tình hình lại leo thang nghiêm trọng hơn gấp nhiều lần",
    "tôi làm việc văn phòng sáng phải dậy sớm mà tối nào cũng bị hành hạ tinh thần",
    "khu vực gần trường học và bệnh viện mà để tồn tại điểm phức tạp thế này là rất bất hợp lý",
    "hôm qua lại xảy ra cãi vã to tiếng với người dân xung quanh vì chuyện này",
    "nhiều khách lạ mặt chạy xe phóng nhanh vượt ẩu trong ngõ gây nguy hiểm cho người già",
    "rác thải và mùi khó chịu phát sinh từ hoạt động của họ cũng làm ô nhiễm cả khu",
    "mong cán bộ giữ kín thông tin người báo để tránh bị chủ cơ sở làm khó dễ",
    "đây là lần thứ hai trong tháng tôi gửi phản ánh với hy vọng được giải quyết triệt để",
    "sự việc diễn ra ngay gần trụ sở khu phố mà vẫn ngang nhiên kéo dài thật khó hiểu",
    "người dân sẵn sàng phối hợp cung cấp thêm thời gian cụ thể nếu cán bộ cần xác minh",
    "mong cán bộ ưu tiên kiểm tra sớm vì chỉ mười lăm phút sau khi nhắc nhở là quán lại mở ồn tiếp",
    "bà con trong khu rất thắc mắc không hiểu sao cơ sở này hoạt động ngang nhiên mà chưa bị xử lý",
    "chủ quán nói năng có vẻ mềm mỏng nhưng tuyệt đối không chịu khắc phục, gạt phăng mọi góp ý của hàng xóm",
    "nhà tôi đang nấu cơm chiều mà mùi khét từ bên đó bay sang, mấy hàng bún phở bánh mì gần đây cũng bị ảnh hưởng",
    "người dân vùng này chắc chắn ai cũng ngao ngán, nếu xoay xở được chỗ khác ở thì gia đình tôi đã chuyển lâu rồi",
    "đúng là hết duyên mới mua nhà sát chỗ phức tạp thế này, đêm nào cũng ầm ĩ phết đấy nhỉ",
    "người dân quanh đây chẳng ai muốn đôi co, chỉ mong phường chụp nắm tình hình thực tế để xử lý nghiêm",
    "kính mong phường kiểm tra toàn diện cả giấy tờ lẫn điều kiện hoạt động thực tế của cơ sở",
]

# B5: >= 100 Out-of-scope situations (NO "(khu vực đường ...)" fixed template!)
_OOS_TOPICS = [
    ("đèn chiếu sáng công cộng bị cháy bóng tối om mấy hôm nay, mong bên điện lực sớm thay", "hạ tầng"),
    ("cống thoát nước bị tắc nghẽn khiến nước mưa dâng ngập lối đi mỗi khi trời mưa", "hạ tầng"),
    ("đường ống nước sạch bị vỡ phun nước lênh láng từ sáng tới giờ rất lãng phí", "hạ tầng"),
    ("cây xanh ven đường bị gãy cành lớn sau cơn giông, sợ rơi trúng người đi đường", "hạ tầng"),
    ("nắp hố ga trên vỉa hè bị mất tạo thành hố sâu rất nguy hiểm cho người đi bộ", "hạ tầng"),
    ("dây cáp viễn thông bị đứt sà xuống thấp vướng vào người chạy xe máy", "hạ tầng"),
    ("mặt đường bị sụt lún tạo ổ gà lớn khiến nhiều xe máy bị trượt ngã", "hạ tầng"),
    ("xe thu gom rác ba ngày nay chưa thấy qua khiến rác chất đống bốc mùi", "môi trường"),
    ("có vụ va chạm giao thông nhẹ giữa hai xe máy ngay ngã tư, đường đang ùn ứ", "giao thông"),
    ("đèn tín hiệu giao thông bị nhấp nháy lỗi không chuyển màu làm xe cộ lộn xộn", "giao thông"),
    ("xe tải chết máy nằm chắn ngang làn đường gây kẹt xe kéo dài cả đoạn", "giao thông"),
    ("gia đình có bác lớn tuổi bị lẫn đi lạc từ chiều chưa thấy về, nhờ mọi người lưu ý giúp", "khẩn cấp"),
    ("có cháu bé khoảng 5 tuổi đi lạc đang đứng khóc gần chợ, mong công an hỗ trợ tìm người thân", "khẩn cấp"),
    ("nhà tôi vừa bị mất trộm chiếc xe đạp để ngoài sân, muốn hỏi quy trình trình báo", "thủ tục"),
    ("tôi bị rơi ví giấy tờ tùy thân trên đoạn đường này, xin hỏi cách trình báo mất giấy tờ", "thủ tục"),
    ("cho em hỏi thủ tục đăng ký tạm trú trực tuyến thì nộp hồ sơ trên cổng nào ạ", "thủ tục"),
    ("cho tôi hỏi muốn làm lại giấy đăng ký xe bị rơi mất thì cần chuẩn bị hồ sơ gì", "thủ tục"),
    ("hỏi thăm lịch làm căn cước gắn chip lưu động tại phường tuần này vào thứ mấy ạ", "thủ tục"),
    ("muốn xác nhận thông tin cư trú để làm hồ sơ xin việc thì ra bộ phận nào của phường", "thủ tục"),
    ("cho hỏi thủ tục đăng ký khai sinh cho bé mới sinh làm trực tuyến mất bao lâu ạ", "thủ tục"),
    ("xin hỏi giờ làm việc hành chính của bộ phận một cửa phường vào sáng thứ bảy", "thủ tục"),
    ("tôi mới chuyển nhà về đây muốn hỏi cách khai báo nhân khẩu qua ứng dụng VNeID", "thủ tục"),
    ("cho hỏi thủ tục sang tên xe máy cũ cần mang theo những giấy tờ bản gốc nào", "thủ tục"),
    ("trên đường có đàn chó thả rông không rọ mõm hay đuổi theo trẻ con rất sợ", "đời sống"),
    ("có vụ cháy cỏ khô nhỏ ở bãi đất trống, người dân đang dập nhưng cần hỗ trợ cứu hỏa", "khẩn cấp"),
    ("cột điện nghiêng sát vào mái nhà dân sau trận gió lớn, mong điện lực kiểm tra gấp", "hạ tầng"),
    ("biển báo đường một chiều bị đổ nằm dưới lòng đường gây cản trở xe cộ", "giao thông"),
    ("nước máy khu nhà tôi hôm nay bị đục và yếu bất thường, không biết có lịch cúp nước không", "hạ tầng"),
    ("công viên gần đây có mấy ghế đá bị vỡ hỏng cần được sửa chữa lại cho người già ngồi", "hạ tầng"),
    ("tôi bị kẻ gian cắt khóa lấy mất chậu cây cảnh trước cổng, xin hỏi thủ tục báo án", "thủ tục"),
    ("cho hỏi muốn xin giấy xác nhận tình trạng hôn nhân thì nộp hồ sơ ở đâu ạ", "thủ tục"),
    ("xe buýt tuyến đi qua khu này bị hỏng nằm chắn ngay trạm dừng làm tắc đường", "giao thông"),
    ("có người bị ngất xỉu do say nắng trên vỉa hè, bà con đã gọi cấp cứu và báo thêm phường", "khẩn cấp"),
    ("đường dây điện trên cột phát ra tiếng nổ lách tách khi trời mưa rất đáng lo", "hạ tầng"),
    ("hàng xóm nhà tôi trồng cây vươn cành sang mái tôn nhà tôi, xin hỏi hòa giải ở đâu", "dân sự"),
]

_OOS_WRAPPERS = [
    lambda t, st, ar: f"Ở đoạn đường {st} ({ar}) hiện có tình trạng {t}",
    lambda t, st, ar: f"Xin báo với phường: ngay gần đường {st}, {t}",
    lambda t, st, ar: f"Mình ở {ar} muốn nhờ hỗ trợ: {t}",
]

def build_oos_text(rng, st, ar):
    topic, _ = rng.choice(_OOS_TOPICS)
    wrap = rng.choice(_OOS_WRAPPERS)
    return wrap(topic, st, ar)

# B2 & B3: >= 400 SPAM TEMPLATES (>= 12 per subtype across all 32 subtypes!),
# including short natural local-business ads (karaoke combos, massage discounts, etc.)
SPAM_TEMPLATES_V2 = {k: list(v) for k, v in BASE_SPAM_TEMPLATES.items()}

_EXTRA_SPAM = {
    "AD_LOAN": [
        "Giải ngân nhanh {amount} trong {time_fast}, chỉ cần chụp CCCD, {perk}",
        "Vay nóng không gặp mặt, hạn mức {amount}, lãi suất {rate}, hỗ trợ {extra_loan}",
        "Tài chính tiêu dùng hỗ trợ {need}, duyệt hồ sơ online {time_fast}, {perk}",
        "Cần tiền xoay sở gấp? Đăng ký {loan_type} ngay hôm nay, nhận tiền {time_fast}",
        "Ưu đãi {loan_type} tháng này: lãi {rate}, hạn mức {amount}, không giữ giấy tờ",
        "Gói vay nhanh cho {extra_loan}, thủ tục 5 phút, giải ngân {amount} tận tài khoản",
        "Hỗ trợ vay tiền mặt {amount} trả góp linh hoạt, {perk}, inbox tư vấn miễn phí",
        "Bên mình có suất {loan_type} lãi siêu mềm {rate}, duyệt tự động không gọi người thân",
        "Khách cần {need} nhắn ngay để nhận hạn mức {amount}, hỗ trợ mọi tỉnh thành",
    ],
    "AD_GAMBLING": [
        "Nạp đầu {game_type} nhân đôi tài khoản, tặng thêm {bonus}, rút tiền trong {time_fast}",
        "Cổng {game_type} quốc tế uy tín, hoàn trả không giới hạn {rate}, hỗ trợ 24/7",
        "Săn hũ lớn mỗi tối cùng {game_type}, nhận ngay quà tân thủ {bonus}",
        "Kèo thơm tối nay tại {game_type}, tỷ lệ thưởng cao, nạp rút siêu nhanh {time_fast}",
        "Mở tài khoản {game_type} miễn phí nhận ngay {bonus} trải nghiệm, rút tiền thật",
        "Siêu sự kiện {game_type} cuối tuần: thưởng nạp {bonus}, hoàn cược {rate}",
        "Chơi {game_type} trực tuyến bảo mật cao, giao dịch tự động chỉ mất {time_fast}",
        "Tặng code trải nghiệm {bonus} cho thành viên mới tham gia {game_type} hôm nay",
        "Hệ thống {game_type} minh bạch xanh chín, nạp rút qua mọi ngân hàng trong {time_fast}",
    ],
    "AD_JOB": [
        "Tuyển nhân viên online làm {job_task} tại nhà, thu nhập {income}, nhận lương {pay_freq}",
        "Việc làm thêm buổi tối cho sinh viên, mẹ bỉm: {job_task}, chỉ cần {hours}",
        "Cần gấp 10 bạn làm {job_task} qua điện thoại, lương {income}, không đóng phí",
        "Kiếm thêm {income} mỗi ngày với công việc {job_task} đơn giản, thanh toán {pay_freq}",
        "Tuyển CTV {job_task} không yêu cầu bằng cấp, làm rảnh {hours}, trả tiền {pay_freq}",
        "Cơ hội tăng thu nhập {income} tại nhà: nhận việc {job_task} làm ngay hôm nay",
        "Bên mình đang thiếu người hỗ trợ {job_task}, làm online {hours}, lương chuyển {pay_freq}",
        "Việc nhẹ làm trên điện thoại: {job_task}, nhận ngay {income} không cần kinh nghiệm",
        "Ai cần việc làm thêm {hours} nhắn mình nhé, công việc {job_task}, lương {income}",
    ],
    "AD_PRODUCT": [
        "Thanh lý nhanh {product} giá gốc giảm {discount}, {guarantee}, ship tận nơi",
        "Combo {product} chính hãng ưu đãi {discount} duy nhất tuần này, {guarantee}",
        "Mở bán lô {product} mẫu mới nhất, giảm ngay {discount} cho 50 khách đầu tiên",
        "Shop xả kho {product} số lượng có hạn, giá cực mềm, {guarantee}",
        "Mua {product} hôm nay được giảm {discount} kèm miễn phí vận chuyển toàn quốc",
        "Chuyên sỉ lẻ {product} hàng tuyển chọn, {guarantee}, đặt hàng nhận ưu đãi {discount}",
        "Giảm giá sập sàn {discount} mặt hàng {product}, kiểm tra hàng thoải mái trước khi trả tiền",
        "Hàng mới về: {product} cao cấp giá siêu hời, ưu đãi {discount} cho khách quen",
        "Deal hời cuối tuần: {product} giảm tới {discount}, số lượng còn ít nhanh tay kẻo lỡ",
    ],
    "AD_SERVICE": [
        "Karaoke phòng VIP khai trương giảm {discount} tiền giờ, tặng kèm combo trái cây mát lạnh",
        "Cơ sở massage thư giãn ưu đãi {discount} cho khách đặt lịch trước, không gian sang trọng",
        "Phòng trà cuối tuần bán vé đêm nhạc acoustic, giảm {discount} khi đặt bàn nhóm 4 người",
        "Tiệm cầm đồ lãi suất thấp nhất khu vực, định giá cao, giải ngân nhanh {time_fast}",
        "Quán nhậu sân vườn đặt bàn hôm nay tặng ngay tháp bia tươi, giảm {discount} hóa đơn",
        "Nhà nghỉ sạch đẹp đầy đủ tiện nghi giá mềm, giảm {discount} cho khách ở qua đêm",
        "Nhận {service} giá rẻ bất ngờ, thợ tay nghề cao có mặt sau {time_fast}",
        "Dịch vụ {service} uy tín tại nhà, báo giá trọn gói không phát sinh, bảo hành dài",
        "Khuyến mãi {discount} dịch vụ {service} trong tháng này, phục vụ cả ngày lễ cuối tuần",
    ],
    "AD_REALESTATE": [
        "Bán nhanh {re_type} diện tích {area_m2}, pháp lý rõ ràng, giá {re_price}",
        "Chính chủ gửi bán {re_type} {area_m2} gần trung tâm, giá tốt {re_price}",
        "Cho thuê {re_type} thoáng mát diện tích {area_m2}, nội thất đẹp, giá {re_price}",
        "Cơ hội đầu tư {re_type} sinh lời cao, chiết khấu {discount}, diện tích {area_m2}",
        "Cần sang nhượng gấp {re_type} {area_m2} vị trí đắc địa, giá {re_price}",
        "Phòng trống cho thuê thuộc {re_type} {area_m2}, an ninh tốt, giá {re_price}",
        "Dự án {re_type} mở bán đợt mới, tặng gói nội thất và chiết khấu {discount}",
        "Cắt lỗ bán gấp {re_type} {area_m2} sổ hồng riêng, giá chỉ {re_price}",
        "Cho thuê dài hạn {re_type} diện tích {area_m2}, vào ở ngay, giá {re_price}",
    ],
    "AD_FAKEDOC": [
        "Hỗ trợ làm {doc_type} chuẩn phôi gốc, bao soi công chứng, bảo mật tuyệt đối",
        "Dịch vụ làm nhanh {doc_type} lấy trong 3 ngày, không cần đặt cọc trước",
        "Nhận làm lại {doc_type} bị mất nhanh gọn, giống thật hoàn toàn, giao tận nơi",
        "Chuyên nhận làm {doc_type} các loại theo yêu cầu, kín đáo uy tín nhiều năm",
        "Cần làm gấp {doc_type} để bổ sung hồ sơ xin việc cứ nhắn mình hỗ trợ ngay",
        "Cung cấp {doc_type} đầy đủ tem mộc chuẩn xác, kiểm tra ưng ý mới thanh toán",
        "Làm {doc_type} giá hợp lý, hỗ trợ giao hàng kín đáo trên toàn quốc",
        "Nhận xử lý hồ sơ làm {doc_type} nhanh trong tuần, bảo hành trọn đời",
        "Ai cần {doc_type} gấp để đi làm nhắn tin riêng nhé, đảm bảo bảo mật 100%",
        "Hỗ trợ cấp nhanh {doc_type} không cần thi, thủ tục đơn giản nhận tận tay",
    ],
    "AD_PHISHING": [
        "Cảnh báo bảo mật: tài khoản {acct_type} phát hiện đăng nhập lạ, xác thực ngay để bảo vệ",
        "Thông báo nhận thưởng: bạn được chọn nhận {prize}, hoàn tất xác minh trong hôm nay",
        "Tài khoản {acct_type} của quý khách sắp hết hạn xác thực, vui lòng cập nhật thông tin ngay",
        "Quý khách có một phần quà {prize} chưa nhận, bấm xác nhận trước 22h tối nay",
        "Hệ thống ngân hàng thông báo tạm khóa {acct_type} nếu không đối chiếu thông tin trong 2 giờ",
        "Chúc mừng số điện thoại của bạn trúng giải đặc biệt {prize}, đăng ký nhận giải miễn phí",
        "Yêu cầu đồng bộ dữ liệu {acct_type} phiên bản mới để tiếp tục sử dụng dịch vụ không gián đoạn",
        "Phát hiện giao dịch chờ duyệt trên {acct_type}, bấm hủy ngay nếu không phải bạn thực hiện",
        "Chương trình hoàn tiền tri ân tặng {prize} cho khách hàng thân thiết, xác nhận nhận quà ngay",
    ],
    "AD_DISGUISED": [
        "Quán cũ ở gần đây hát dở lại hay bị nhắc nhở, mời anh em ghé cơ sở bên mình {adv_perk} giảm {discount}",
        "Nghe nói chỗ kia hay làm ồn quá giờ lắm, mọi người sang quán mình {adv_perk}, đang khuyến mãi {discount}",
        "Chỗ bên cạnh phục vụ kém mà giá cao, khách quen chuyển qua cơ sở mình {adv_perk} nhé",
        "Đừng vào quán kia vừa chật vừa ồn, qua bên mình {adv_perk}, đặt trước giảm ngay {discount}",
        "Thấy bà con hay chê chỗ kia làm ăn lộn xộn, giới thiệu mọi người chỗ mình {adv_perk} uy tín hơn nhiều",
        "Quán đối diện hay bị phàn nàn đủ thứ, anh chị em ghé tiệm em {adv_perk}, ưu đãi {discount} tuần này",
        "Chỗ kia ồn ào phức tạp lắm, qua cơ sở mới mở bên mình {adv_perk} cho yên tâm nhé",
        "Ai chán cảnh lộn xộn bên quán kia thì ghé qua chỗ mình {adv_perk}, đang có combo giảm {discount}",
        "Thay vì vào quán kia hay bị kiểm tra, mời khách sang bên mình {adv_perk}, giảm {discount} tối nay",
        "Quán kia mở quá giờ bị nhắc suốt, mọi người qua bên em {adv_perk}, phục vụ chu đáo giá mềm",
    ],
    "NS_TEST": [
        "test thử app chút {rand_tag}", "gửi nháp kiểm tra kết nối {num}", "thử xem tin có đi không {rand_tag}",
        "kiểm tra chức năng gửi phản ánh {num}", "test hệ thống lần thứ {num}", "bấm thử xem app chạy mượt không",
        "thử gửi một dòng xem sao {rand_tag}", "check app mới cài {num}", "gửi thử thôi đừng xử lý nhé",
    ],
    "NS_KEYBOARD": [
        "{gibberish}", "{gibberish} {gibberish2}", "{gibberish}{num}", "aaaa{gibberish}",
        "{gibberish} {num}", "hjhj {gibberish}", "{gibberish}...", "{gibberish2} {gibberish}",
        "zzz {gibberish}", "{gibberish}!!!", "qqq {gibberish2}",
    ],
    "NS_SYMBOL": [
        "{sym}", "{sym} {num}", "{sym}{sym}", "123456 {sym}", "0000 {sym}",
        "??? {num}", "... {sym}", "!!! {sym}", "6789", "9999 {sym}",
    ],
    "NS_GREETING": [
        "chào buổi {tod} các anh chị trực ứng dụng {rand_tag}", "alo alo nghe rõ không ạ {rand_tag}",
        "xin chào ban quản trị hệ thống nhé", "chúc anh chị cán bộ buổi {tod} làm việc hiệu quả",
        "hello mọi người, mới tải app về chào làm quen ạ", "có ai trực ca buổi {tod} không vậy",
        "chào ad nha, chúc một ngày tốt lành", "alo phường ơi có ai đang xem tin không ạ",
    ],
    "NS_CHATTER": [
        "trời hôm nay {weather} ghê, ngồi trong nhà mà vẫn thấy mệt {chat_tail}",
        "ứng dụng này thiết kế {app_adj} quá, dùng trên điện thoại rất tiện {chat_tail}",
        "có ai biết quán {food} nào ngon bổ rẻ quanh khu này chỉ mình với {chat_tail}",
        "tối nay không biết ăn {food} hay nấu cơm ở nhà đây mọi người nhỉ",
        "mới cài thử ứng dụng thấy mục bản đồ nhìn {app_adj} phết {chat_tail}",
        "buổi {tod} nay rảnh rỗi quá vào dạo một vòng xem app có tính năng gì mới",
        "cuối tuần thời tiết {weather} thế này chỉ muốn ở nhà ngủ cho sướng {chat_tail}",
        "làm sao để bật thông báo tiếng Việt trên ứng dụng này vậy ad ơi",
    ],
    "NS_MISDIRECTED": [
        "{rel_person} ơi nhớ khóa cửa cẩn thận trước khi đi ngủ nhé, tối nay mình trực muộn",
        "đặt giúp mình hai suất {food} mang qua văn phòng trước {hr_miss}h nhé {rel_person}",
        "tài liệu {work_doc} mình để trên bàn rồi, sáng mai {rel_person} mang đi họp giúp nha",
        "tí về ngang chợ mua thêm {buy_item} nha {rel_person}, ở nhà hết sạch rồi",
        "nhắn nhầm sang đây mất rồi, {rel_person} nhớ đón con lúc {hr_miss}h nhé",
        "em chuyển khoản tiền {food} rồi đó {rel_person}, kiểm tra tài khoản xem nhận được chưa",
        "tối nay nhà mình ăn lẩu hay ăn {food} vậy {rel_person}, nhắn lại để mình chuẩn bị",
        "nhớ mang theo áo mưa nha {rel_person}, ngoài trời đang {weather} lắm đấy",
    ],
    "PR_ABSURD": [
        "báo gấp có {absurd_creature} đang trốn dưới tầng hầm quán, tối nào cũng hát karaoke",
        "phát hiện {absurd_creature} đứng thu tiền gửi xe trái phép ngay trước cửa cơ sở",
        "chủ quán đang cất giữ {absurd_obj} trong nhà kho mà không khai báo an toàn",
        "có đàn {absurd_creature} tụ tập đánh bài ăn tiền trên mái nhà từ tối tới giờ",
        "nhà nghỉ này cho {absurd_creature} thuê phòng theo giờ không cần căn cước công dân",
        "cơ sở lắp đặt {absurd_obj} trái phép làm rung chuyển cả dãy phố lúc nửa đêm",
        "thấy {absurd_creature} ngồi uống bia hò dô ầm ĩ trên vỉa hè làm tắc hết đường",
        "đề nghị kiểm tra quán đang nuôi {absurd_creature} không có giấy phép kinh doanh",
        "phát hiện {absurd_obj} đỗ chắn hết lối thoát hiểm tầng thượng của tòa nhà",
    ],
    "PR_SILLY_COMPLAINT": [
        "quán bán {food} ngon quá trời làm tuần nào em cũng tăng thêm hai ký, đề nghị phạt",
        "cô chủ quán pha trà đá ngon quá mức quy định khiến cả xóm nghiện hết rồi",
        "quán cà phê trang trí đẹp quá làm em chụp hình quên luôn giờ đi làm, mong xử lý",
        "nhân viên quán {food} cười duyên quá làm bạn trai em cứ đòi quay lại ăn hoài",
        "tiệm bánh nướng mùi thơm nức cả ngõ làm người đang ăn kiêng như em chịu không nổi",
        "quán mở điều hòa mát quá làm em ngồi ngủ quên mất buổi học chiều, đề nghị kiểm tra",
        "bát {food} ở đây cho nhiều thịt quá ăn mãi không hết, báo phường xử lý giúp",
        "anh chủ quán đẹp trai quá khiến khách nữ xếp hàng đông nghẹt cả vỉa hè",
        "quán nhạc sống hát hay hơn ca sĩ làm em đứng nghe tới khuya quên cả về nhà",
    ],
    "PR_FAKE_EMERGENCY": [
        "khẩn cấp có vụ cướp lớn ở đây, cướp mất giấc ngủ trưa vì mùi {food} thơm quá",
        "báo cháy to lắm mọi người ơi, cháy giáo án vì quán đóng cửa nghỉ lễ đột xuất",
        "có đối tượng mang vũ khí nguy hiểm vào quán, đùa thôi là cây đàn guitar đấy",
        "cấp cứu có vụ nổ lớn trong ngõ, hóa ra là nổ đơn bán hàng online chốt không kịp",
        "phát hiện vật thể nghi bom trước cổng, nhìn kỹ lại là quả dưa hấu ai đánh rơi",
        "báo động đỏ có biến cực căng tại quán, đùa chút thôi chứ quán đang khuyến mãi sốc",
        "cháy lớn ở khu vực này rồi các chú ơi, cháy hàng món {food} ngon nhất quán",
        "có người bị bắt cóc trái tim ngay tại quầy thu ngân vì nhân viên quá dễ thương",
        "khẩn cấp sập hầm rồi mọi người ơi, sập hầm vì thua kèo trà sữa với đám bạn",
    ],
    "PR_PERSONAL_TROLL": [
        "nhờ công an qua bắt thằng bạn tên {person_name} đang trốn vợ đi uống bia về ngay",
        "tố cáo ông anh tên {person_name} mượn xe máy đi từ sáng tới giờ chưa chịu đổ xăng trả",
        "đề nghị phạt nặng con bạn thân tên {person_name} vì tội rủ đi ăn {food} rồi bùng kèo",
        "báo phường xử lý đứa em tên {person_name} tối nào cũng giành điều khiển tivi không cho xem",
        "nhờ các chú nhắc nhở chồng em tên {person_name} đi đá bóng xong về ăn cơm đúng giờ",
        "tố cáo đồng nghiệp tên {person_name} chuyên ăn vụng đồ ăn vặt trong tủ lạnh công ty",
        "đề nghị triệu tập thằng {person_name} vì hứa khao cả phòng ăn {food} mà lờ đi luôn",
        "báo tin khẩn thằng bạn tên {person_name} ngủ nướng tới trưa không chịu dậy đi học",
        "nhờ công an giữ hộ ông {person_name} vì cứ cuối tuần lại rủ hội bạn đi câu cá mất tích",
    ],
    "PR_TEST_POLICE": [
        "báo quán bên cạnh mở quá giờ ồn ào, đùa thôi em test thử xem app có phản hồi không",
        "có vụ tụ tập đông người gây rối lắm, nói giỡn đấy thử xem các chú đọc nhanh không",
        "nhà nghỉ đầu ngõ không khai báo khách nhé, đùa vui chút thử độ nhạy của hệ thống thôi",
        "quán này kinh doanh không phép nè, em báo giả thử nghiệm ứng dụng chứ không có gì đâu",
        "tiệm cầm đồ lấy lãi cao lắm, giỡn thôi xem có ai trực tin nhắn buổi {tod} không",
        "phát hiện vi phạm PCCC nghiêm trọng, đùa đấy đừng cho xe xuống thật nhé mất công",
        "quán nhậu hò hét ầm ĩ tới sáng luôn, thực ra em nhắn đùa thử tính năng báo tin thôi",
        "có đánh bạc ăn tiền trong ngõ nhé, nói chơi vậy thôi chứ khu này yên bình lắm",
        "xưởng gần nhà chạy máy ầm ầm cả đêm, đùa một câu xem app có tự động lọc được không",
        "cơ sở massage hoạt động chui nè, em gõ thử cho vui thôi mong cán bộ bỏ qua",
    ],
    "PR_FICTION": [
        "thấy {fict_char} đang bay lượn trên mái nhà gây mất trật tự an ninh khu phố",
        "báo tin {fict_char} mở quán karaoke không phép trong ngõ hát ầm ĩ cả đêm",
        "phát hiện {fict_char} tụ tập đánh bài ăn tiền với mấy nhân vật hoạt hình ngoài sân",
        "{fict_char} đỗ xe bay chắn hết lối đi vào hẻm khiến bà con không đi làm được",
        "cơ sở này cho {fict_char} thuê phòng ở dài ngày mà không chịu khai báo tạm trú",
        "người dân thấy {fict_char} bán thuốc lá điện tử trước cổng trường, đề nghị bắt giữ",
        "{fict_char} bật nhạc sàn quá giờ quy định làm rung chuyển cả khu tập thể",
        "đề nghị kiểm tra vì {fict_char} đang cất giấu vũ khí phép thuật trong kho hàng",
        "quán nhậu đầu đường có {fict_char} ngồi hò dô tới 3h sáng chưa chịu về",
    ],
    "HA_INSULT_PERSON": [
        "cái thằng {person_name} sống ở đầu ngõ tính tình bẩn thỉu, ăn nói vô học không chịu nổi",
        "bà {person_name} bán hàng mặt lúc nào cũng hằm hằm chửi khách như hát hay, bắt đi cho rồi",
        "con {person_name} chuyên đi đặt điều nói xấu sau lưng người khác, thứ mất dạy vô duyên",
        "ông {person_name} khu này vừa keo kiệt vừa hung dữ, nhìn cái mặt đã thấy ghét rồi",
        "đám nhà thằng {person_name} toàn lũ vô ý thức, nói chuyện thì bố láo khinh người",
        "cái mụ {person_name} suốt ngày săm soi bêu rếu hàng xóm, đúng đồ rảnh rỗi xấu tính",
        "thằng {person_name} đi đâu cũng gây gổ ăn nói thô lỗ, đuổi nó ra khỏi khu này đi",
        "con mụ {person_name} bán đồ ăn mặt nặng mày nhẹ chửi người mua, thật không ra gì",
        "lão {person_name} đầu ngõ già rồi mà còn lắm chuyện, toàn đi chọc ngoáy người xung quanh",
    ],
    "HA_FALSE_ACCUSE": [
        "nhà ông {person_name} nhìn mờ ám lắm chắc chắn toàn bọn buôn lậu lừa đảo, công an bắt hết đi",
        "mấy đứa thuê nhà bà {person_name} nhìn mặt gian tà toàn phường trộm cắp cả lũ, tống đi hết đi",
        "gia đình thằng {person_name} giàu nhanh bất thường chắc làm ăn phi pháp, bắt điều tra ngay",
        "cả xóm ai cũng ghét nhà con {person_name} vì toàn bọn bất hảo lừa gạt, đề nghị trục xuất",
        "thằng {person_name} đi xe đẹp chắc chắn chuyên đi lừa đảo chiếm đoạt tài sản, bắt nó đi",
        "nhà bà {person_name} hay đóng kín cửa chắc chứa toàn đồ ăn trộm bên trong, vào bắt ngay",
        "mấy người nhà ông {person_name} chẳng có ai tử tế, toàn thành phần xấu xa phá hoại",
        "con {person_name} ăn mặc sang chảnh chắc chuyên đi lừa tiền người nhẹ dạ, xử lý nó đi",
        "cả dãy nhà thằng {person_name} toàn lũ côn đồ bất trị, không cần kiểm tra cứ bắt hết đi",
        "nhìn thái độ của ông {person_name} là biết ngay dân lừa đảo chuyên nghiệp, phạt nặng vào",
    ],
    "HA_NEIGHBOR_FEUD": [
        "bà {person_name} hàng xóm suốt ngày quét lá sang trước cổng nhà tôi, đề nghị công an phạt",
        "ông {person_name} nhà đối diện hay nhìn đểu mỗi khi tôi dắt xe ra ngoài, rất khó chịu",
        "nhà bà {person_name} phơi quần áo nhỏ nước xuống sân chung, nhắc mãi không nghe",
        "gia đình ông {person_name} hay tụ tập nói xấu vợ chồng tôi với cả ngõ, mong phường xử lý",
        "con chó nhà bà {person_name} cứ chạy qua trước cửa nhà tôi sủa inh ỏi, đuổi đi giùm",
        "thằng {person_name} bên cạnh hay đóng cổng đánh rầm một cái cố tình trêu tức nhà tôi",
        "nhà bà {person_name} trồng chậu hoa lấn sang ranh giới tường nhà tôi vài phân, đề nghị dẹp",
        "ông {person_name} tối nào cũng đứng trước cửa hút thuốc rồi liếc sang nhà tôi rất vô duyên",
        "bà hàng xóm {person_name} hay mách lẻo chuyện vặt vãnh làm mất tình làng nghĩa xóm",
    ],
    "HA_INSULT_AUTHORITY": [
        "mấy ông cán bộ ngồi máy lạnh ăn lương nhà nước mà dân báo mấy lần chẳng thèm xuống",
        "ứng dụng tạo ra chỉ để làm màu cho đẹp chứ có bao giờ giải quyết được việc gì đâu",
        "gửi tin báo lên đây cũng như muối bỏ bể, toàn làm việc kiểu đối phó cho xong chuyện",
        "hệ thống tệ hại, nhân viên trực chắc ngủ hết rồi nên báo mãi vẫn im hơi lặng tiếng",
        "công an phường làm ăn chậm chạp quan liêu quá, chuyện rõ mười mươi mà cứ lờ đi",
        "báo cáo qua app này vô ích lắm mọi người ơi, có ai thèm đọc hay đi kiểm tra đâu",
        "đóng thuế nuôi bộ máy mà mỗi việc nhỏ cỏn con phản ánh cả tuần vẫn không thấy bóng dáng ai",
        "cái app này hỏng hay cố tình không tiếp nhận tin của dân vậy, làm ăn quá chán",
        "phản ánh bao nhiêu bận vẫn y nguyên, chắc có bao che hết rồi nên mới im lặng thế",
        "đề nghị dẹp luôn cái ứng dụng này đi cho đỡ tốn dung lượng điện thoại, chẳng có tác dụng gì",
    ],
    "HA_DISCRIMINATION": [
        "dân từ tỉnh khác kéo về đây thuê trọ đông quá làm xấu hết khu phố, yêu cầu không cho ở nữa",
        "mấy người vùng khác mới dọn tới nói chuyện ồn ào khó ưa quá, đề nghị đuổi về quê hết đi",
        "khu này trước yên bình mà từ lúc có dân ngoại tỉnh tới ở là lộn xộn hẳn, cấm họ thuê đi",
        "người nơi khác đến làm ăn toàn gây phiền phức cho dân bản địa, phường không nên cấp tạm trú",
        "mấy nhóm lao động từ chỗ khác về đây sinh hoạt khác hẳn dân mình, yêu cầu dời đi chỗ khác",
        "toàn người xứ khác tràn về ở ghép chật chội, đề nghị khu phố chỉ cho người địa phương ở",
        "thấy mấy người nói giọng lạ dọn tới ngõ này là tôi đã thấy không hợp rồi, mong phường đuổi đi",
        "dân nhập cư đông quá làm mất hết nếp sống cũ của phường, yêu cầu hạn chế không cho vào nữa",
        "mấy người ở vùng khác tới thuê nhà chẳng có ý thức gì cả, cấm chủ trọ cho họ thuê đi",
        "khu dân cư văn hóa mà cho quá nhiều người từ nơi khác về ở thì hỏng hết, đề nghị xử lý",
    ],
    "HA_DOXX": [
        "bóc phốt thằng {person_name} chạy xe biển 30H-{plate} làm ở công ty cũ chuyên quỵt tiền bạn",
        "đăng công khai thông tin con {person_name} biển số 59P-{plate} hay nói xấu đặt điều khắp nơi",
        "mọi người né gấp lão {person_name} đi xe 43C-{plate}, sống hai mặt chuyên đi lừa gạt đồng nghiệp",
        "cảnh giác với {person_name} làm nhân viên văn phòng, biển số 15B-{plate}, tính tình cực kỳ tệ",
        "chia sẻ rộng rãi mặt thằng {person_name} chạy xe 65F-{plate} cho cả khu biết mà tránh xa",
        "tố cáo công khai {person_name} biển số 29E-{plate} vay tiền không trả còn chặn liên lạc",
        "ai quen biết {person_name} đi xe 51K-{plate} thì cẩn thận nhé, chuyên đi bêu rếu người khác",
        "thằng {person_name} làm kế toán biển số 30G-{plate} sống quá bẩn tính, đăng lên cho mọi người né",
        "cảnh báo con {person_name} chạy xe 59X-{plate} chuyên đi mượn đồ rồi lờ đi không trả",
        "đưa thông tin lão {person_name} biển số 43D-{plate} lên đây cho cả phường biết bộ mặt thật",
    ],
    "FL_SHORT_REPEAT": [
        "ồn quá rồi", "xử lý đi ạ", "không ngủ nổi", "quá giờ rồi", "xuống kiểm tra đi",
        "mở nhạc to quá", "vẫn đang hát", "ồn ào quá mức", "chưa ai xuống à", "làm ơn xử lý gấp",
    ],
}

for _k, _v in _EXTRA_SPAM.items():
    SPAM_TEMPLATES_V2[_k].extend(_v)
