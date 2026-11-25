# Giai đoạn 1 — Phạm vi và cổng kiểm chứng dữ liệu

## Yêu cầu theo từng nguồn

| Nguồn | Nội dung dùng cho bài tập |
|---|---|
| Ảnh hướng dẫn BTL của giảng viên | Tạo thư mục Drive và GitHub. Lịch sử commit của thành viên được khuyến khích. Nộp báo cáo chi tiết, slide, nêu rõ phương pháp, triển khai Blockchain hoặc giải thích nếu không phù hợp. |
| Ảnh danh sách chủ đề, dòng 4 | Khảo sát ảnh hưởng của quy mô tổ chức phi tập trung bằng ABM. |
| Slide bài giảng 1–6 | Slide 2 giới hạn kết luận của mô phỏng trong không gian kịch bản. Slide 4–5 gợi ý Mesa cho hành vi cá thể và Foundry/Anvil cho kiểm thử EVM. Slide 6 phân biệt mô phỏng, fuzzing và chứng minh hình thức. |
| Yêu cầu của người dùng | Giới hạn chủ đề 4 trong hành vi tham gia biểu quyết và kiểm thử quy tắc tương ứng. Cam kết lịch sử commit thật theo từng thành viên, ABM với M0/M1, và bắt buộc triển khai Solidity trên Anvil. Chỉ thực hiện giai đoạn 1 ở lượt này. |

Bản trình chiếu đã kiểm qua cả 6 slide. SHA-256 của tệp là `c32653d627bafdafd83d61b86340ecf88f8173408afa0c5700899039394f8d23`. SHA-256 của văn bản yêu cầu đã đọc là `d481384e50a1bbc60df0252f06bc998160beb7cb870fd1f293d51be3817b3dd9`.

## Câu hỏi và đơn vị phân tích

- **Quan sát lịch sử.** Với các đề xuất trong một Snapshot space, quy mô tập địa chỉ hoạt động trước đề xuất liên hệ thế nào với tỷ lệ tham gia của tập đó và khả năng đạt ngưỡng theo thời hạn? Đơn vị tóm tắt là đề xuất, với dữ liệu cấp địa chỉ–đề xuất để hiệu chỉnh hành vi. Loại đề xuất, độ dài kỳ biểu quyết và những thay đổi theo thời gian có thể cùng liên hệ với quy mô.
- **Thực nghiệm ABM.** Khi giữ phân bố đặc trưng lịch sử, cấu hình mô hình, thời lượng và quy tắc ngưỡng cố định, thay đổi số tác nhân có làm thay đổi mức trung bình hoặc độ phân tán của tỷ lệ tham gia, thời gian đạt ngưỡng hay xác suất đạt ngưỡng không? Phân tích M0 và M1 dưới cùng thiết kế.
- **Kiểm thử Blockchain ở giai đoạn 4.** Đối chiếu cùng vector biểu quyết giữa Python và Solidity trên Anvil. Đọc `gasUsed` từ receipt cho triển khai/khởi tạo thành viên, tạo đề xuất, bỏ phiếu và xác định kết quả nếu có giao dịch tương ứng. Báo cáo Gas theo thao tác và tổng Gas của kịch bản. Thiết kế kiểm thử một địa chỉ một phiếu, tách khỏi cơ chế trọng số của DAO thực tế.

## Các quyết định thiết kế đề xuất

