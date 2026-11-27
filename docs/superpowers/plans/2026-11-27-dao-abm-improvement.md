# Kế hoạch hoàn thiện ABM khảo sát quy mô DAO

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Thực hiện tuần tự trong phiên chính để giữ các quyết định dữ liệu và mô hình nhất quán.

**Goal:** Hoàn thiện bài tập lớn có mô hình đúng, kết quả trả lời chủ đề, tái lập được và nhóm tự giải thích được khi bảo vệ.

**Architecture:** Dùng pipeline Snapshot → dữ liệu chuẩn hóa → M0/M1 → kiểm định thời gian → thí nghiệm quy mô → báo cáo. Dùng Anvil để phát lại một vector ABM và giữ benchmark Gas hiện có. Một lượt nghiên cứu có manifest, seed và checksum làm nguồn chung cho mọi sản phẩm.

**Tech Stack:** Python 3.10+, Mesa 3.3.1, NumPy, pandas, SciPy, Matplotlib, Solidity 0.8.30, Foundry/Anvil 1.5.1. Hỗ trợ chạy trên Windows qua môi trường Python riêng và Foundry phù hợp hoặc WSL.

**Spec:** [Thiết kế](../specs/2026-11-27-dao-abm-design.md). Người dùng đã duyệt và cho phép triển khai. Theo cập nhật mới nhất, phần slide được thực hiện riêng ở đợt sau.

## Ràng buộc chung

- Mỗi thay đổi có lời giải thích, ví dụ số và cách kiểm chứng.
- N = 20, 50, 100, 250, 500, 1000. W chính = 90. B chính = 12. q = 10%, 20%, 30%.
- Lượt chính 1000 lần lặp cố định mỗi tổ hợp, seed gốc giữ 20251125. Thay đổi cấu hình tạo lượt mới.
- Chọn mô hình bằng MAE tỷ lệ, sau đó Brier 20%, hòa chọn M0. Chốt trước fit/test.
- Kết quả nghiên cứu và đầu vào demo đều phải có nhãn nguồn phù hợp.
- Giữ commit thật và quyền tác giả của mã tham khảo. Mỗi nhiệm vụ kỹ thuật hoàn tất có commit riêng sau kiểm tra. Việc push/chia sẻ tuân theo yêu cầu người dùng.

## Năm rủi ro phải kiểm

1. Phiếu sửa làm sai nghĩa thời gian. Nhiệm vụ 1 ghi quyết định timestamp, nhiệm vụ 2 kiểm nhãn thời gian.
2. H rỗng hoặc thiếu lịch sử tạo phép chia sai. Nhiệm vụ 2 giữ thống kê và loại đúng khỏi fit.
3. Mẫu nhỏ sau purge hoặc nhãn quorum một phía làm kiểm định yếu. Nhiệm vụ 1/3 báo số đếm và baseline.
4. Thay N tạo khác biệt do nhiễu hoặc làm tròn. Nhiệm vụ 3/4 đối chiếu giải tích và báo chênh lệch.
5. ABM và deadline hợp đồng khác nhau. Nhiệm vụ 5 kiểm cả phiếu kỳ cuối và lượt không đạt.

## Chuẩn bị đã thực hiện

- [x] Đọc mã, tài liệu, slide và yêu cầu giảng viên.
- [x] Chạy 11 test Python thành công ở lượt rà soát trước.
- [x] Đối chiếu checksum, 701 trạng thái receipt thành công và 12 dòng kịch bản Gas.
- [x] Đọc metadata Snapshot trực tiếp ngày 27/11 cho ba space. GnosisDAO có 37 proposal mở trong 2025, ENS 13, Arbitrum 55, trước lọc chất lượng.
- [x] Tải Mesa 3.3.1 và DAO Ecosystem Census về .tools/references, ghi commit và giấy phép trong thiết kế.
- [x] Tra danh mục skill chính thức. HTTP 403, chưa cài thêm skill.

## Nhiệm vụ 1. Chốt dữ liệu khả thi và môi trường tái lập

**Files:** sửa `README.md`, `docs/trang-thai.md`, `docs/kiem-chung-nguon.md`, `scripts/collect_snapshot.py`, `scripts/setup_local.sh` khi cần; thêm `scripts/setup_local.ps1` nếu dùng Python Windows; tạo `docs/data-selection.json` và `docs/evidence/planning-preflight-20261127.json`.

**Đầu vào:** metadata ở `data/runs/planning-preflight-20261127`, công cụ `Snapshot` hiện có, tài liệu chính thức của DAO.

