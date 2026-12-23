# Lọc tin rác, hồ sơ người gửi và 9 nhóm vi phạm cho tin báo tiếng Việt

Mỗi tin báo chỉ có 5 trường: `text`, `timestamp`, `longitude`, `latitude`, `userid` (đã băm). Với mỗi tin, công cụ trả về:

1. **Tin rác hay không, chỉ theo nội dung:** `is_spam`, xác suất đã hiệu chỉnh `spam_probability` và đề xuất `SUSPECTED_SPAM`, `REVIEW` hoặc `ACCEPT`. Kết luận này chỉ đọc chính tin (văn bản, thống kê bề mặt, giờ gửi), không đọc lịch sử người gửi.
2. **Điểm hành vi và khuyến cáo:** `behavior.risk` từ một mô hình riêng chỉ đọc bối cảnh (người gửi gửi dồn, lặp nguyên văn, nhiều người cùng khuôn mẫu, tin quanh 300 m, tin cùng nghĩa). `advisory.level` ghép hai bên:

   | `advisory.level` | Nội dung | Hành vi | Ý nghĩa |
   |---|---|---|---|
   | `NONE` | sạch | bình thường | không có khuyến cáo |
   | `BEHAVIOR_SUSPECT` | sạch | đáng ngờ | tin vốn không giống rác nhưng người gửi có hành vi đáng ngờ: **có thể** là rác, nên kiểm tra. Kèm `reasons` dễ đọc, vd "5 tin trước đó của người gửi trong 1 giờ" |
   | `CONTENT_SPAM` | rác | bình thường | nội dung giống tin rác |
   | `CONTENT_AND_BEHAVIOR` | rác | đáng ngờ | cả hai cùng chỉ ra |

   `combined_probability` (hồi quy logistic trên điểm hai mô hình) chỉ dùng để xếp hàng kiểm tra, không đổi `is_spam`.
3. **Hồ sơ người gửi:** số tin người này đã gửi trong 1 giây, 1 phút, 1 giờ, 24 giờ trước đó, số tin trong đó bị hệ thống nghi là rác, và mức cảnh báo `NONE`, `WATCH`, `WARN`, `BLOCK_SUGGESTED` kèm lý do.
4. **Nhóm vi phạm:** luôn trả một nhóm chính trong [9 nhóm](antispam/categories.py), kèm độ tin cậy và các nhóm phụ.

Kết quả là đề xuất cho cán bộ, luôn kèm `verification_status: UNVERIFIED`. Hệ thống không tự loại tin.

| Tài liệu | Nội dung |
|---|---|
| [Kế hoạch V9](docs/KE-HOACH-V9.md) | Phân tích bài toán, tham khảo nghiên cứu và doanh nghiệp, kiến trúc, lộ trình |
| [Hướng dẫn gán nhãn](docs/huong-dan-gan-nhan.md) | Định nghĩa tin rác, 9 nhóm, ca dễ nhầm, quy trình gán hai người |
| [Kết quả V9](docs/KET-QUA-V9.md) | Số đo trên dữ liệu mô phỏng 120.000 tin |
| [Hướng dẫn tạo dữ liệu V10](data/README.md) | Lược đồ, nhãn, kịch bản, hạn ngạch chống thiên kiến, mẫu prompt, ví dụ, kiểm định và cách chia |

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

### Nhiều bộ mã hóa văn bản, B3 và chẩn đoán holdout (theo [đề xuất 13](docs/nghien-cuu/13-de-xuat-tang-van-ban-va-hop-nhat.md))

Phần văn bản gồm một hoặc nhiều bộ mã hóa đặt cạnh nhau. Mỗi bộ có tiền tố cột riêng, và cây đọc cột của tất cả các bộ. Hành vi, hiệu chỉnh và cảnh báo giữ nguyên. Nên học trên GPU.

