# Lọc tin rác, hồ sơ người gửi và 9 nhóm vi phạm cho tin báo tiếng Việt

Mỗi tin báo chỉ có 5 trường: `text`, `timestamp`, `longitude`, `latitude`, `userid` (đã băm). Với mỗi tin, công cụ trả về:

1. **Tin rác hay không:** `is_spam`, xác suất đã hiệu chỉnh và đề xuất `SUSPECTED_SPAM`, `REVIEW` hoặc `ACCEPT`.
2. **Hồ sơ người gửi:** số tin người này đã gửi trong 1 giây, 1 phút, 1 giờ, 24 giờ trước đó, số tin trong đó bị hệ thống nghi là rác, và mức cảnh báo `NONE`, `WATCH`, `WARN`, `BLOCK_SUGGESTED` kèm lý do.
3. **Nhóm vi phạm:** luôn trả một nhóm chính trong [9 nhóm](antispam/categories.py), kèm độ tin cậy và các nhóm phụ.

Kết quả là đề xuất cho cán bộ, luôn kèm `verification_status: UNVERIFIED`. Hệ thống không tự loại tin.

| Tài liệu | Nội dung |
|---|---|
| [Kế hoạch V9](docs/KE-HOACH-V9.md) | Phân tích bài toán, tham khảo nghiên cứu và doanh nghiệp, kiến trúc, lộ trình |
| [Hướng dẫn gán nhãn](docs/huong-dan-gan-nhan.md) | Định nghĩa tin rác, 9 nhóm, ca dễ nhầm, quy trình gán hai người |
| [Kết quả V9](docs/KET-QUA-V9.md) | Số đo trên dữ liệu mô phỏng 120.000 tin |

## Chạy thử