**Đầu ra:** hồ sơ lựa chọn DAO, thư mục raw có complete.json/requests.jsonl/checksum, lệnh thiết lập thực sự chạy được trên máy hiện tại.

- [ ] Kiểm môi trường riêng bằng `python -m pip check`; xác minh phiên bản Mesa/SciPy và công cụ Foundry. Nếu dùng Windows thì dùng `.venv/Scripts/python.exe`, nếu WSL thì `.venv/bin/python`.
- [ ] Trước khi sửa collector, thêm test cụ thể khi gặp 429/lỗi tạm thời và khi request cuối thất bại. Kết quả mong đợi là retry có giới hạn, không tạo complete.json cho lượt lỗi. Bổ sung resume chỉ khi thời lượng thu thập thực tế cần.
- [ ] Kiểm một số proposal GnosisDAO trên nguồn công khai, ghi URL/mốc UTC/trường đối chiếu trong hồ sơ review hiện có.
- [ ] Thu phiếu GnosisDAO bằng `scripts/collect_snapshot.py --space gnosis.eth --review docs/data-selection.json --out data/runs/gnosis-raw-<run-id>`.
- [ ] Báo độ phủ tháng, loại phiếu, số dòng và số phiếu API, thiếu/trùng/ngoài hạn. Kiểm ý nghĩa thời điểm phiếu sửa theo schema/API và mẫu có thể đối chiếu.
- [ ] Đếm proposal hữu dụng mỗi phần thời gian sau dựng H và purge. Mục tiêu sàng lọc thực dụng là 15 train, 5 validation và 5 test, có event/non-event cho fit. Nếu chưa đạt, kiểm Arbitrum theo cùng quy trình, ghi lựa chọn trước fit và công khai giới hạn mẫu nhỏ.
- [ ] Ghi quyết định cuối về timestamp và chỉ số được diễn giải. Cập nhật trạng thái cũ có mốc thời gian, giữ nhật ký lỗi cũ làm lịch sử.
- [ ] Chạy `python -m unittest discover -s tests -p test_snapshot_pilot.py -v`. Kiểm complete.json và checksum raw, commit mã/tài liệu đã xác minh.

**Hoàn thành khi** có một bộ dữ liệu đủ kiểm, quyết định phạm vi minh bạch và lệnh chạy phù hợp với máy. Nếu dữ liệu không đủ, ghi bằng chứng và đề xuất hướng lý thuyết trước khi fit.

## Nhiệm vụ 2. Làm sạch dữ liệu và kiểm phép đo

**Files:** sửa `dao_abm/data.py`, `docs/du-lieu-thi-diem.md`; thêm `tests/test_data_quality.py`, `scripts/audit_data.py`.

**Giao diện:** giữ `prepare_cohorts` và schema cohort/agents hiện có. `scripts/audit_data.py --processed <dir> --out <dir>` tạo `quality.json` và `coverage.csv`, gồm số proposal, H rỗng, phiếu ngoài H, tần suất và các mốc thời gian. Timestamp basis/decision đi trong provenance.json.

- [ ] Viết test cho H rỗng, vote đúng end, ID trùng, checksum sai, vote ngoài lịch sử, proposal chồng mốc chia. H rỗng phải có trong thống kê và không đi vào fit tỷ lệ.
- [ ] Kiểm test hiện có đã bắt đúng trường hợp nào, chỉ thêm phần còn thiếu.
- [ ] Chạy test trước sửa khi có lỗi cụ thể, cập nhật xử lý để dữ liệu không hợp lệ bị từ chối với lý do đọc được.
- [ ] Chạy `python -m dao_abm.data --raw <raw> --out <processed>` và công cụ audit. Đối chiếu thủ công một cohort cùng 5 địa chỉ bằng raw.
- [ ] Ghi phạm vi đại diện và tỷ lệ phiếu ngoài H. Khi tỷ lệ ngoài H lớn, điều chỉnh cách diễn giải về nhóm quay lại thay vì tự nhận đại diện toàn DAO.
- [ ] Chạy `python -m unittest discover -s tests -v`, commit mã và báo cáo chất lượng nhỏ.

**Giải thích cho nhóm** dùng ví dụ ba proposal lịch sử và năm địa chỉ để tự tính H và a(i).

## Nhiệm vụ 3. Hoàn thiện mô hình cơ sở và kiểm định

**Files:** sửa `dao_abm/model.py`, `dao_abm/experiment.py`, `docs/odd.md`; thêm `tests/test_model_reference.py`, `tests/test_evaluation.py`, `scripts/evaluate_abm.py`.