- **SCENARIO.** Đề xuất nghiên cứu có `start` thuộc khoảng UTC [01/01/2025, 01/01/2026), đã đóng tại thời điểm thu thập. Lấy lịch sử từ 01/01/2024. Cách chọn theo thời điểm bắt đầu giữ các đề xuất mở vào cuối năm 2025 nhưng hết hạn đầu năm 2026. Mọi điều chỉnh về khoảng thời gian phải ghi lý do dựa trên độ bao phủ trước khi xem kết quả kiểm định.
- **ASSUMPTION.** Với đề xuất bắt đầu tại `S`, tập lịch sử `H_W(S)` gồm các địa chỉ có ít nhất một phiếu hợp lệ trong [`S − W ngày`, `S`) trên đề xuất cùng space đã đóng với `end < S`. Dùng `W = 90` ngày, kiểm tra độ nhạy ở 60 và 180 ngày. Một địa chỉ có thể đại diện nhiều người, và một người có thể dùng nhiều địa chỉ. Tư cách biểu quyết có thể thay đổi theo đề xuất và block snapshot.
- **DERIVED** sau khi có dữ liệu. Quy mô hoạt động là `|H_W(S)|`. Tỷ lệ tham gia của tập lịch sử bằng số địa chỉ thuộc `H_W(S)` có phiếu hợp lệ ở đề xuất đích chia cho `|H_W(S)|`. Với mẫu số bằng 0, ghi tỷ lệ không xác định. Báo riêng số địa chỉ bỏ phiếu nằm ngoài tập lịch sử và tỷ trọng của họ, nếu có phiếu. Nhãn này bao gồm địa chỉ đã từng hoạt động nhưng nằm ngoài cửa sổ. Tần suất quá khứ đề xuất tính bằng số đề xuất đã đóng trong cửa sổ mà địa chỉ tham gia chia cho số đề xuất lịch sử đủ dữ liệu trong cùng tập thời gian. Mẫu số này đo cơ hội quan sát được, chưa phản ánh tư cách biểu quyết của từng ví.
- **SCENARIO.** Ngưỡng theo số địa chỉ đặt theo tỷ lệ `q` được chốt trước thực nghiệm. Số phiếu cần đạt là `ceil(q × N)` trong mô phỏng, hoặc `ceil(q × |H_W|)` khi xây dựng thước đo tương ứng từ dữ liệu. Khi không đạt ngưỡng, ghi biến đạt ngưỡng bằng 0 và giữ thời điểm kết thúc làm mốc kiểm duyệt bên phải cho phân tích thời gian. Báo cả xác suất đạt ngưỡng lẫn phân bố thời gian. Giữ nguyên quy tắc khi so sánh quy mô.
- **ASSUMPTION.** M0 là kiểm tra đối chứng về quy mô. Nếu xác suất tham gia biên giữ nguyên và hành vi độc lập, tăng số tác nhân có thể thu hẹp độ phân tán của tỷ lệ tham gia dù trung bình giữ nguyên. Việc làm tròn ngưỡng cũng có thể làm xác suất vượt ngưỡng thay đổi. M1 dùng tỷ lệ tích lũy từ kỳ trước. Hệ số của biến này có thể hấp thụ biến động chung hoặc dị biệt theo đề xuất. Khi kiểm định dự báo từ thời điểm mở, mô hình dùng tỷ lệ do chính mô phỏng tạo ra.
- **SCENARIO.** Dùng `N ∈ {20, 50, 100, 250, 500, 1000}` và khởi điểm 100 lần lặp trên mỗi tổ hợp. Chia 60/20/20 theo thời điểm mở đề xuất. Các đề xuất mở cùng thời điểm phải ở cùng phần. Chỉ dùng nhãn của đề xuất đã đóng trước mốc hiệu chỉnh hoặc lựa chọn mô hình tương ứng. Tập kiểm định cuối giữ nguyên đến khi khóa mô hình. Một đề xuất có nhiều ví vẫn tính là một đơn vị đánh giá cấp đề xuất.
- **UNVERIFIED.** Chưa biết đề xuất nào có lựa chọn đủ tương thích để tổng hợp đồng thuận theo địa chỉ. Chỉ xem xét thước đo này và độ ổn định của lựa chọn trên loại phiếu có quy tắc diễn giải đã kiểm chứng. Đồng thuận và độ ổn định của kết quả tham gia là hai đại lượng riêng.

Ngưỡng `q`, số khoảng thời gian cho hazard, tiêu chí chính xác của mô hình, hệ số và quy tắc lựa chọn DAO cụ thể sẽ được chốt khi biết độ bao phủ và trước khi nhìn vào tập kiểm định. Thí điểm dùng phiếu thật nếu lấy được. Dữ liệu kết quả ABM về sau mang nhãn **SIMULATED**.

## Điều kiện chọn DAO

1. Xác minh Space ID qua tài liệu của DAO và truy vấn `space`. Ghi phần quy trình quản trị được bao phủ bởi space.
2. Lấy đủ trang metadata 2024–2025. Kiểm tra số đề xuất theo thời gian và loại phiếu, lượng lịch sử hỗ trợ cửa sổ 60/90/180 ngày, và khả năng chia thành ba tập thời gian có đủ đề xuất độc lập để đánh giá. Đếm đề xuất và địa chỉ trước khi dùng số liệu cho mô hình.
3. Kiểm phiếu của đề xuất đầu và cuối mỗi năm. Đối chiếu số dòng API với số phiếu ghi trên proposal, kiểm tra trường bắt buộc và đối chiếu trang đề xuất công khai. Tìm phiếu sửa và xác minh ý nghĩa timestamp trước khi dùng để đo thời gian tham gia. Chi tiết trong [từ điển dữ liệu](du-lieu-thi-diem.md).
4. Chốt một space với lịch sử đầy đủ và cơ chế phiếu đủ nhất quán, ưu tiên chất lượng trường thời gian và khả năng kiểm định. Nếu các ứng viên không đáp ứng, ghi quyết định điều chỉnh cửa sổ hoặc bỏ chỉ số chưa quan sát được. Dùng cùng quy trình thí điểm cho các ứng viên trước khi công bố lựa chọn.