Cần Python 3.12 và [uv](https://docs.astral.sh/uv/) trên Linux hoặc WSL. Các lệnh dưới đây chạy hoàn toàn trên CPU.

```bash
bash run.sh test                                   # kiểm thử
uv run --frozen python -m v9.data.prepare          # sinh dữ liệu mô phỏng vào artifacts/v9
uv run --frozen python -m v9.evaluate              # học, phát lại, ghi artifacts/v9/run
```

Với dữ liệu của bạn, theo [lược đồ](docs/huong-dan-gan-nhan.md#4-định-dạng-tệp):

```bash
bash run.sh train --csv private/inputs.csv --labels private/labels.csv --out artifacts/model-01
bash run.sh predict --model artifacts/model-01/model.joblib \
  --history private/history.csv --csv private/inbox.csv --explain
```

- `--labels` là CSV `is_spam,category,categories_extra,spam_type` cùng thứ tự với tệp tin báo. Cũng có thể để các cột nhãn ngay trong tệp tin báo.
- `--stream` thay `--csv` đọc một đối tượng JSON mỗi dòng từ stdin và giữ lịch sử trong lúc chạy. Tọa độ có thể nằm trong `location`.
- `--history` được chấm lại qua mô hình trước, để có số tin bị nghi rác của người gửi. Không có lịch sử thì hồ sơ bắt đầu trống.
- Chỉ nạp `model.joblib` do mình tạo hoặc tin cậy. Mô hình và lịch sử có thể chứa đoạn văn bản nhạy cảm.

### Văn bản bằng SetFit hoặc PhoBERT (P4)

Phần văn bản có thể thay TF-IDF bằng một trong hai bộ mã hóa transformer; hành vi, cây, hiệu chỉnh và cảnh báo giữ nguyên. Nên học trên GPU: mở [AntiSpam_V9_P4_T4.ipynb](AntiSpam_V9_P4_T4.ipynb) trên Colab T4 để so ba cách trên 120.000 tin. Trên máy:

```bash
uv sync --frozen --group neural                    # torch CPU, transformers, sentence-transformers, setfit, pyvi
uv run --frozen --group neural python -m antispam train --csv private/inputs.csv --labels private/labels.csv \
  --out artifacts/model-setfit --text setfit          # lai TF-IDF + bkai đóng băng
uv run --frozen --group neural python -m antispam train ... --text phobert \
  --text-option epochs=2 --text-option max_length=96             # thêm train_layers=2, max_rows=20000 nếu chỉ có CPU
```

- `setfit`: mặc định là bản lai đã chốt sau [nghiên cứu](docs/KET-QUA-V9.md#nghiên-cứu-setfit-cpu-20000-tin). Đầu logistic đọc [TF-IDF | embedding của `bkai-foundation-models/vietnamese-bi-encoder`], thân đóng băng nên chạy được trên CPU. Thêm `num_iterations=20` để học tương phản (nên có GPU). `hybrid=false` cho embedding đơn, nhưng bản này yếu với tin gõ không dấu.
- `phobert`: `vinai/phobert-base-v2` tinh chỉnh đa nhiệm, 1 logit rác + 9 logit nhóm, BCE có mặt nạ cho tin không có nhóm. Checkpoint của VinAI bị khóa: chấp nhận điều khoản trên Hugging Face rồi đặt `HF_TOKEN`, hoặc dùng `model_name=bkai-foundation-models/vietnamese-bi-encoder` (cũng là PhoBERT-base-v2, mở).
- Trọng số nằm trong `model.joblib` (≈0,5 GB), nạp lại không cần mạng. Lệnh `predict` cũng phải chạy với `--group neural`. `bash run.sh` chỉ dùng TF-IDF.

## Kiến trúc

```
tin báo ─► chuẩn hóa, gán số thứ tự nhận (seq)
        ├─► TF-IDF ký tự 3–5 + từ 1–2 ─► đầu rác (1 điểm)  ┐
        │                              └► đầu 9 nhóm (9 điểm)├─► LightGBM ─► sigmoid ─► ngưỡng ─► is_spam
        └─► kho hành vi: người gửi, văn bản trùng, 300 m  ┘                                     │
                         ▲                                                                       ▼
                         └──────────── ghi tin và quyết định ◄──── hồ sơ người gửi + cảnh báo ◄──┘
```

| Mô-đun | Việc |
|---|---|
| [data.py](antispam/data.py) | Đọc CSV hoặc JSON, chuẩn hóa NFC, giờ ISO hoặc Unix (không múi giờ thì hiểu là giờ Việt Nam), kiểm tra nhãn |
| [text.py](antispam/text.py) | Một bộ TF-IDF dùng chung, hồi quy logistic cho rác, một-với-còn-lại cho 9 nhóm |
| [neural.py](antispam/neural.py) | P4: SetFit và PhoBERT cùng giao diện `transform(texts) → (điểm rác, 9 xác suất nhóm)` |
| [behavior.py](antispam/behavior.py) | Kho hành vi chỉ nhìn quá khứ. Cửa sổ `w` gồm các tin trước đó có `t − w ≤ ts ≤ t`, không tính tin hiện tại. Tin trước trong cùng giây được đếm nhờ `seq` |
| [model.py](antispam/model.py) | Cây kết hợp 41 đặc trưng, `Session` chấm theo lô hoặc theo luồng |
| [alerts.py](antispam/alerts.py) | Luật cảnh báo minh bạch, cần chỉnh lại trên dữ liệu thật |
| [training.py](antispam/training.py) | Chia theo thời gian: 25% khởi động, 25–70% học cây trên điểm văn bản ngoài mẫu, 70–80% hiệu chỉnh, 80–90% chọn ngưỡng và độ tin cậy nhóm, 90–100% kiểm thử |
| [evaluation.py](antispam/evaluation.py) | Ngưỡng cho recall cao nhất dưới trần FPR, chỉ số rác, macro-F1 và ma trận nhầm lẫn 9 nhóm |
| [v9/data](v9/data) | Bộ sinh dữ liệu mô phỏng có seed: 9 nhóm, 5 loại rác, 7 vai người gửi, tách họ câu giữa các phần |

"Bị nghi rác" trong hồ sơ là quyết định cuối của chính hệ thống với các tin trước. Đặc trưng đưa vào cây chỉ dùng cờ của riêng mô hình văn bản, nên không có vòng lặp khi học.

## Giới hạn

- Mọi số đo hiện có là trên **dữ liệu mô phỏng**. Bộ sinh dùng ngân hàng câu có giới hạn, nên điểm cao hơn nhiều so với tin thật. Cần tập kiểm thử tin thật do người gán theo hướng dẫn.
- Ngưỡng cảnh báo, trần báo nhầm 1% và độ tin cậy nhóm 90% là giá trị khởi đầu.
- Kho hành vi chạy trong bộ nhớ một tiến trình, giữ 24 giờ và tối đa 200.000 tin. Bản Redis cho nhiều máy chưa làm.
- SetFit và PhoBERT (P4) mới chạy thử nhỏ trên CPU; bảng so sánh đầy đủ cần chạy notebook T4. Trang xem `AntiSpam.html` vẫn là của V7.

## Thử nghiệm cũ (lưu trữ)

V6, V7, V8 giải bài toán nhị phân trên bộ dữ liệu 7 lĩnh vực và không còn được phát triển. Mã và kết quả được giữ để tham khảo.

| Thành phần | Nội dung |
|---|---|
| [V7 · Notebook Colab T4](AntiSpam_V7_Epochs_T4.ipynb) | XLM-R + LightGBM, [kết quả](KET-QUA-V7.md), [mã kiểm tra](v7/check.py). `python v7/build.py` tạo lại notebook |
| [V8 · Notebook Colab T4](AntiSpam_V8_Recall_T4.ipynb) | Thử epoch 5 và 6, chưa có kết quả |
| [Dữ liệu V6](v6/README.md) | 100.000 lượt mô phỏng, cột `longtitude` |
| [AntiSpam.html](AntiSpam.html) | Trang xem kết quả V7, [hướng dẫn](web/README.md) |
| [Tổng quan nghiên cứu](nghien-cuu-chong-spam-tin-bao.md) | Tài liệu tham khảo ban đầu |