**Giao diện:** thêm `m0_final_probabilities(activity, coefficients, bins) -> ndarray` ở model.py. Giữ `Participation.run() -> cumulative_counts`. Công cụ `evaluate_abm.py --run <dir> --out <dir>` đọc validation/test và tạo bảng metric, khoảng bất định theo proposal. `evaluation` xuất thêm observed/predicted quorum ở từng q và baseline_turnout dựa hoàn toàn vào train.

- [ ] Thêm test M0 có hazard 0,1 và B=2 cho xác suất cuối bằng 0,19. Kiểm từng hồ sơ bằng công thức và đối chiếu Monte Carlo với dung sai theo MCSE đã tính.
- [ ] Kiểm tăng N giữ kỳ vọng M0 và giảm phương sai trong trường hợp iid; danh sách hồ sơ cố định dùng công thức phương sai riêng. Test tham chiếu giải tích phải dùng seed cố định và dung sai có căn cứ.
- [ ] Thêm test baseline chỉ đọc train, chọn mô hình đúng thứ tự MAE/Brier/M0, và trường hợp mọi nhãn quorum đều bằng nhau vẫn báo cảnh báo diễn giải.
- [ ] Cập nhật quy tắc lựa chọn trong experiment.py, báo số proposal từng tập và những đề xuất bị purge. Lưu mốc chia từ W=90, tái dùng cho W khác. Test proposal chung giữ nguyên phần dữ liệu khi thay W.
- [ ] Fit M0/M1, xuất hệ số, MAE, path MAE và Brier theo q. Baseline chỉ đánh giá MAE tỷ lệ cuối kỳ. Đánh giá test sau khi khóa lựa chọn trên validation, báo sai số từng proposal.
- [ ] Khi test có ít nhất 10 proposal, có thể thêm bootstrap theo proposal 500 lần vào phụ lục cho sai số và chênh lệch M1−M0, ghi giới hạn phụ thuộc thời gian. Mẫu nhỏ hơn dùng bảng sai số từng proposal và nêu giới hạn.
- [ ] Viết kết luận mô hình nào được dữ liệu hỗ trợ. Nếu M1 yếu hơn, chọn M0 mà vẫn giữ so sánh cơ chế trong thảo luận.
- [ ] Chạy toàn bộ test Python, kiểm manifest hệ số/split IDs và commit.

**Giải thích cho nhóm** xác suất mỗi kỳ khác xác suất cả kỳ thế nào, vì sao cần đối chứng và vì sao kiểm thử code khác kiểm định dự báo.

## Nhiệm vụ 4. Chạy khảo sát quy mô và biểu đồ

**Files:** sửa `configs/experiment.json`, `dao_abm/experiment.py`, `scripts/plot_abm.py`; thêm `tests/test_experiment_outputs.py`.

**Giao diện:** cấu hình thêm `repeats: 1000`, `bins_sensitivity: [6,24]`, `sampling_sensitivity: ["equal_proposal"]`. Giữ trường cũ khi đọc cấu hình cũ và ghi chế độ dừng trong manifest. `scenario` nhận chế độ lấy hồ sơ, dùng cùng quỹ đạo cho ba q, trả replications/summary như hiện tại và trường MCSE rõ ràng. Tệp output có run ID và checksum.

- [ ] Test cấu hình cũ vẫn chạy chế độ cũ, cấu hình mới chạy đúng 1000 lượt. Test cùng quỹ đạo tính ba ngưỡng, trường hợp không đạt giữ nguyên mẫu số.
- [ ] Test cách lấy hồ sơ cân bằng theo proposal bằng xác suất trọng số đã biết. Định nghĩa xác suất hàng bằng 1/(số proposal × số địa chỉ của proposal).
- [ ] Thêm chế độ lặp cố định, giữ seed riêng cho hồ sơ và quyết định. Mỗi điều kiện có manifest ghi số lượt thực tế.
- [ ] Chạy lượt chính W=90, B=12, cả M0/M1 và sáu N. Chạy W=60/180 ở B=12, B=6/24 ở W=90, cùng kiểm lấy mẫu cân bằng proposal ở W=90/B=12. So sánh W trực tiếp trên giao ID hợp lệ và cùng mốc chia, lưu số bị loại mỗi cấu hình.
- [ ] Xuất min/median/max N quan sát trong train, đánh dấu các N kịch bản ngoài khoảng đó là ngoại suy.
- [ ] Xuất bảng chênh lệch N=1000 so với N=20 cho trung bình và SD tỷ lệ, cùng xác suất mỗi q. Ước lượng sai số chênh lệch từ các replicate ghép seed.
- [ ] Vẽ tỷ lệ trung bình, phân vị lượt mô phỏng, SD, xác suất quorum với Wilson, kiểm định dự báo và độ nhạy. Ghi nhãn rõ đơn vị, nguồn, tham số và ý nghĩa dải màu.
- [ ] Kiểm dữ liệu đầu vào các biểu đồ khớp manifest và có khoảng bất định hợp lệ. Test không cho vẽ khi thiếu tệp hoặc checksum lệch.
- [ ] Chạy test, mở hình để kiểm đọc được và commit.