```bash
uv sync --frozen --group neural      # torch CPU, transformers, sentence-transformers, setfit, pyvi, sentencepiece
# GPU: cài bản torch CUDA phù hợp, vd V100 (sm_70) cần index cu126:
#   uv pip install "torch==2.14.1+cu126" --index-url https://download.pytorch.org/whl/cu126
uv run --frozen --group neural python -m antispam train --csv data/v2/inputs.csv --labels data/v2/labels.csv \
  --out artifacts/model-b123 --text tfidf --text visobert --semantic --ablate
uv run --frozen --group neural python -m antispam diagnose --model artifacts/model-b123/model.joblib \
  --csv v9/holdout/sonnet_1000_v3meta.csv --out artifacts/model-b123/holdout.json
```

| Tùy chọn | Ý nghĩa |
|---|---|
| `--text TÊN` (lặp lại được) | `tfidf` (B1, CPU, cột `tfidf_*`), `visobert`, `phobert`, `xlmr` (B2 tinh chỉnh đa nhiệm, cột `nn_*`), `setfit` (cột `setfit_*`). Mặc định chỉ `tfidf` |
| `--text-option TÊN:khóa=giá_trị` | Tùy chọn riêng một bộ, vd `visobert:max_epochs=3`, `phobert:prefix=pho` (đổi tiền tố để đặt hai bộ B2 cạnh nhau). Không ghi `TÊN:` thì áp cho mọi bộ không phải TF-IDF |
| `--semantic [MÔ_HÌNH]` | B3: thân `bkai-foundation-models/vietnamese-bi-encoder` đóng băng → PCA 128 → int8. Thêm 4 đặc trưng `sem_*` (tin cùng nghĩa của người gửi, quanh 300 m, số bản diễn đạt lại) |
| `--standardize` | Đưa logit rác của các bộ không phải TF-IDF về (x − trung vị)/IQR theo từng lát thời gian |
| `--style-stats` | Thêm `upper_ratio`, `accent_ratio` vào cây. Tắt mặc định vì làm giảm AP holdout (file 13 § 8.2) |
| `--max-fpr` | Trần báo nhầm của kết luận nội dung trên lát chọn ngưỡng (mặc định 0,01) |
| `--behavior-fpr` | Trần khuyến cáo nhầm của điểm hành vi trên lát chọn ngưỡng, tính trên mọi tin hợp lệ (mặc định 0,01) |
| `diagnose --history CSV` | Phát lại các tin trong `--history-hours` (mặc định 24) giờ trước holdout, để kho hành vi không bắt đầu trống |
| `--tree-rounds` | `early` (mặc định): dừng sớm trên nửa đầu lát hiệu chỉnh, tối đa 600 cây, Platt ở nửa sau. Hoặc một số cố định, vd `160` như V9 |

