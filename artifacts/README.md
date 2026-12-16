# Dữ liệu và kết quả đã chạy

Mọi tập dưới đây là **dữ liệu mô phỏng** hoặc do mô hình viết, không có tin thật.

| Thư mục | Nội dung | Tạo lại |
|---|---|---|
| `v9/` | 120.000 tin mô phỏng (`inputs.csv`, `labels.csv`, `audit.csv`, `dataset.json`) và lần học chính `run/` | `python -m v9.data.prepare --out artifacts/v9`, rồi `python -m v9.evaluate` |
| `v9-mid/` | 20.000 tin, 60 ngày; nghiên cứu SetFit `study/study.json`; hai lần học toàn hệ thống `run-tfidf/`, `run-hybrid-bkai/` | `python -m v9.data.prepare --n 20000 --days 60 --out artifacts/v9-mid`, rồi `python -m v9.setfit_study --data artifacts/v9-mid` |
| `v9-small/` | 6.000 tin để chạy thử P4 trên CPU: `tfidf/`, `setfit/`, `phobert/`, `phobert-prior/` | `python -m v9.data.prepare --n 6000 --out artifacts/v9-small` |
| `holdout/` | Kết quả chấm bộ 1.000 tin độc lập `v9/holdout/sonnet_1000.csv`: `holdout.json` và các tin bị chấm sai theo từng mô hình | `python -m v9.holdout_eval` (xem đầu tệp) |

- `inputs.csv` chứa 5 trường đầu vào.
- `labels.csv` chứa nhãn, theo cùng thứ tự dòng với `inputs.csv`.
- `audit.csv` ghi nguồn gốc từng tin: họ câu, người gửi giả lập, đợt gửi hàng loạt.

## Bản nháp của bộ 1.000 tin

`v9/holdout/sonnet_drafts/` là bản nháp tay mà tác tử Sonnet viết trước khi ghép thành CSV. `build.py` chỉ gán thời gian, tọa độ và userid cho các câu đó.

## Không có trong repo

Bốn model sau nặng 415–483 MB mỗi tệp, vượt giới hạn 100 MB/tệp của GitHub:

- `v9-mid/run-hybrid-bkai/model.joblib`
- `v9-small/setfit/model.joblib`
- `v9-small/phobert/model.joblib`
- `v9-small/phobert-prior/model.joblib`

Phần lớn dung lượng là thân transformer được đóng gói kèm. Thân này tải lại được từ Hugging Face. Để tạo lại một model, học lại trên đúng thư mục dữ liệu với tùy chọn `--text` tương ứng; `metrics.json` của từng lần ghi đủ tham số.