## Cấu trúc quản lý đề xuất

GitHub dùng repo `truozg/btl-blockchain`. Checkout cục bộ hiện có README, tài liệu, công cụ thí điểm và kiểm thử. Kiểm tra read-only ngày 25/11/2026 cho thấy remote chưa công bố ref nào. Nhóm có thể dùng PR theo nhiệm vụ khi có nhánh chính, mỗi thành viên tự commit phần thực hiện bằng danh tính GitHub của mình. Thiết kế Drive và các vai trò dưới đây đang chờ quyền truy cập và tên thành viên.

| Google Drive | Nội dung |
|---|---|
| `01_De_bai_va_dieu_phoi/` | Slide, ảnh yêu cầu, kế hoạch, phân công, nhật ký quyết định |
| `02_Du_lieu/raw/`, `02_Du_lieu/processed/`, `02_Du_lieu/metadata/` | Phản hồi gốc, dữ liệu chuẩn hóa, truy vấn, SHA-256 và nhật ký |
| `03_ABM_va_thuc_nghiem/` | ODD, mô hình toán học, cấu hình, kết quả và biểu đồ |
| `04_Blockchain/` | Hồ sơ giao dịch Anvil, Gas, biên bản đối chiếu Python–Solidity |
| `05_Nop_bai/` | Báo cáo Word, slide, demo, câu hỏi phản biện |

| Vai trò phụ trách | Đầu ra và việc cụ thể | Phụ thuộc | Rà soát | Tiêu chí nghiệm thu |
|---|---|---|---|---|
| 1. Lý thuyết và điều phối | Phạm vi, nhật ký nguồn, quyết định phạm vi và tiêu chí chọn DAO | Đề bài, thí điểm từ vai trò 2 | Vai trò 2 và 3 | Từng yêu cầu có nguồn, mỗi quyết định truy xuất được |
| 2. Dữ liệu | Raw, processed, từ điển, kiểm quyền và thời gian phiếu | Quyền mạng, tiêu chí của vai trò 1 | Vai trò 3 | Chạy lại được, có logs và SHA-256, xử lý sai lệch có căn cứ |
| 3. ABM | ODD, mô hình toán, mã và kiểm thử M0/M1 | Dữ liệu và định nghĩa đã chốt | Vai trò 4 | Chống rò rỉ, cập nhật đồng thời, mỗi tác nhân tối đa một lần tham gia |
| 4. Thực nghiệm | Kịch bản, hiệu chỉnh/kiểm định, phân tích độ nhạy, bảng và biểu đồ | Vai trò 2 và 3 | Vai trò 1 | Có seed, kiểm định thời gian, sai số Monte Carlo và cả lần không đạt ngưỡng |
| 5. Blockchain | Solidity, Foundry/Anvil, kiểm thử, đối chiếu và Gas | Quy tắc và vector đã chốt với vai trò 3 | Vai trò 3 | Giao dịch local có receipt, quy tắc Python và Solidity cho cùng kết quả |

## Trạng thái cuối lượt

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Đọc đề, khóa chủ đề và đối chiếu ID trong tài liệu công khai | PASS | Bảng yêu cầu và nhật ký nguồn |
| Kiểm tra công cụ thí điểm cục bộ | PASS | 4 unit test, 3 truy vấn hợp lệ theo schema Hub đã ghim |
| Số đề xuất, mẫu phiếu và độ đầy đủ thực tế | BLOCKED | Proxy chặn cả ba truy vấn đầu vào `space` |
| Đối chiếu bản ghi, xác định lịch sử sửa phiếu, chốt DAO | NOT RUN | Cần phản hồi API thực tế |
| Tạo Drive và lịch sử nhóm trên GitHub | NOT RUN | Đã có cấu trúc đề xuất và tệp cục bộ. Cần Drive và thành viên của nhóm |
| Giai đoạn 2–5 | NOT RUN | Giai đoạn 1 còn thiếu chứng cứ API |

Sau khi quyền mạng được áp dụng, chạy lại pilot, so sánh với nguồn công khai và ghi quyết định chọn DAO. Chưa có dữ liệu thực nghiệm, hiệu chỉnh, kết quả mô phỏng hoặc phép đo Gas.
