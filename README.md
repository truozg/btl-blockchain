# Khảo sát ảnh hưởng của quy mô tổ chức phi tập trung

*Investigating the Impact of Organizational Size on Decentralized Autonomous Organizations*

Bài tập lớn chủ đề 4. Phương pháp chính là mô hình dựa trên tác nhân (Agent-Based Modeling, ABM). Giai đoạn 1 xác định phạm vi và kiểm tra liệu dữ liệu biểu quyết công khai có đủ để hiệu chỉnh và kiểm định mô hình hay không.

- [Phạm vi, tiêu chí chọn DAO và phân công giai đoạn 1](docs/giai-doan-1.md)
- [Nhật ký nguồn và kết quả kiểm tra](docs/kiem-chung-nguon.md)
- [Từ điển dữ liệu thí điểm và quy trình đối chiếu](docs/du-lieu-thi-diem.md)

## Tái lập thí điểm

Chạy từ gốc repo bằng Python 3.10+ và `curl`. Công cụ thí điểm dùng thư viện chuẩn Python. Đã chạy trên Python 3.12.14.

```bash
python3 -m unittest discover -s tests -v
python3 scripts/snapshot_pilot.py --out "data/runs/pilot-$(date -u +%Y%m%dT%H%M%SZ)"
```

Truyền `--spaces ens.eth` để giới hạn một DAO nếu cần chẩn đoán. Mỗi lần chạy cần thư mục đích mới. Công cụ lưu truy vấn và biến, byte phản hồi nếu nhận được, SHA-256, thời gian UTC, trạng thái truyền tải và nhật ký phân trang. `summary.json` ghi số đề xuất đóng có thời điểm bắt đầu trong từng năm và kiểm tra phiếu của tối đa hai đề xuất mỗi năm trên mỗi DAO. Mã thoát 1 có nghĩa ít nhất một ứng viên chưa hoàn tất đọc API. Trạng thái `API_READ_COMPLETED` chỉ xác nhận đã đọc các lát dữ liệu thí điểm. Đối chiếu nguồn công khai và quyết định chọn DAO thực hiện riêng.

`data/runs/` được bỏ qua bởi Git. Khi có dữ liệu hợp lệ, chuyển bản gốc bất biến và nhật ký lên Drive của nhóm, ghi liên kết và SHA-256 trong tài liệu nguồn. Báo cáo lỗi mạng hiện có tại [nhật ký truy vấn ngày 25/11/2026](docs/evidence/snapshot-proxy-20261125.jsonl).

## Thiết lập đầy đủ và kiểm thử

Môi trường đã kiểm là Linux x86_64, Python 3.12, Node với npm, Foundry 1.5.1, Solidity 0.8.30. Script cài môi trường Python theo danh sách đã ghim và xác minh SHA-256 của solc.

```bash
bash scripts/setup_local.sh
.venv/bin/python -m unittest discover -s tests -v
(cd chain && ../.tools/bin/forge test --offline --use ../.tools/bin/solc -vv)
.venv/bin/python scripts/anvil_benchmark.py --out "data/runs/anvil-$(date -u +%Y%m%dT%H%M%SZ)"
```

Benchmark tự mở và dừng Anvil ở loopback. Nó dùng tài khoản local do Anvil sinh, không ghi khóa. Nếu cổng 18545 đã dùng, chọn cổng khác qua `--port`. Đọc kết quả của lần chạy đã kiểm ở [CSV](deliverables/anvil/gas.csv), [receipts](deliverables/anvil/receipts.jsonl.gz) và [manifest](deliverables/anvil/manifest.json). Chạy lại cho kết quả logic tương đương. Mã giao dịch có thể thay đổi theo timestamp. Mạng thực và tiền thật nằm ngoài môi trường demo.

## Dữ liệu và ABM sau khi xác minh nguồn

Sau khi kiểm pilot và chọn đúng space, lập `review.json` với các khóa `space_id`, `decision_reason` và `public_checks`. Trong `public_checks` ghi URL, mốc kiểm UTC, những trường so sánh và kết quả thực. Dùng đúng ID trong hồ sơ thay cho biến `SPACE_ID`.

```bash
.venv/bin/python scripts/collect_snapshot.py --space "$SPACE_ID" --review review.json --out data/runs/raw
.venv/bin/python -m dao_abm.data --raw data/runs/raw --out data/runs/processed
.venv/bin/python -m dao_abm.experiment --processed data/runs/processed \
  --config configs/experiment.json --out data/runs/abm --allow-retained-timestamp
.venv/bin/python scripts/plot_abm.py --run data/runs/abm --out data/runs/abm-figures
```

Cờ timestamp giả định dùng thời điểm phiếu cuối còn lưu trong Snapshot. Chỉ dùng sau khi kiểm lịch sử sửa phiếu hoặc ghi rõ quyết định chuyển mục tiêu sang thời gian phiếu lưu lại. Công cụ từ chối bản raw thiếu dấu hoàn tất hay lệch checksum, hoặc số dòng phiếu lệch số phiếu API. Nếu tập kiểm định rỗng sau khi loại nhãn chưa đóng tại mốc chia, xem lại số lượng đề xuất và phạm vi, ghi quyết định kiểm toán trước khi hiệu chỉnh.

| Mô-đun | Đầu vào → đầu ra và cách kiểm |
|---|---|
| `scripts/collect_snapshot.py` | Hồ sơ chọn DAO → raw có manifest và thống kê phiếu. Dùng pilot để chẩn đoán quyền mạng và schema. |
| `dao_abm.data` | Raw đã xác minh → cohort, tác nhân, phiếu, đề xuất và đồng thuận dạng bảng. Kiểm checksum, quan hệ, trạng thái và mốc thời gian. Quy tắc ở [từ điển dữ liệu](docs/du-lieu-thi-diem.md). |
| `dao_abm.model` | Tập nguy cơ và hệ số → hazard logistic và quỹ đạo đồng thời Mesa. Kiểm hệ số hữu hạn, F trễ một kỳ, chống phiếu lặp. |
| `dao_abm.experiment` | Cohort theo thời gian và cấu hình → validation/test, replications và tổng hợp kịch bản. Kiểm tách thời gian, điều kiện đủ nhãn, làm tròn quorum và lần không đạt. |
| `chain/`, `scripts/anvil_benchmark.py` | Danh sách địa chỉ local và phiếu kịch bản → receipt, Gas và kết quả đối chiếu. Forge kiểm deadline, quyền tham gia, hòa phiếu và kết quả. |
| `scripts/plot_abm.py` | Lượt ABM đã hoàn tất → biểu đồ kết quả mô phỏng và khoảng bất định. Cần manifest và CSV từ cùng lượt. |

[Xem đặc tả ODD và công thức](docs/odd.md) · [Demo và phản biện](docs/phan-bien.md) · [Trạng thái toàn dự án](docs/trang-thai.md)

## Báo cáo và slide

Báo cáo và slide hiện chứa phương pháp cùng kết quả đã xác thực trên Anvil. Phần thực nghiệm hành vi DAO ghi trạng thái chờ dữ liệu. Tái tạo hai tệp và biểu đồ Gas từ lượt kiểm thử đã lưu bằng `.venv/bin/python scripts/build_deliverables.py`.