- **B2** ([neural.py](antispam/neural.py) `fit_transformer`): pooling trung bình có mặt nạ, đầu 1 + 5 + 9 (rác, loại rác, nhóm), BCE + CE (chỉ tin rác) + BCE có mặt nạ. LR theo lớp τ = 0,8, dev = 10% mới nhất của cửa sổ, chấm nửa epoch, dừng sau 2 epoch không tiến bộ, trung bình 3 checkpoint tốt nhất, bỏ dấu ngẫu nhiên p = 0,3, thêm token emoji ngoài từ điển. ViSoBERT dùng bộ tách SentencePiece dựng trực tiếp, vì transformers 5 tách sai từ tiếng Việt (`quán` → `▁qu` `án`).
- **Chẩn đoán** (`diagnose`, bước T1): hoán vị từng họ đặc trưng trên holdout, đo thay đổi FPR, recall, AP ở ngưỡng của mô hình đọc họ đó: `text_<tiền tố>`, `surface`, `time` trên kết luận nội dung; `user`, `place`, `duplicate`, `semantic` trên điểm hành vi. Kèm khoảng tin cậy 95% bootstrap cho nội dung, hành vi, điểm kết hợp và từng bộ văn bản đơn lẻ, cùng số tin rác bị nội dung bỏ sót mà khuyến cáo bắt được và số tin hợp lệ bị khuyến cáo.
- Holdout nên dùng `v9/holdout/sonnet_1000_v3meta.csv` (thêm `--history data/v2/inputs.csv` để phát lại 24 giờ cuối của v2): nhãn FLOOD theo quy tắc v2 (từ 5 tin trong 30 phút), thời gian ngay sau v2 với mật độ như v2, đủ GPS, 93% tin thuộc người gửi đã có trong v2 ([file 13 § 9.2](docs/nghien-cuu/13-de-xuat-tang-van-ban-va-hop-nhat.md)). `sonnet_1000.csv` cũ tính cả đợt 3–4 tin là FLOOD.
- `vinai/phobert-*` bị khóa trên Hugging Face: chấp nhận điều khoản rồi đặt `HF_TOKEN`, hoặc `--text-option phobert:model_name=bkai-foundation-models/vietnamese-bi-encoder`. `uitnlp/visobert` chỉ cho phép dùng nghiên cứu.
- Trọng số nằm trong `model.joblib` (≈0,5 GB mỗi bộ B2), nạp lại không cần mạng. `predict` và `diagnose` cũng phải chạy với `--group neural`, và mặc định chạy phần neural trên CPU (`--device cuda` để dùng GPU). `bash run.sh` chỉ dùng TF-IDF.
- `model.joblib` tạo trước bản này không nạp được với mã mới: bản V9 (cột `text_margin`, `group_p*`) và bản V10 đầu gộp nội dung với hành vi trong một cây. Cần học lại.

## Kiến trúc

```
tin báo ─► chuẩn hóa: view_norm (chữ thường, B1 + hành vi), view_raw (giữ hoa, B2, B3)

  NỘI DUNG (chỉ chính tin)
  ├─► B1 TF-IDF ─► logit rác, 9 nhóm, nhóm max, 5 loại rác   (tfidf_*, 16 cột) ┐
  ├─► B2 ViSoBERT/PhoBERT đa nhiệm ─► như trên + entropy nhóm   (nn_*, 17 cột)  ├─► cây nội dung ─► Platt ─► ngưỡng ─► is_spam
  └─► 5 thống kê: độ dài, đa dạng ký tự, chữ số, giờ (sin, cos)                 ┘                           │      nhóm, loại rác
                                                                                                             ▼
  HÀNH VI (chỉ bối cảnh)                                                                              khuyến cáo
  ├─► kho hành vi: người gửi, văn bản trùng, khuôn mẫu, 300 m (21 đặc trưng)   ┐                    (advisory.level
  └─► B3 vector nghĩa int8 ─► tin cùng nghĩa trong kho (sem_*, 4 cột)           ├─► cây hành vi ─► Platt ─► ngưỡng ─► + reasons)
                                                                                ┘
  kho ◄── ghi tin, cờ B1 (chỉ cho luật cảnh báo) và kết luận nội dung ──► hồ sơ người gửi + user_alert
```

Hai cây học trên cùng các lát thời gian nhưng không đọc cột của nhau. Bốn cột `*_text_flag_*` (số tin trước đó bị B1 nghi rác) vẫn được kho tính, nhưng không đưa vào cây nào. Lý do: trên holdout, một lần B1 báo nhầm làm mọi tin sau của cùng người gửi bị khuyến cáo (30/815 tin hợp lệ). Bỏ bốn cột này thì còn 8/815, đúng trần 1% đã chọn ([file 13 § 9](docs/nghien-cuu/13-de-xuat-tang-van-ban-va-hop-nhat.md)).

