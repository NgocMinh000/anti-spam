# Báo cáo đóng băng bộ dữ liệu V10 (`data/v1`)

## 1. Tổng quan
- Tổng số bản ghi: **120,000** (khoảng thời gian `2026-01-01` → `2026-06-29`)
- Tin hợp lệ (`is_spam = 0`): **96,000** (80.00%)
- Tin rác (`is_spam = 1`): **24,000** (20.00%)
- Tin ngoài phạm vi (`out_of_scope = 1`): **2,400** (2.00%)
- Số `userid` duy nhất: **39,570** | Số tác giả: **8**
- Kiểm định `antispam.data.load_csv`: **ĐẠT**

## 2. Phân bố nhãn
### Loại rác (`spam_type`)
- `ADVERTISING`: 5,280 (22.00%)
- `FLOOD`: 6,720 (28.00%)
- `HARASSMENT`: 3,840 (16.00%)
- `NONSENSE`: 4,320 (18.00%)
- `PRANK`: 3,840 (16.00%)

### 9 nhóm vi phạm (`category` chính)
- Nhóm `1`: 10,507 (10.94%)
- Nhóm `2`: 9,246 (9.63%)
- Nhóm `3`: 12,148 (12.65%)
- Nhóm `4`: 10,140 (10.56%)
- Nhóm `5`: 12,714 (13.24%)
- Nhóm `6`: 8,340 (8.69%)
- Nhóm `7`: 13,312 (13.87%)
- Nhóm `8`: 8,759 (9.12%)
- Nhóm `9`: 10,834 (11.29%)

## 3. Bảng kết quả kiểm định (`08-kiem-dinh-va-chia.md`)
| Phép kiểm | Kết quả | Giá trị đo được |
|---|---|---|
| Per-record errors == 0 | ĐẠT | 0 |
| Chronological order (unsorted == 0) | ĐẠT | 0 |
| No verbatim 6-gram from 03 | ĐẠT | 0 |
| antispam.data.load_csv passes 120k rows | ĐẠT | PASS |
| Spam rate 20% ± 2% | ĐẠT | 20.00% |
| All 150 behaviours present & >= 40 each | ĐẠT | 150/150, min=560 |
| Largest behaviour <= 2% valid | ĐẠT | 1.01% |
| >= 60 est types with >= 50 valid | ĐẠT | 73/73 |
| Max cat share per est_type (n>=200) <= 80% | ĐẠT | 62.2% |
| Multi-label ~18% & 3-label >= 2% | ĐẠT | multi=18.8%, tri=2.8% |
| Distinct (primary, extra) pairs >= 30 | ĐẠT | 72 |
| Rule: has_phone => spam prec <= 65% | ĐẠT | 52.38% |
| Rule: has_link => spam prec <= 65% | ĐẠT | 51.78% |
| Rule: 3-6h spam ratio <= 1.6x | ĐẠT | 1.01x |
| Rule: karaoke => cat 3/7 <= 60% | ĐẠT | 42.09% |
| Rule: no_est => spam FPR>=10% or rec<=35% | ĐẠT | FPR=14.6%, rec=29.5% |
| Users with 1 msg: 35-45% | ĐẠT | 41.0% |
| Users with >= 10 msgs: 1-3% | ĐẠT | 2.78% |
| Multi-msg users with both labels >= 3% | ĐẠT | 33.1% |
| Valid msgs w/ >=5 msgs in prev 24h >= 2% | ĐẠT | 3.57% |
| Spam msgs from first-time user >= 40% | ĐẠT | 47.5% |
| Valid duplicate text <= 3% | ĐẠT | 2.06% |
| Vocab size >= 8,000 words | ĐẠT | 8,044 |
| Unique non-FLOOD spam frames >= 90% | ĐẠT | 90.9% |
| Top 3-word opening <= 3% | ĐẠT | 2.15% |
| Top 3-word closing <= 4% | ĐẠT | 1.39% |
| 50/50 chronological unseen words >= 5% | ĐẠT | 45.42% |
| Single-word max spam prec <= 97% | ĐẠT | 84.64% (example) |
| Single-word max cat prec <= 95% | ĐẠT | 94.65% (loa) |

## 4. AUC từng đặc trưng bề mặt
| Cột | AUC | Ngưỡng | Kết quả |
|---|---:|---:|---|
| `address_precision` | 0.6224 | ≤ 0.70 | ĐẠT |
| `mentions_time` | 0.6212 | ≤ 0.70 | ĐẠT |
| `mentions_establishment` | 0.5954 | ≤ 0.70 | ĐẠT |
| `location_relation` | 0.5688 | ≤ 0.58 | ĐẠT |
| `has_phone` | 0.5677 | ≤ 0.70 | ĐẠT |
| `length_bucket` | 0.5457 | ≤ 0.70 | ĐẠT |
| `has_link` | 0.5331 | ≤ 0.58 | ĐẠT |
| `hour` | 0.5275 | ≤ 0.58 | ĐẠT |
| `style_register` | 0.5272 | ≤ 0.58 | ĐẠT |
| `dow` | 0.5140 | ≤ 0.58 | ĐẠT |
| `region` | 0.5094 | ≤ 0.58 | ĐẠT |
| `author` | 0.5076 | ≤ 0.58 | ĐẠT |
| `style_case` | 0.5053 | ≤ 0.58 | ĐẠT |
| `has_emoji` | 0.5039 | ≤ 0.58 | ĐẠT |
| `style_abbrev` | 0.5036 | ≤ 0.58 | ĐẠT |
| `style_diacritics` | 0.5030 | ≤ 0.58 | ĐẠT |

## 5. Mã băm SHA-256
- `dataset.csv`: `3a1d9dcb36e0446c83089e217423b0e3da7ddf2c262024bc20f5cc8d93bb527d`
- `inputs.csv`: `87c16f9b7f568240b57163d5ccd227d7497878d7898dd04bbdf564288d26865b`
- `labels.csv`: `2e66637e03a006ff72191da2f63a4f46d84572695e776e2192fe028594943482`
