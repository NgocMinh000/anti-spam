# 06 · Dữ liệu tổng hợp bằng LLM cho phân loại văn bản: tiềm năng và giới hạn

| | |
|---|---|
| Tác giả | Zhuoyan Li, Hangxiao Zhu, Zhuoran Lu, Ming Yin (Purdue, WashU) |
| Nơi công bố | EMNLP 2023 · [ACL Anthology](https://aclanthology.org/2023.emnlp-main.647) · [arXiv 2310.07849](https://arxiv.org/abs/2310.07849) |
| Dữ liệu gán nhãn | [huggingface.co/datasets/xfleezy/human_annotation_emnlp23](https://huggingface.co/datasets/xfleezy/human_annotation_emnlp23) |
| Bài toán con của dự án | 7. Dữ liệu tổng hợp, nhãn, đánh giá |
| Đã đọc | Toàn văn |

## 1. Bài báo giải quyết gì

Dùng LLM sinh dữ liệu huấn luyện có lúc thành công, có lúc thất bại. Bài báo hỏi: **yếu tố nào quyết định** dữ liệu sinh có thay được dữ liệu thật hay không? Giả thuyết của tác giả là **độ chủ quan** của nhãn, xét ở hai mức:

- mức tác vụ: nhãn dựa vào dấu hiệu rõ ràng hay vào cảm nhận;
- mức từng mẫu: người gán có đồng ý với nhau không.

## 2. Cách làm

**Sinh dữ liệu bằng GPT-3.5-Turbo**, 3.000 mẫu mỗi nhãn, theo hai chế độ:

- **Zero-shot**:
  - "prompt ngữ cảnh" (ví dụ "Hãy tưởng tượng bạn là người viết review phim trên IMDB");
  - "prompt sinh" (phong cách, nhãn, giới hạn từ);
  - cứ mỗi 10 mẫu ngắn thêm một **"prompt đa dạng"**: "Hãy viết thứ gì đó khác hơn so với những gì đã sinh".
- **Few-shot**:
  - mỗi lần sinh, đưa vài mẫu **thật** chọn ngẫu nhiên (từ kho 10% dữ liệu thật) làm ví dụ;
  - kèm ràng buộc "bắt chước nhưng không được sửa lại hay viết lại ví dụ".
  - **Chỉ** dùng dữ liệu sinh để huấn luyện.

**10 tác vụ**, xếp theo độ chủ quan bằng 540 phép so sánh cặp trên MTurk: chủ đề tin tức (AG), quan hệ, IMDB, **SMS spam**, cảm xúc Reddit, mỉa mai, cảm xúc tweet, châm biếm, tài chính, hài hước.

**Mô hình**

- BERT và RoBERTa, cùng kích thước dữ liệu thật và sinh.
- 3 lần chạy, lấy trung bình.

**Đo độ chủ quan từng mẫu.** Mỗi tác vụ lấy 50 mẫu mỗi nhãn, mỗi mẫu ít nhất 3 người gán. Độ đồng thuận `a_i` là tỉ lệ người gán chọn nhãn đa số.

**Đo độ đa dạng**

- *Remote Clique*: khoảng cách trung bình từ một mẫu tới các mẫu khác.
- *Chamfer distance*: khoảng cách tới mẫu **gần nhất**, trung bình qua các mẫu.

## 3. Kết quả

**Macro-F1, BERT (Bảng 1)**

| Tác vụ | Độ chủ quan | Thật | Zero-shot | Few-shot |
|---|---|---|---|---|
| AG (chủ đề tin) | ★ | 95,3 | 89,3 (−6,0) | 91,5 (−3,8) |
| **SMS spam** | ★★★★ | 97,2 | 93,8 (−3,4) | 94,3 (−2,9) |
| Cảm xúc Reddit | ★★★★★ | 93,7 | 72,7 (−21,0) | 81,9 (−11,8) |
| Châm biếm | ★★★★★ | 89,9 | 51,1 (−38,8) | 63,6 (−26,3) |
| Hài hước | ★★★★★ | 97,0 | 56,0 (−41,0) | 86,9 (−10,1) |
| Mỉa mai tweet | ★★★★★ | 72,2 | 63,4 | **81,5 (+9,3)** |

**Các phát hiện**

1. **Dữ liệu thật thắng gần như mọi lần.** Với RoBERTa, khoảng cách trung bình là 16,9 điểm macro-F1 (zero-shot) và 6,7 điểm (few-shot).
2. **Few-shot với ví dụ thật tốt hơn zero-shot khoảng 10 điểm** (BERT +10,6; RoBERTa +10,3).
3. **Tác vụ khách quan** (chủ đề, quan hệ, IMDB, SMS spam) chỉ mất 3–6 điểm. **Tác vụ chủ quan** mất trung bình 27 điểm (zero-shot).
4. **Đa dạng.** Dữ liệu thật đa dạng hơn few-shot, few-shot đa dạng hơn zero-shot. Riêng Chamfer distance giảm mạnh hơn hẳn ở tác vụ chủ quan (p < 0,01): LLM **không phủ được các mẫu lạ** trong đời thực.
5. **Theo từng mẫu.** Mô hình học từ dữ liệu sinh đạt độ chính xác cao trên mẫu mà người gán đồng thuận, và giảm dần khi độ đồng thuận giảm (Spearman ρ thường > 0,85). Mô hình học từ dữ liệu thật cũng có xu hướng này nhưng yếu hơn.

## 4. Đánh giá

**Điểm mạnh**

- Thiết kế đối chứng sạch: cùng kích thước dữ liệu, cùng mô hình, 3 lần chạy.
- Đo được cả hai mức chủ quan, có dữ liệu gán nhãn công khai.

**Hạn chế mà tác giả tự nêu**

- Chỉ dùng GPT-3.5. LLM mạnh hơn có thể thu hẹp khoảng cách.
- Độ chủ quan do người gán trên MTurk ở Mỹ quyết định.
- Không xét yếu tố kiến thức chuyên ngành.

**Hạn chế khác**

- Chỉ có tiếng Anh.
- Mỗi tác vụ chỉ có một tập test, nên không đo được trường hợp **dữ liệu thật lệch khỏi dữ liệu sinh theo thời gian**.

## 5. Ứng dụng cho AntiSpam

**Xếp độ chủ quan cho nhãn của dự án** (ước lượng, cần đo bằng kappa)

| Nhãn | Độ chủ quan ước lượng | Kỳ vọng khi học từ dữ liệu sinh |
|---|---|---|
| ADVERTISING, NONSENSE (gõ bừa, chào hỏi) | Thấp, giống SMS spam | Gần bằng dữ liệu thật |
| FLOOD | Thấp: định nghĩa bằng luật | Không cần học, dùng luật (xem [04](04-synchrotrap-coordinated.md)) |
| Nhóm 3 (quá giờ), 7 (ồn), 8 (PCCC) | Thấp–trung bình: có từ khóa và hành vi rõ | Tốt nếu cụm từ đa dạng |
| Nhóm 1 ↔ 2 (không phép / sai phép), 9 (khác) | Trung bình: phải suy luận | Giảm rõ |
| **PRANK, HARASSMENT**, và ranh giới PRANK ↔ hợp lệ lạ | **Cao**, giống châm biếm và hài hước | **Rơi mạnh** (−20 đến −40 điểm theo bài) |

Kết quả của dự án khớp với dự đoán này: trên holdout, V9 nhầm nhiều nhất ở ranh giới chủ quan.

**Việc cần làm cho v2 và các phiên bản sau**

1. **Chuyển sang few-shot với tin thật làm mẫu.**
   - Đây là yếu tố tăng mạnh nhất trong bài (+10 điểm).
   - Nguồn mẫu: tin thật nếu có; nếu chưa có, dùng tập holdout độc lập (**không** dùng phần đánh giá), các bình luận phản ánh công khai trên mạng xã hội, hoặc tin do người thật viết theo kịch bản.
   - Kèm ràng buộc "bắt chước nhưng không viết lại" như bài.
2. **Đo độ đa dạng bằng Chamfer distance trên embedding** (ViSoBERT hoặc bi-encoder), tách theo nhãn.
   - So v2 với tập tin thật hoặc holdout. Nhãn nào có Chamfer thấp hơn hẳn là nhãn cần sinh thêm biến thể.
   - Đưa chỉ số này vào cổng kiểm định ở [09 mục G](../../data/09-sua-v1-thanh-v2.md).
3. **Đo độ chủ quan bằng người thật.**
   - Lấy khoảng 50 tin mỗi nhãn, mỗi tin 3 người gán độc lập, tính `a_i` và Krippendorff α.
   - Nhãn có α thấp cần: (a) viết lại định nghĩa trong 02 cho rõ; hoặc (b) gộp nhãn; hoặc (c) chuyển sang REVIEW thay vì tự động quyết định.
4. **Phân bổ ngân sách viết tay theo độ chủ quan.** Người thật nên viết hoặc duyệt phần lớn tin PRANK, HARASSMENT và các ca khó HN. Phần quảng cáo và vô nghĩa để LLM sinh.
5. **Báo kết quả theo độ đồng thuận.** Tách holdout thành tin có `a_i = 1` và tin có `a_i < 1`, báo độ chính xác riêng. Nếu mô hình chỉ đúng ở phần dễ, đó là dấu hiệu học từ dữ liệu sinh quá sạch.

**Lưu ý**

- Bài dùng GPT-3.5. Dự án sinh bằng LLM mạnh hơn, nên khoảng cách có thể nhỏ hơn.
- Nhưng **xu hướng theo độ chủ quan** và vai trò của **mẫu thật** nhiều khả năng vẫn đúng. Dự án tự kiểm được bằng holdout.