| Mô-đun | Việc |
|---|---|
| [data.py](antispam/data.py) | Đọc CSV hoặc JSON, chuẩn hóa NFC, giờ ISO hoặc Unix (không múi giờ thì hiểu là giờ Việt Nam), kiểm tra nhãn. Giữ hai bản văn bản: `text` (chữ thường) và `text_raw` (giữ hoa) |
| [vn.py](antispam/vn.py) | Bỏ dấu, bỏ dấu ngẫu nhiên để tăng cường dữ liệu, tỉ lệ từ có dấu, tỉ lệ chữ hoa |
| [text.py](antispam/text.py) | B1: một bộ TF-IDF dùng chung, logistic cho rác, một-với-còn-lại cho 9 nhóm, logistic đa lớp cho 5 loại rác |
| [neural.py](antispam/neural.py) | B2 transformer đa nhiệm, SetFit, B3 `SemanticEncoder`, bảng `BACKENDS`. Mọi bộ có `outputs(rows) → {tiền_tố_cột: mảng}` |
| [behavior.py](antispam/behavior.py) | Kho hành vi chỉ nhìn quá khứ. Cửa sổ `w` gồm các tin trước đó có `t − w ≤ ts ≤ t`, không tính tin hiện tại. Tin trước trong cùng giây được đếm nhờ `seq` |
| [model.py](antispam/model.py) | Cây nội dung (chỉ cột văn bản: 16 với B1, 33 với B1 + B2, thêm 2 với `--style-stats`) quyết định `is_spam`. Cây hành vi (14 cột, 18 với B3; vị trí và thống kê văn bản không vào cây nào, xem `UNUSED_FEATURES`) cho `behavior.risk`. `advisory` ghép hai bên, lý do lấy từ đóng góp của cây hành vi. `Session` chấm theo lô hoặc theo luồng |
| [alerts.py](antispam/alerts.py) | Luật cảnh báo minh bạch, cần chỉnh lại trên dữ liệu thật |
| [training.py](antispam/training.py) | Chia theo thời gian: 25% khởi động (và PCA của B3), 25–70% học hai cây trên điểm văn bản ngoài mẫu của mọi bộ, 70–80% dừng sớm + hiệu chỉnh, 80–90% chọn ngưỡng nội dung, ngưỡng hành vi, nguồn nhóm và độ tin cậy nhóm, 90–100% kiểm thử. Báo AP từng lát, recall theo loại rác (có và không có khuyến cáo), lát không dấu, phần khuyến cáo thêm vào |
| [diagnose.py](antispam/diagnose.py) | Chẩn đoán holdout: hoán vị theo họ đặc trưng, bootstrap 95% |
| [evaluation.py](antispam/evaluation.py) | Ngưỡng cho recall cao nhất dưới trần FPR, chỉ số rác, macro-F1 và ma trận nhầm lẫn 9 nhóm |
| [v9/data](v9/data) | Bộ sinh dữ liệu mô phỏng có seed: 9 nhóm, 5 loại rác, 7 vai người gửi, tách họ câu giữa các phần |

"Bị nghi rác" trong hồ sơ là kết luận nội dung của chính hệ thống với các tin trước, chỉ dùng cho luật cảnh báo trong [alerts.py](antispam/alerts.py). Không cây nào đọc nó, nên không có vòng lặp khi học.

## Giới hạn

- Mọi số đo hiện có là trên **dữ liệu mô phỏng**. Bộ sinh dùng ngân hàng câu có giới hạn, nên điểm cao hơn nhiều so với tin thật. Cần tập kiểm thử tin thật do người gán theo hướng dẫn.
- Ngưỡng cảnh báo, trần báo nhầm 1% và độ tin cậy nhóm 90% là giá trị khởi đầu.
- Kho hành vi chạy trong bộ nhớ một tiến trình, giữ 24 giờ và tối đa 200.000 tin. Bản Redis cho nhiều máy chưa làm.
- Kết quả đo đầu tiên và những chỗ khác với đề xuất ghi ở [file 13 § 8](docs/nghien-cuu/13-de-xuat-tang-van-ban-va-hop-nhat.md#8-trạng-thái-triển-khai-16122026).
