# Trạng thái và bằng chứng dự án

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