**Hoàn thành khi** có kết quả trả lời cả ba câu hỏi, bao gồm trường hợp trung bình gần như không đổi. Biểu đồ thời gian chỉ đưa vào kết quả chính khi quyết định timestamp cho phép.

## Nhiệm vụ 5. Nối ABM với demo Blockchain

**Files:** sửa `scripts/anvil_benchmark.py` để tái sử dụng các hàm RPC; thêm `scripts/replay_abm.py`, `tests/test_replay_abm.py`; cập nhật `docs/phan-bien.md`. Hợp đồng `chain/src/DaoVote.sol` chỉ sửa khi tìm thấy lỗi cụ thể.

**Giao diện:** `replay_abm.py --run <dir> --n 20 --seed <seed> --out <dir>` xuất `ballots.json`, receipts và `comparison.json`. Vector lưu kỳ tham gia, địa chỉ local, lựa chọn kịch bản, checksum nguồn ABM và kết quả Python/Solidity.

- [ ] Test ánh xạ kỳ cuối vào trước deadline và trường hợp không ai tham gia. Test vector có cùng seed cho kết quả giống nhau.
- [ ] Sinh vector từ hệ số/hồ sơ đã khóa, gán lựa chọn yes/no bằng quy tắc kịch bản được ghi riêng, thực thi trên Anvil local.
- [ ] Đối chiếu counts, quorum, majority và finalized. Lưu đủ receipt với status, tx hash và Gas.
- [ ] Chạy `forge test` theo compiler/path đã kiểm ở nhiệm vụ 1, cùng kiểm thử Python cho replay. Ghi kết quả thực tế.
- [ ] Giữ benchmark Gas đã có làm đối chiếu lịch sử, chạy lại khi môi trường hỗ trợ và ghi rõ hai run. Commit.

**Giải thích cho nhóm** đâu là hành vi ABM sinh ra, đâu là lựa chọn đặt trước và hợp đồng kiểm điều gì.

## Nhiệm vụ 6. Viết bản nộp và tài liệu giúp nhóm hiểu

**Files:** sửa `scripts/build_deliverables.py`, `deliverables/bao-cao.docx`, `deliverables/thuyet-trinh.pptx`, `deliverables/Giai-thich-mo-hinh-ABM-va-ket-qua-DAO.docx`, `docs/phan-bien.md`, `docs/trang-thai.md`; thêm `docs/nhat-ky-dong-gop.md`.

**Đầu vào:** chỉ nhận manifest của lượt nghiên cứu hoàn tất và các bảng/hình đã kiểm. **Đầu ra:** báo cáo bốn phần, slide mục tiêu 4 phút, hướng dẫn demo riêng và tài liệu học mô hình.

- [ ] Cập nhật bộ tạo tài liệu hoặc workflow tạo bản nộp sao cho dữ liệu và manifest là nguồn duy nhất của số liệu. Thiếu kết quả phải báo lý do, tránh tự dùng số demo.
- [ ] Viết báo cáo theo bốn phần giảng viên yêu cầu. Kết luận có số đo, khoảng bất định, phạm vi và giới hạn phù hợp.
- [ ] Làm ví dụ năm tác nhân cho H, a(i), xác suất, tín hiệu trễ và ngưỡng. Thêm câu trả lời ngắn cho các câu hỏi dễ bị hỏi khi bảo vệ.
- [ ] Soạn khoảng 6–7 slide, lời thoại mục tiêu 4 phút và demo riêng 1–2 phút. Có bản lời thoại gộp demo khi cần 3–5 phút tổng cộng.
- [ ] Ghi việc AI đã làm, lỗi đã phát hiện, thành viên thực hiện/kiểm lại và bằng chứng thật. Điền Drive và người làm khi nhóm cung cấp tài khoản/đóng góp thực tế.
- [ ] Dùng skill tài liệu/trình chiếu phù hợp để render, xem từng trang, sửa tràn chữ và kiểm số liệu giữa Word, slide, hình và manifest.
- [ ] Chạy demo nhỏ từ môi trường đã thiết lập. Lưu log và kiểm checksum. Nhóm tự bấm giờ và thử trả lời các câu hỏi bằng lời của mình.
- [ ] Rà lại tám yêu cầu trong ảnh, đánh dấu đủ bằng chứng từng mục, commit bản nộp.

