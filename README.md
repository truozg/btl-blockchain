# Khảo sát ảnh hưởng của quy mô DAO bằng ABM

Bài tập lớn nghiên cứu sự tham gia của địa chỉ từng hoạt động trong các đề xuất ENS có ID Snapshot liên kết trong tài liệu chính thức. Mẫu gồm 39 đề xuất lịch sử và đích, 13.649 phiếu, trong đó có 27 đề xuất đích năm 2024–2025 và lịch sử từ 2023. [Gói nghiên cứu](deliverables/research/) có dữ liệu, hồ sơ đối chiếu và kết quả ngoại tuyến ngày 27/11/2026.

## Đọc trước

- [ODD](docs/odd.md), [trạng thái](docs/trang-thai.md), [demo](docs/phan-bien.md), [quyết định chọn ENS](docs/ens-data-selection.json), [đối chiếu ID](docs/ens-proposal-review.json).
- [Kiểm chất lượng](deliverables/research/audit/quality.json) và [metric dự báo](deliverables/research/evaluation/metrics.csv).

## Kết quả cần hiểu

M1 được validation chọn cho cấu hình chính W180/B12. Tỷ lệ trung bình M1 khoảng 24% khi tăng N từ 20 lên 1000, SD giảm từ 10,29 xuống 1,43 điểm phần trăm. Xác suất đạt ngưỡng 20% tăng từ 69,9% lên 99,7%; ngưỡng 30% giảm từ 32,9% xuống 0/1000 lượt đạt. Đây là kết quả có điều kiện trên luật và hệ số fit.

Khoảng Monte Carlo của chênh lệch trung bình chứa 0, chưa chứng minh hai mức bằng nhau. M1 tại N1000 có trung bình 48,72% với W90 và 54,14% với W60; đổi W đổi cả H và hồ sơ hoạt động. Mức 24% và chiều giảm của ngưỡng 30% chỉ thuộc W180 chính. Lệnh vẽ ở phần tái lập xuất hình độ nhạy M1. N chỉ thay số tác nhân trong luật cố định, chưa thay động cơ/chi phí hoặc chứng minh nhân quả ngoài đời.

Trên sáu proposal test, MAE tỷ lệ cuối kỳ của baseline, M0, M1 lần lượt là 22,53, 11,85 và 13,79 điểm phần trăm. M0 tốt hơn M1 trên test; lựa chọn M1 vẫn giữ theo validation để tránh chọn lại bằng test. Các giới hạn gồm mẫu nhỏ, nhãn ngưỡng một phía, phiếu sửa, địa chỉ ngoài H và ngoại suy N.

Lượt Gnosis trước đó lấy toàn bộ bản ghi đóng, có 14/37 tiêu đề quảng bá lặp lại. Nó được giữ riêng trong [gói thăm dò](deliverables/research-gnosis-space-audit/) và [kiểm nội dung](docs/gnosis-content-audit.json). Mẫu ENS chỉ dùng ID có liên kết tài liệu; bản ghi không có liên kết chưa bị kết luận là spam. W180 được chọn trước fit vì W90 có H rỗng. Cấu hình chính có 16 train, 5 validation, 6 test.

## Chạy trên Windows

