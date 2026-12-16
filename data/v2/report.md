# Báo cáo đóng băng bộ dữ liệu V10 · phiên bản v2 (`data/v2`)

## 1. Thông tin phiên bản & nguồn gốc (E1, E3)
- Phiên bản catalog: `v2.0` (24 cách diễn đạt/hành vi, 150 hành vi, 73 loại cơ sở, ≥ 400 mẫu rác, ≥ 100 tình huống ngoài phạm vi)
- Seed sinh kế hoạch: `20260710` | Seed sinh văn bản: `20260711`
- Tổng số bản ghi: **120,000** (Hợp lệ: **96,000** — 80.00%; Rác: **24,000** — 20.00%; Ngoài phạm vi: **2,400**)
- Nguồn văn bản (`author`): `script-v2` (100% ghi đúng nguồn gốc)
- Trạng thái duyệt (`review_status`): `UNREVIEWED` (đã xuất mẫu phân tầng 1.000 tin tại `data/review/relabel_sample_1000.csv` cho bước E2 và 300 tin tại `data/review/naturalness_300.csv` cho bước G3)

## 2. Phân bố nhãn
### Loại rác (`spam_type`)
- `ADVERTISING`: 5,247 (21.86%)
- `FLOOD`: 7,072 (29.47%)
- `HARASSMENT`: 3,725 (15.52%)
- `NONSENSE`: 4,232 (17.63%)
- `PRANK`: 3,724 (15.52%)

### 9 nhóm vi phạm (`category` chính)
- Nhóm `1`: 10,552 (10.99%)
- Nhóm `2`: 9,156 (9.54%)
- Nhóm `3`: 12,160 (12.67%)
- Nhóm `4`: 10,159 (10.58%)
- Nhóm `5`: 12,770 (13.30%)
- Nhóm `6`: 8,442 (8.79%)
- Nhóm `7`: 13,220 (13.77%)
- Nhóm `8`: 8,910 (9.28%)
- Nhóm `9`: 10,631 (11.07%)

## 3. Bảng kiểm định G1–G9 và 08
| Phép kiểm | Kết quả | Giá trị đo được |
|---|---|---|
| Per-record errors == 0 | ĐẠT | 0 |
| antispam.data.load_csv passes 120k rows | ĐẠT | PASS |
| E1: Honest author='script-v2' & UNREVIEWED | ĐẠT | authors={'script-v2': 120000}, review={'UNREVIEWED': 120000} |
| G1: Valid evidence >= 98% | ĐẠT | 100.00% |
| G2: Dangling ending words == 0 | ĐẠT | 0 |
| G3: Broken time/OOS/abbrev glitches == 0 | ĐẠT | 0 |
| G4: Shallow tree AP <= 0.40 & AUC <= 0.68 | ĐẠT | AP=0.2826, AUC=0.6562 |
| G4: Shallow tree category acc <= 30% | ĐẠT | 17.07% |
| G5: No non-spam word (>=200) w/ spam prec > 97% | CHƯA ĐẠT | 4 ([('gon', 851, 100.0), ('ngon', 442, 100.0), ('hap', 366, 100.0), ('phieu', 364, 100.0)]) |
| G6: Connector -> multi-label prec <= 70% | ĐẠT | 61.21% (16403/26800) |
| G7: FLOOD >= 800 eps (5-6/7-10/11-30) & 0 bad | ĐẠT | tot=820 (287/287/246), bad=0 |
| G7: Valid 4-msg HN05 eps >= 300 & 0 valid leak | ĐẠT | 4-msg=320, valid_leak=0 |
| G8: Last 10% valid seen phrase_id <= 80% | ĐẠT | 54.43% |
| G9: Multi-msg users w/ both labels in 5-10% | ĐẠT | 7.62% |
| B6: Phone/link pos START/MID/END >= 20% each | ĐẠT | S=39.3%, M=28.2%, E=32.5% |
| Spam rate 20% ± 2% | ĐẠT | 20.00% |
| All 150 behaviours >= 40 & 73/73 est types | ĐẠT | behavs=150 (min=545), ests=73 |
| Vocab size >= 8,000 words | CHƯA ĐẠT | 6,414 |
| Unique non-FLOOD spam frames >= 90% | ĐẠT | 90.6% |

## 4. Phép đo mô hình (G10)
- Tập kiểm tra độc lập đã được gán lại theo ngưỡng 5 tin tại `v9/holdout/sonnet_1000_flood5.csv` (A3: 17 tin thuộc 5 đợt 3–4 tin chuyển sang hợp lệ, gồm `7e142114` "Cầm đồ lãi cao!!!" → hợp lệ nhóm 6; 10 tin thuộc 2 đợt 5 tin giữ `FLOOD`).
- Lệnh chạy huấn luyện và đo G10 trên môi trường có `uv`/ML:
```bash
python -m antispam train --csv data/v2/inputs.csv --labels data/v2/labels.csv --out artifacts/v10-v2 --kind synthetic_v10 --ablate
python -m v9.holdout_eval --csv v9/holdout/sonnet_1000_flood5.csv --model v2=artifacts/v10-v2/model.joblib --out artifacts/v10-v2/holdout
```
- Mục tiêu G10: Nội bộ đúng nhóm ≥ 92%; Độc lập báo nhầm ≤ 5%, bắt rác ≥ 85%, bắt FLOOD ≥ 80%, đúng nhóm ≥ 78%.

## 5. Mã băm SHA-256
- `dataset.csv`: `b9239c90ddcf7257e3ea2a052c0375a5a1bf195f5e74fe5d49660181b30001f7`
- `inputs.csv`: `8456b0dce34036567b343dc985a2e20ef66e9200456cdf29de8c018420829b9d`
- `labels.csv`: `5abf7757f59f35693451b04bb9b213366c09941475217be025901e614ab842b7`
