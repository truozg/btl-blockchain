# Trạng thái và bằng chứng dự án

## Bản nghiên cứu chính sau rà soát dữ liệu

Kiểm cuối đạt 44 test Python và 9 test Forge, gồm 256 mẫu fuzz. Demo và checksum chạy thành công từ bản xuất Git độc lập. Báo cáo 8 trang và tài liệu giải thích 3 trang đã render bằng Word và kiểm ảnh từng trang.

Mẫu chính là các ID Snapshot được kho tài liệu ENS chính thức liên kết, gồm 39 proposal lịch sử/đích và 13649 phiếu có voting power final. Trong 27 proposal đích năm 2024–2025, cấu hình W180 chia 16 train, 5 validation, 6 test. W180 được chốt trước fit vì W90 có năm H rỗng. Lịch sử từ 2023 giúp khởi tạo cohort.

Validation chọn M1. MAE test baseline 22,53, M0 11,85, M1 13,79 điểm phần trăm. M0 tốt hơn M1 trên test nhưng lựa chọn chính giữ theo validation. Kết quả quy mô M1 có trung bình khoảng 24%, SD từ 10,29 xuống 1,43 điểm phần trăm khi tăng N20 lên N1000. Sáu test cùng đạt các ngưỡng nên khả năng đánh giá phân loại còn hạn chế.

Gói hiện hành nằm trong deliverables/research, gồm raw, đối chiếu tài liệu, processed, run, evaluation, audit, figures, replay và benchmark. Lượt ENS replay có 5/20 phiếu, đủ ngưỡng 4, Python/Solidity khớp. Slide được làm riêng đợt sau. Drive, đóng góp thật và diễn tập cần nhóm xác nhận.

Rà soát lượt Gnosis phát hiện 14/37 nhãn tiêu đề quảng bá lặp lại, phân bố khác nhau giữa các tập. Vì vậy lượt đó được giữ trong deliverables/research-gnosis-space-audit và không dùng làm mẫu quản trị chính. Các phần Gnosis dưới đây là nhật ký lịch sử, đã được bản ENS này thay thế.


## Lượt nghiên cứu đã hoàn thành ngày 27/11/2026

Đã chọn GnosisDAO trước khi fit, thu đủ 137 đề xuất và 5.721 bản ghi phiếu trong 2024–2025. Có 37 đề xuất đích năm 2025, 16 train, 6 validation, 8 test và 7 nhãn bị purge do chồng thời gian. Sáu thiết kế, hai mô hình và sáu mức N đã chạy 1000 lần mỗi tổ hợp. Gói kết quả đầy đủ ở [deliverables/research](../deliverables/research/).

M0 được validation chọn, nhưng baseline có MAE test thấp hơn M0/M1. Kết luận chính là hiệu ứng quy mô hữu hạn trong cơ chế mô hình. Khả năng dự báo hành vi DAO và bất định tham số còn hạn chế. Timestamp là bản ghi còn lưu, 10 phiếu có voting power pending được giữ trong phép đếm địa chỉ và ghi rõ giới hạn.

Đã chạy lại 9 test Forge gồm 256 mẫu fuzz, 12 kịch bản benchmark với 701 receipt, và phát lại một vector ABM N20 trên Anvil khớp Python/Solidity. [Báo cáo](../deliverables/bao-cao.docx) và [giải thích để bảo vệ](../deliverables/Giai-thich-mo-hinh-ABM-va-ket-qua-DAO.docx) đã cập nhật. Slide được để riêng theo yêu cầu mới của người dùng. Drive, đóng góp cá nhân và thời lượng nhóm diễn tập cần nhóm xác nhận thực tế.

Các phần dưới ghi lịch sử trước khi hoàn thành thực nghiệm.

## Cập nhật lập kế hoạch ngày 27/11/2026