## Kiểm trước khi kết thúc

- [ ] Test Python và Solidity đạt trên môi trường ghi nhận, có log mới.
- [ ] Có raw/processed/results và nguồn truy xuất, cùng manifest/checksum.
- [ ] Kết quả test được giữ độc lập với điều chỉnh mô hình; thay đổi thăm dò được ghi rõ.
- [ ] Kết luận trung thực khi hiệu ứng quy mô yếu hoặc M1 không tốt hơn.
- [ ] Báo cáo, slide và demo thống nhất số liệu và thời điểm.
- [ ] Nhóm giải thích được mô hình bằng ví dụ nhỏ và nêu được giới hạn chính.

## Tự rà soát kế hoạch

Mỗi yêu cầu thiết kế đã được gắn nhiệm vụ 1–6. Giữ giao diện `Participation.run`, cohort và provenance hiện có. Rủi ro thời gian, H rỗng, nhãn một phía, làm tròn và deadline có bước kiểm cụ thể. Mức tính toán chính được khóa bằng số lần lặp, các nhánh mở rộng chỉ thực hiện khi có bằng chứng cần thiết. Công việc đòi hỏi danh tính/thao tác thành viên được ghi là phần phải kiểm cùng nhóm.


## Nhật ký thực hiện ngày 27/11/2026

Nhiệm vụ 1–5 đã thực hiện với dữ liệu GnosisDAO thật, 35 test Python đạt và 9 test Forge đạt gồm 256 mẫu fuzz. Nhiệm vụ 6 đã hoàn thành báo cáo 8 trang, tài liệu giải thích 3 trang và hướng dẫn demo. Các bước slide được hoãn theo yêu cầu người dùng. Các checkbox trên là danh sách thiết kế ban đầu; trạng thái thực hiện căn cứ nhật ký này và commit.

Baseline có MAE test thấp hơn M0/M1 nên kết luận dự báo được giới hạn. W90 có 16/6/8 proposal sau purge. Bản ghi thời gian là phiếu còn lưu, 10 voting power pending được nêu rõ. Gói raw/processed/run/evaluation/replay/anvil-current nằm tại deliverables/research. Báo cáo được render bằng Word và kiểm ảnh từng trang do renderer LibreOffice chuẩn không có trên máy Windows.

Phần nhóm cần tự xác nhận gồm Drive, đóng góp thực tế và diễn tập trả lời/bấm giờ. Lựa chọn kiến trúc vẫn là M0/M1 tối giản. Không phát sinh mạng xã hội hoặc cơ chế học thích nghi. Rà soát độc lập cuối đang thực hiện.


## Điều chỉnh sau rà soát độc lập

Rà soát đã phát hiện 14/37 tiêu đề quảng bá lặp lại trong mẫu Gnosis. Đổi mẫu chính sang ID Snapshot được kho tài liệu ENS chính thức liên kết, giữ Gnosis làm thăm dò. Kỳ đích ENS 2024–2025, lịch sử 2023. Chọn W180 trước fit do W90 có H rỗng. Sau lọc có 39 proposal/13649 phiếu, 27 proposal đích và chia 16/5/6. M1 được validation chọn, MAE test 13,79 điểm phần trăm, baseline 22,53, M0 11,85. Không đổi lựa chọn theo test.

Các lỗi kỹ thuật đã xử lý gồm checksum Git CRLF/LF, kiểm input toàn gói trước báo cáo, xuất báo cáo sang thư mục mới, chênh lệch SD có MCSE, Python 3.12 đúng requirements và mốc chia xác định trước purge. Bản nộp viết không làm slide theo yêu cầu mới.


## Xác minh kết thúc

44 test Python đạt, 9 test Forge đạt gồm 256 mẫu fuzz. Git blob khớp checksum cho cả gói ENS và gói Gnosis thăm dò. Bản xuất Git độc lập chạy demo và kiểm checksum thành công. 39 liên kết ID tới tài liệu ENS và byte của tài liệu nguồn đã được đối chiếu. Báo cáo 8 trang và tài liệu giải thích 3 trang đã render/kiểm ảnh. Các lỗi quan trọng từ rà soát đã sửa và kiểm hồi quy. Slide hoãn theo yêu cầu. Drive, danh tính/đóng góp thực tế và diễn tập là phần nhóm tự xác nhận.