Cần Python 3.12+ và curl để dùng đúng requirements đã ghim. Dùng đường dẫn Python cài trên máy nếu lệnh `python` chưa trỏ đúng.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_local.ps1 -Python python
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe scripts/demo.py
```

Demo dùng hệ số và hồ sơ train đã lưu, chạy 20 tác nhân và giải thích từng kỳ. Đổi `--n 5` để theo dõi ít tác nhân hơn. Nguồn được kiểm bằng checksum.

## Đọc và tái lập kết quả

`raw.zip` giữ 51 đề xuất raw và phiếu. `proposal-review.json` và `source-documents.zip` nối 39 ID được chọn tới tài liệu ENS đã ghim commit. `processed/` chứa bảng dẫn xuất. `run/` có hệ số, split ID và 216.000 dòng thống kê ba ngưỡng từ 72.000 quỹ đạo. `evaluation/` có sai số và chênh lệch trung bình, xác suất, SD. `package.json` kiểm cả gói; Git giữ nguyên byte của bằng chứng.

```powershell
.venv/Scripts/python.exe -m dao_abm.experiment --processed deliverables/research/processed --config configs/experiment.json --out data/runs/abm-rerun --allow-retained-timestamp
.venv/Scripts/python.exe scripts/evaluate_abm.py --run data/runs/abm-rerun --out data/runs/evaluation-rerun
.venv/Scripts/python.exe scripts/plot_abm.py --run data/runs/abm-rerun --processed deliverables/research/processed --out data/runs/figures-rerun
```

Mỗi lượt dùng thư mục mới. Cờ timestamp xác nhận thời điểm phiếu còn lưu. W90/60 giữ mốc chia W180 và có một số cohort rỗng, common_test dùng giao ID hợp lệ. Seed/quy tắc được khóa trong cấu hình. Mã vẽ xuất cả abm-sensitivity-m0.png và abm-sensitivity-m1.png; abm-sensitivity.png giữ M0 để tương thích. Mã đánh giá từ chối lượt dừng sớm hoặc thiếu cặp, không cắt ngầm số lần lặp khi tính khoảng so sánh.

Muốn dựng processed, giải nén raw.zip và chạy `python -m dao_abm.data --raw <raw-dir> --proposal-review deliverables/research/proposal-review.json --out <processed-dir>`. Thu dữ liệu mới bằng `scripts/collect_snapshot.py --space ens.eth --history-year 2023 --target-year 2024 --review docs/ens-data-selection.json --out <new-raw-dir>`. Nguồn mới cần kiểm chất lượng, đối chiếu ID và ghi mốc mới.

## Blockchain local

Cần Node/npm để cài Foundry Windows. Script cài vào `.tools` và kiểm SHA-256 compiler từ danh sách chính thức.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_chain.ps1
.tools/bin/forge.exe test --root chain --use .tools/solc.exe -vv
.venv/Scripts/python.exe scripts/replay_abm.py --run deliverables/research/run --processed deliverables/research/processed --out data/runs/replay-rerun
.venv/Scripts/python.exe scripts/anvil_benchmark.py --out data/runs/anvil-rerun
```

Replay mở/dừng Anvil loopback, phát lại sự tham gia ABM, gán yes/no theo kịch bản và lưu receipt. Lượt ENS có 5/20 người tham gia, đủ ngưỡng 4 phiếu, kết quả Python/Solidity khớp. Benchmark tại [anvil-current](deliverables/research/anvil-current/) có 12 kịch bản và 701 receipt thành công. Dùng `--port` khác cho benchmark nếu cổng mặc định bận.

Linux/WSL dùng `bash scripts/setup_local.sh`, `.venv/bin/python` và đường dẫn Foundry tương ứng.

## Tạo báo cáo và biểu đồ

Dùng lượt mô phỏng đã lưu để chạy lại bước đánh giá và vẽ biểu đồ mà không cần mô phỏng lại.

```powershell
.venv/Scripts/python.exe scripts/evaluate_abm.py --run deliverables/research/run --out data/runs/evaluation-saved
.venv/Scripts/python.exe scripts/plot_abm.py --run deliverables/research/run --processed deliverables/research/processed --out data/runs/figures-saved
.venv/Scripts/python.exe scripts/build_research_report.py --out data/runs/report-saved
```

Lệnh tạo báo cáo lưu bản Word, hướng dẫn và biểu đồ độ nhạy M1 vào `data/runs/report-saved`. `scripts/build_presentation_script.py` tạo kịch bản thuyết trình. Khi dùng dữ liệu khác, cần viết lại diễn giải.