Đã đọc thành công metadata Snapshot của ba ứng viên trong kỳ 2024–2025. Số proposal mở trong 2025 trước kiểm chất lượng là ENS 13, Arbitrum 55, GnosisDAO 37. Vì vậy, trạng thái BLOCKED do CONNECT 403 trong bảng cũ bên dưới là lịch sử của lần kiểm ngày 25/11. Độ đầy đủ của phiếu, lựa chọn DAO, hiệu chỉnh và thực nghiệm ABM vẫn cần hoàn thành.

[Hồ sơ kiểm tra mới](evidence/planning-preflight-20261127.json) lưu thống kê và checksum tệp gốc. [Kế hoạch hoàn thiện](superpowers/plans/2026-11-27-dao-abm-improvement.md) và [thiết kế đề xuất](superpowers/specs/2026-11-27-dao-abm-design.md) mô tả các bước tiếp theo. GnosisDAO là ứng viên ưu tiên kiểm dữ liệu, chưa phải quyết định chọn DAO cuối cùng.

## Bảng trạng thái của lượt triển khai trước

| Giai đoạn | Trạng thái | Bằng chứng và phần còn lại |
|---|---|---|
| 1 · Nguồn và phạm vi | BLOCKED | Đã đọc đề và xác nhận cả ba Space ID. Pilot chạy và gặp CONNECT 403 trước khi nhận byte từ GraphQL. Chờ mở quyền, xác minh số đề xuất, mẫu phiếu và chọn DAO. |
| 2 · Dữ liệu và ODD | PASS cho đặc tả, BLOCKED cho dữ liệu | [ODD](odd.md), [từ điển](du-lieu-thi-diem.md), logic checksum, lọc và dựng cohort đã có. Bộ raw 2024–2025 và bộ dẫn xuất từ DAO thật chưa có. Kiểm phiếu sửa sau khi tiếp cận nguồn. |
| 3 · Mô phỏng | PASS cho kiểm thử kĩ thuật, NOT RUN cho thực nghiệm | M0/M1 chạy trên unit test với đầu vào kiểm thử. Chưa fit hệ số, chưa đánh giá test và chưa xuất thống kê/biểu đồ ABM trên DAO thật. |
| 4 · Blockchain | PASS | 9 Foundry test, gồm 256 trường hợp fuzz của một test. 12/12 kịch bản Python–Solidity khớp, 701 receipt local. [Manifest và checksum](../deliverables/anvil/manifest.json). |
| 5 · Báo cáo và phản biện | PASS cho bản hiện tại, BLOCKED cho kết luận ABM | [Báo cáo](../deliverables/bao-cao.docx), [slide](../deliverables/thuyet-trinh.pptx), [demo và phản biện](phan-bien.md). Chỉ phân tích số đo đã chạy. |

Kịch bản Blockchain dùng N={20,50,100,250,500,1000} và ngưỡng 20%. Mỗi hợp đồng nhận hai đề xuất thử, một với khoảng 25% tham gia, một với khoảng 10%. Danh sách thành viên cố định và số thành viên chỉ ảnh hưởng đến điều kiện ngưỡng sau khởi tạo. Hợp đồng coi đa số nghiêm ngặt trong các phiếu hợp lệ là điều kiện thông qua. Số liệu Gas là lượng tài nguyên của thiết kế được thử, theo hardfork Prague cục bộ. Mỗi kích cỡ có một lượt triển khai và mỗi cấu hình phiếu có một lượt, nên chưa ước lượng độ dao động chi phí trên mạng công cộng.

Luồng chuẩn hóa → hiệu chỉnh → kiểm định → lặp kịch bản → vẽ biểu đồ đã qua kiểm tra tích hợp bằng fixture trong thư mục tạm. Fixture dùng định danh kiểm thử và địa chỉ local Anvil, không xuất hiện trong sản phẩm nghiên cứu. Kết quả hiệu chỉnh thực tế vẫn chờ dữ liệu.

[Mẫu thư mục Drive](../deliverables/mau-thu-muc-drive.zip) là cấu trúc thư mục để nhóm giải nén và tải lên Drive có quyền. Từng thành viên cần tự commit phần mình làm để lịch sử phản ánh đúng đóng góp.
