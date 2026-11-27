# Khảo sát ảnh hưởng của quy mô DAO bằng ABM

Bài tập lớn nghiên cứu sự tham gia của địa chỉ từng hoạt động trong GnosisDAO. Dữ liệu gồm 137 đề xuất và 5.721 bản ghi phiếu trong 2024–2025. [Gói nghiên cứu](deliverables/research/) chứa dữ liệu và kết quả ngoại tuyến của lượt 27/11/2026.

## Đọc trước

- [Báo cáo](deliverables/bao-cao.docx) gồm bốn phần theo đề bài.
- [Giải thích để bảo vệ](deliverables/Giai-thich-mo-hinh-ABM-va-ket-qua-DAO.docx) có ví dụ năm tác nhân và câu hỏi thường gặp.
- [ODD](docs/odd.md), [trạng thái](docs/trang-thai.md), [demo](docs/phan-bien.md), [quyết định chọn DAO](docs/data-selection.json).
- [Kiểm chất lượng](deliverables/research/audit/quality.json) và [metric dự báo](deliverables/research/evaluation/metrics.csv).

Slide được làm riêng ở đợt sau theo yêu cầu nhóm. Tài liệu giai đoạn 1 và bản phân tích đề cũ được giữ làm hồ sơ lịch sử.

## Kết quả cần hiểu

M0 được validation chọn trong sáu thiết kế. Ở W90/B12, tỷ lệ trung bình M0 khoảng 28% khi tăng N từ 20 lên 1000, trong khi SD giảm từ 10,24 xuống 1,45 điểm phần trăm. Xác suất đạt ngưỡng 20% tăng từ 82,8% lên 100%; ngưỡng 30% giảm từ 49,6% xuống 7,5%. Đây là kết quả mô phỏng có điều kiện trên luật hành vi và hệ số đã fit.

Trên tám proposal test, MAE tỷ lệ cuối kỳ của baseline, M0, M1 lần lượt là 10,72, 13,51 và 17,08 điểm phần trăm. Baseline dự báo tốt hơn trong mẫu này. Bài giới hạn kết luận dự báo và dùng đối chứng giải tích để kiểm cơ chế quy mô. Các giới hạn gồm phiếu sửa, mẫu nhỏ, địa chỉ ngoài H, 10 bản ghi voting power pending và ngoại suy N được nêu trong báo cáo.

## Chạy trên Windows

Cần Python 3.10+ và curl. Dùng đường dẫn Python cài trên máy nếu lệnh `python` chưa trỏ đúng.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_local.ps1 -Python python
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe scripts/demo.py
```

Demo dùng hệ số và hồ sơ train đã lưu, chạy 20 tác nhân và giải thích từng kỳ. Đổi `--n 5` để theo dõi ít tác nhân hơn. Nguồn được kiểm bằng checksum.

## Đọc và tái lập kết quả

`deliverables/research/raw.zip` chứa phản hồi API, truy vấn, nhật ký và complete.json. `processed/` chứa bảng dẫn xuất, `run/` có hệ số, ID chia tập và 216.000 dòng thống kê ba ngưỡng từ 72.000 quỹ đạo kịch bản. `evaluation/` có sai số và chênh lệch quy mô. `package.json` kiểm checksum cả gói, `run/manifest.json` kiểm output mô phỏng.

```powershell
.venv/Scripts/python.exe -m dao_abm.experiment --processed deliverables/research/processed --config configs/experiment.json --out data/runs/abm-rerun --allow-retained-timestamp
.venv/Scripts/python.exe scripts/evaluate_abm.py --run data/runs/abm-rerun --out data/runs/evaluation-rerun
.venv/Scripts/python.exe scripts/plot_abm.py --run data/runs/abm-rerun --processed deliverables/research/processed --out data/runs/figures-rerun
```

Mỗi lượt dùng thư mục mới. Cờ timestamp xác nhận mô hình hóa thời điểm phiếu còn lưu. Seed và quy tắc được khóa trong cấu hình. W60/180 giữ cùng mốc chia, common_test dùng giao ID hợp lệ.

Muốn dựng processed, giải nén raw.zip và chạy `python -m dao_abm.data --raw <raw-dir> --out <processed-dir>`. Thu dữ liệu mới bằng `scripts/collect_snapshot.py --space gnosis.eth --review docs/data-selection.json --out <new-raw-dir>`. Nguồn mới cần kiểm chất lượng và ghi mốc thu thập mới.

## Blockchain local

Cần Node/npm để cài Foundry Windows. Script cài vào `.tools` và kiểm SHA-256 compiler từ danh sách chính thức.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_chain.ps1
.tools/bin/forge.exe test --root chain --use .tools/solc.exe -vv
.venv/Scripts/python.exe scripts/replay_abm.py --run deliverables/research/run --processed deliverables/research/processed --out data/runs/replay-rerun
.venv/Scripts/python.exe scripts/anvil_benchmark.py --out data/runs/anvil-rerun
```

Replay mở/dừng Anvil loopback, phát lại sự tham gia do ABM sinh ra, gán yes/no theo kịch bản và lưu receipt. Lượt hiện tại có 2/20 người tham gia, dưới ngưỡng 4 phiếu, kết quả Python/Solidity khớp. Benchmark chạy lại tại [anvil-current](deliverables/research/anvil-current/) có 12 kịch bản và 701 receipt thành công. Dùng `--port` khác cho benchmark nếu cổng mặc định bận.

Linux/WSL dùng `bash scripts/setup_local.sh`, `.venv/bin/python` và đường dẫn Foundry tương ứng.

## Báo cáo viết và đóng góp nhóm

`scripts/build_research_report.py` tạo hai tài liệu Word của lượt đã lưu và không tạo slide. Khi dùng dữ liệu khác, cần viết lại diễn giải theo kết quả mới. `build_deliverables.py` thuộc bản tiến độ cũ.

[Nhật ký đóng góp](docs/nhat-ky-dong-gop.md) dùng ghi công việc thật. Drive và quyền xem phải kiểm trên thư mục thực tế. Nhóm cần diễn tập bằng lời của mình.
