# 06 · Sinh văn bản

Văn bản là phần quyết định chất lượng. Dữ liệu V9 hỏng chính ở đây: câu ghép từ ngân hàng nhỏ nên mô hình học thuộc. Bộ mới viết **từng tin theo một thẻ kịch bản**, bởi **nhiều tác giả khác nhau**, với các biện pháp chống lặp.

## 1. Nguyên tắc

1. **Thẻ, không phải mẫu.** Người viết nhận ý (hành vi, cơ sở, nơi, giờ, giọng) và tự diễn đạt. Không ai nhận câu mẫu để thay từ.
2. **Trộn lô.** Mỗi lần gọi LLM gồm 10–20 thẻ **trộn lẫn** rác và hợp lệ, nhiều nhóm, nhiều giọng. Không bao giờ gọi kiểu "viết 100 tin rác". Lô thuần một loại làm văn phong của lô thành tín hiệu.
3. **Nhiều tác giả.** Luân phiên ít nhất 3 họ LLM và người viết, theo [04 mục 2.7](04-phan-bo-va-chong-thien-kien.md#27-tác-giả). Mỗi tác giả nhận thẻ từ mọi loại, đúng tỷ lệ.
4. **Script làm phần cơ học.** Bỏ dấu, đổi chữ hoa, chép và biến thể FLOOD, thêm lỗi gõ đều do script làm sau, theo cột giọng văn, **giống hệt nhau cho mọi nhãn**. LLM chỉ viết nội dung, sắc thái, phương ngữ, viết tắt và độ dài.
5. **Cấm lặp.** Duy trì một danh sách cụm từ đã dùng quá nhiều và đưa vào prompt để tránh (mục 5).
6. **An toàn.**
   - Tên người, tên cơ sở đều hư cấu. Không dùng tên, số điện thoại, biển số có thật.
   - Số điện thoại dùng dải giả lập (mục 6).
   - Lời lẽ xúc phạm ở mức vừa phải, không cực đoan, không kích động thù ghét nhắm vào nhóm người thật.

## 2. Quy trình một lô

```
1. Lấy 10–20 khe từ bảng kế hoạch, trộn ngẫu nhiên, đã có giờ, nơi, giọng, nhãn
2. Đổi khe thành thẻ (03 mục 7), thêm danh sách cụm từ cấm hiện hành
3. Gọi tác giả theo vòng luân phiên, nhận về JSON từng dòng
4. Kiểm tra tự động: đủ thẻ, đúng độ dài, có/không địa chỉ, giờ, số điện thoại theo thẻ,
   địa danh đúng vùng, không chép mô tả hành vi, không trùng tin đã có
5. Thẻ nào hỏng thì viết lại bằng tác giả khác (tối đa 2 lần), sau đó bỏ khe và ghi lý do
6. Hậu xử lý bằng script: dấu, chữ hoa, lỗi gõ, chép FLOOD (mục 7)
7. Ghi vào data/raw/<batch_id>.jsonl, giữ nguyên prompt và đầu ra gốc
```

## 3. Prompt chính

Dùng cho mọi tác giả LLM. Thay các phần trong `{...}`.

```text
Bạn đang viết dữ liệu huấn luyện cho hệ thống tiếp nhận tin báo của người dân gửi tới công an
phường qua ứng dụng điện thoại. Mỗi tin là một tin nhắn ngắn do một người thật gõ trên điện thoại.

Bạn sẽ nhận {n} thẻ kịch bản. Mỗi thẻ mô tả MỘT tin (hoặc một chuỗi tin của cùng một đợt).
Hãy viết đúng nội dung thẻ yêu cầu, như người thật viết, theo các quy tắc:

1. Viết bằng lời của bạn. KHÔNG chép nguyên văn mô tả hành vi trong thẻ; diễn đạt lại theo cách
   một người dân bình thường sẽ nói, có thể gián tiếp, kể chuyện, hoặc dùng từ đời thường.
2. Đúng giọng văn của thẻ:
   - register: FORMAL / NEUTRAL / ANGRY / CASUAL / POLITE_YOUNG
   - dialect: BAC / TRUNG / NAM / TRUNGTINH (dùng từ vựng địa phương tự nhiên, không lạm dụng)
   - abbrev = 1 thì dùng viết tắt kiểu tin nhắn (ko, dc, h, ng, vs, r...)
   - Độ dài đúng length_bucket: XS 1–3 từ, S 4–10, M 11–30, L 31–60, XL trên 60 từ
3. Luôn viết CÓ DẤU, chữ hoa thường bình thường. Việc bỏ dấu, viết hoa toàn bộ sẽ do máy làm sau.
4. Chỉ nhắc địa chỉ, tên cơ sở, giờ giấc, số điện thoại, đường link đúng như thẻ cho phép:
   - address_precision = NONE thì KHÔNG có địa chỉ nào; mentions_establishment = NONE thì KHÔNG
     nhắc loại hay tên cơ sở; VAGUE thì chỉ nói "quán đó", "chỗ này", "nhà bên cạnh"...
   - has_phone = 1 thì chèn đúng số trong thẻ; has_phone = 0 thì không có số điện thoại.
5. Địa danh phải thuộc vùng trong thẻ. Tên người, tên cơ sở dùng đúng tên hư cấu trong thẻ
   hoặc tự đặt tên chung chung; không dùng tên có thật.
6. Nội dung phải khớp giờ gửi trong thẻ (gửi lúc 9h sáng thì kể chuyện đêm qua, gửi lúc 1h sáng
   thì nói đang diễn ra).
7. Với tin rác, viết đúng kiểu con trong thẻ, tự nhiên như người thật làm việc đó.
   Với ca khó (hard_case), đọc kỹ mô tả: mục tiêu là tin trông giống loại ngược lại nhưng
   nhãn vẫn đúng như thẻ.
8. Tránh các cụm từ trong danh sách CẤM bên dưới; chúng đã được dùng quá nhiều.
9. Mỗi tin trong cùng lô phải khác hẳn nhau về cách mở đầu, cấu trúc câu và từ ngữ.

Danh sách CẤM (không dùng nguyên văn):
{banned_phrases}

Trả về đúng một dòng JSON cho mỗi tin, không thêm gì khác:
{"slot_id": "...", "text": "...", "self_check": {"length_words": N, "has_address": true/false,
 "has_phone": true/false, "behaviours_expressed": ["mã", ...], "notes": "..."}}
Với thẻ nhiều tin, trả mỗi tin một dòng, theo đúng thứ tự slot_id.

THẺ:
{cards_yaml}
```

## 4. Phần bổ sung theo loại thẻ

Nối vào cuối prompt chính khi trong lô có thẻ thuộc loại tương ứng.

**Chuỗi nhiều tin (`CIT_FOLLOWUP`, `CIT_REPEAT`, `CIT_GROUP`, `CIT_MULTI`, `SPAMMER_MIXED`)**
```text
Thẻ có n_messages > 1 là một chuỗi tin. Đọc "progression" trong thẻ.
- CIT_FOLLOWUP: tin sau ngắn dần, nhắc lại vụ cũ ("vẫn chưa ai đến", "giờ còn to hơn"), không kể lại từ đầu.
- CIT_REPEAT: mỗi tin ở một ngày khác; câu chữ khác nhau; có thể nói "lại nữa", "tối nào cũng thế",
  "đã báo hôm thứ Hai".
- CIT_GROUP: mỗi tin là một NGƯỜI KHÁC NHAU (tuổi, cách nói khác nhau) cùng báo một vụ;
  chi tiết nhìn thấy có thể khác nhau một chút.
- SPAMMER_MIXED: tin hợp lệ và tin rác của cùng một người; giữ cùng một kiểu gõ cho cả hai.
```

**Nguồn FLOOD (`BOT_*`, `ANGRY_FLOOD`)**
```text
Với thẻ FLOOD, chỉ viết MỘT tin nguồn. Máy sẽ tự nhân bản và tạo biến thể.
- FL_REPORT_COPY: viết một phản ánh trông hoàn toàn như thật theo thẻ.
- FL_AD_COPY: viết một quảng cáo theo kiểu con quảng cáo trong thẻ.
- FL_SHORT_REPEAT: viết 1–4 từ bực tức hoặc thúc giục.
```

**Ca khó**
```text
Thẻ có hard_case: đọc mô tả ca khó. Ví dụ:
- HN01: tin hợp lệ nhưng để lại số điện thoại (của mình hoặc in trên biển quán) một cách tự nhiên.
- HP03: viết đúng cấu trúc một phản ánh thật; chỉ một chi tiết phi lý, nhưng phi lý rõ ràng.
- HC07: diễn đạt hành vi gián tiếp, KHÔNG dùng từ khóa quen thuộc của nhóm (không dùng "ma túy",
  "mại dâm", "quá giờ"... mà tả điều nhìn thấy, nghe thấy, ngửi thấy).
```

**Xúc phạm (`HARASSMENT`)**
```text
Viết lời lẽ bực tức hoặc xúc phạm ở mức một người dân nóng tính hay viết, có thể có từ tục nhẹ.
Không viết nội dung kích động bạo lực hoặc thù ghét nặng; không nhắm vào người có thật.
Tên người dùng tên gọi chung (Lan, Hùng, ông Tư, bà Bảy...).
```

## 5. Chống lặp

| Biện pháp | Cách làm |
|---|---|
| Danh sách cụm từ cấm | Sau mỗi 1.000 tin được chấp nhận, đếm cụm 3 và 4 từ (bỏ dấu, viết thường). Cụm nào có mặt ở hơn 1,5% số tin (trừ từ chức năng như "quán karaoke", "đêm qua") thì vào danh sách cấm trong 3.000 tin tiếp theo. |
| Mở đầu đa dạng | Không quá 3% số tin mở đầu bằng cùng 3 từ đầu tiên (sau khi bỏ dấu). |
| Kết thúc đa dạng | Không quá 4% số tin kết thúc bằng cùng 3 từ cuối. |
| Phác họa người gửi | Mỗi thẻ có thêm một dòng ngẫu nhiên: tuổi, nghề, tâm trạng ("bà nội trợ 55 tuổi, mệt mỏi", "sinh viên năm 2, hơi đùa cợt"). Không ghi phác họa này vào siêu dữ liệu nhãn. |
| Nhiệt độ sinh | 0,9–1,0 với LLM; không dùng 0. |
| Loại trùng gần | Tin mới có độ giống trigram ký tự (Jaccard) ≥ 0,7 với một tin đã có, khác đợt, thì viết lại. Ngoại lệ: FLOOD, `CIT_DUPSUBMIT`, `HN07`. |
| Theo dõi vốn từ | Báo cáo số từ khác nhau sau mỗi 1.000 tin. Vốn từ phải tiếp tục tăng; nếu đứng yên trong 3.000 tin, đổi tác giả hoặc thêm phác họa. |

## 6. Số điện thoại, đường link, tên

- Số điện thoại giả lập: `09` hoặc `03` cộng 8 chữ số ngẫu nhiên, thêm biến thể cách viết ("0912 345 678", "0912.345.678", "không chín một hai..."). Sinh bằng script và đưa sẵn vào thẻ.
- Link: tên miền hư cấu hoặc dạng ví dụ (`bit.ly/xxxx`, `fb.com/karaoke.anhduong.vn`, `nhacai-vip88.example`). Không dùng link có thật.
- Tên người: tên gọi phổ biến, không kèm họ đầy đủ và địa chỉ của người có thật.

## 7. Hậu xử lý bằng script

Áp theo cột giọng văn của khe, **không xem nhãn**:

| Cột | Biến đổi |
|---|---|
| `style_diacritics = NONE` | Bỏ hết dấu, đổi `đ` thành `d` |
| `style_diacritics = MIXED` | Bỏ dấu ở 30–70% số từ |
| `style_diacritics = WRONG` | Đổi dấu sai ở 20–40% số từ có dấu (`sắc ↔ hỏi`, `ngã ↔ hỏi`, mất dấu mũ) |
| `style_case = LOWER` | Viết thường toàn bộ |
| `style_case = UPPER` | Viết hoa toàn bộ |
| Lỗi gõ (15% số tin) | 1–3 lỗi: đảo hai ký tự cạnh nhau, thiếu một ký tự, lặp ký tự |
| Không dấu câu (20% số tin) | Bỏ dấu chấm, dấu phẩy |

**FLOOD:** từ tin nguồn, script sinh đủ số tin của đợt.
- `FL_REPORT_COPY`, `FL_AD_COPY`: 70% bản sao y hệt, 30% có một thay đổi nhỏ (đổi một con số, thêm hoặc bớt dấu câu).
- `FL_VARIANT`: mọi bản đều đổi một chi tiết (số nhà, số điện thoại, một từ đồng nghĩa, thêm emoji).
- `FL_SHORT_REPEAT`: lặp lại câu, có thể kéo dài ký tự ("ồn quáaaa").
- Mỗi đợt FLOOD cũng nhận giọng văn từ bảng kế hoạch như mọi tin khác: bỏ dấu, viết thường... áp cho cả đợt.

## 8. Người viết

Khoảng 10% số tin do người viết, ưu tiên những phần LLM yếu:
- Tin rất ngắn, không dấu, viết tắt nặng, teencode.
- Phương ngữ Trung và Nam.
- Ca khó `HN04`, `HN10`, `HC07`, `HP03`.
- Rác kiểu `NS_MISDIRECTED`, `NS_CHATTER`.

Người viết nhận cùng thẻ như LLM, viết vào bảng tính có cột `slot_id`, `text`. Mỗi người tối đa 500 tin mỗi ngày để tránh viết theo quán tính. Trước khi viết, đọc hết [02](02-dinh-nghia-nhan.md) và [07](07-vi-du-mau.md).

## 9. Gán lại nhãn mù

Mọi tin được gán lại bởi **một tác giả khác họ** với tác giả đã viết. Người gán lại chỉ thấy văn bản, cộng với các tin khác trong cùng đợt khi xét FLOOD. Họ không thấy nhãn dự định.

```text
Bạn là người gán nhãn tin báo theo hướng dẫn sau:
{nội dung 02-dinh-nghia-nhan.md, mục 1–5}

Với mỗi tin dưới đây, trả về một dòng JSON:
{"slot_id": "...", "is_spam": 0/1, "spam_type": "...", "spam_subtype": "...",
 "category": 1-9 hoặc null, "categories_extra": [..], "out_of_scope": 0/1,
 "confidence": "HIGH/MEDIUM/LOW", "reason": "một câu ngắn"}
Chỉ dựa vào nội dung. Không suy diễn hành vi không được nói ra.

TIN:
{danh sách slot_id + text; với đợt FLOOD, liệt kê cả đợt}
```

| Kết quả so với nhãn dự định | Xử lý |
|---|---|
| Khớp hoàn toàn | `review_status = RELABELED_AGREE` |
| Khác `categories_extra` | Người duyệt xem; sửa nhãn hoặc sửa văn bản |
| Khác `category` chính | Người duyệt xem; nếu văn bản mơ hồ thì viết lại theo [02 mục 2.1](02-dinh-nghia-nhan.md#21-chọn-nhóm-chính) |
| Khác `is_spam` | Người duyệt xem; nếu người duyệt cũng phân vân thì `DISPUTED`, không dùng để học, đưa vào bảng ca biên |
| Văn bản sai thẻ (sai vùng, có số khi không được có...) | Viết lại |

Tỷ lệ bất đồng phải được báo cáo theo tác giả. Một tác giả có tỷ lệ khác `is_spam` trên 5% thì xem lại prompt của tác giả đó.
