# Demo và câu hỏi phản biện

## Demo ENS hiện hành

1. Chạy `.venv/Scripts/python.exe scripts/demo.py`. Mô hình chính là M1, W180, N20, cùng seed lượt công bố.
2. Theo dõi xác suất kỳ đầu, F trễ và số người mới. Lượt này có 5 phiếu, đủ ngưỡng 4.
3. Mở hình abm-variation và abm-thresholds của deliverables/research. Giải thích trung bình quanh 24%, SD giảm và ngưỡng 20%/30% thay đổi khác nhau.
4. Mở metrics.csv. Nói rõ M1 được chọn ở validation, M0 tốt hơn trên test, cả hai có MAE thấp hơn baseline trong sáu test hiện có.
5. Chạy replay theo README hoặc đọc comparison.json cùng receipt. Yes/no là kịch bản riêng, ABM sinh sự tham gia.

Giải thích lựa chọn dữ liệu bằng proposal-review.json và source-documents.zip. Quy tắc là ID Snapshot được tài liệu ENS chính thức liên kết, không tự gọi bản ghi không có liên kết là spam. W90 có H rỗng nên chọn W180 trước fit, giữ W90/60 làm độ nhạy. N train 150–1392, N20/50/100 là ngoại suy. Timestamp vẫn là phiếu còn lưu.

Các hướng dẫn Gnosis dưới đây thuộc lượt thăm dò cũ và đã được demo ENS này thay thế. Nhóm cần tự diễn tập và đo thời lượng.


## Demo hiện hành của lượt nghiên cứu ngày 27/11/2026

1. Mở tài liệu giải thích và tự tính H, a(i) với ví dụ năm tác nhân.
2. Chạy `.venv/Scripts/python.exe scripts/demo.py`. Đọc xác suất kỳ đầu, F trễ và số người mới tham gia mỗi kỳ. Có thể đổi `--n 5` để theo dõi từng người.
3. Mở `deliverables/research/run/scenarios.csv` và hình `abm-variation.png`. Giải thích SD giảm theo N trong khi trung bình M0 gần 28%.
4. Mở `abm-thresholds.png`. Giải thích vì sao ngưỡng 20% và 30% thay đổi ngược chiều khi dao động giảm.
5. Mở `evaluation/metrics.csv`. Nói rõ baseline test tốt hơn M0/M1 và kết luận dự báo còn hạn chế.
6. Khi có Foundry, chạy replay theo README vào thư mục mới. Nếu chỉ đọc hồ sơ, dùng `replay/comparison.json` và receipt lưu sẵn. Lượt gốc N20 có 2 phiếu, chưa đạt ngưỡng 4, hai triển khai khớp.

Demo riêng mục tiêu 1–2 phút, cần nhóm tự diễn thử. Không coi thời lượng đề xuất là thời lượng đã đo.

## Câu trả lời cần bổ sung

- **Tại sao mô hình chưa tốt hơn baseline mà vẫn nghiên cứu?** Baseline kiểm khả năng dự báo. ABM cho phép thí nghiệm luật cố định và đối chiếu giải tích. Kết quả dự báo yếu làm giới hạn phạm vi kết luận thực tế.
- **Ngưỡng q có phải quorum thật của GnosisDAO?** Đây là ngưỡng nghiên cứu theo số địa chỉ. Cơ chế trọng số và thực thi DAO được mô tả riêng.
- **N nào được dữ liệu hỗ trợ trực tiếp?** N train chính trong 113–183. Sáu mức kịch bản chính nằm ngoài khoảng này và được ghi ngoại suy.
- **Phiếu pending được tính thế nào?** Phép đếm tham gia giữ bản ghi địa chỉ, công khai 10 trạng thái voting power pending và không suy ra sức nặng từ chúng.

Phần bên dưới giữ hướng dẫn của bản tiến độ cũ, đọc cùng trạng thái hiện hành.

## Demo tái lập

1. Mở từ điển dữ liệu, trình bày một truy vấn thí điểm và nhật ký HTTP. Tại phiên có mạng, chạy lại theo README và chỉ hiển thị bản ghi thực nhận.
2. Chạy unit test Python. Minh họa cách loại proposal còn mở khỏi tập lịch sử, nguy cơ rò rỉ thời gian và cách dùng F(t−1).
3. Chạy Forge và benchmark Anvil theo README. Chọn N và nối mã giao dịch trong CSV tới receipt. Đọc gasUsed ở dạng hex và đổi sang hệ thập phân.
4. Mở biểu đồ Gas. So sánh chi phí đăng ký thành viên, chi phí mỗi phiếu và tổng Gas theo kịch bản. Nêu hardfork Prague cùng tỷ lệ bỏ phiếu đã thử.
5. Nếu có lượt ABM xác thực, đọc tập test và các kịch bản từ manifest, kể cả lần không đạt ngưỡng. Nếu quyền mạng còn chặn, trình bày trạng thái và phương pháp đang chờ đầu vào.

## Câu hỏi phản biện

| Câu hỏi | Trả lời ngắn |
|---|---|
| Địa chỉ trong 90 ngày đo gì? | Quy mô hoạt động trước đề xuất. Một địa chỉ là định danh kỹ thuật. Danh sách đủ điều kiện biểu quyết cần dữ liệu thêm. |
| Vì sao mẫu số không là số ví vừa bỏ phiếu? | Khi đó tỷ lệ sẽ bằng 100% theo định nghĩa. Mẫu số cần xác định trước khi đề xuất bắt đầu. |
| Có hàng nghìn địa chỉ là đủ cỡ mẫu? | Cần xét số đề xuất và nhóm thời gian độc lập. Các hàng cùng một đề xuất chia sẻ bối cảnh. |
| Vì sao timestamp có thể lệch? | Snapshot cho phép ghi đè phiếu trong kỳ, làm mất thời gian tham gia lần đầu trong bản ghi hiện hành. |
| M1 tốt hơn M0 có chứng minh tác động xã hội? | Chỉ cho thấy tín hiệu tích lũy hữu ích khi dự báo trong mẫu. Các yếu tố chung của đề xuất có thể tạo tương quan tương tự. |
| Quy mô tăng buộc hiệu quả giảm? | M0 có thể giữ trung bình và thu hẹp độ phân tán khi các quyết định độc lập cùng phân bố. Chiều thay đổi phải được kiểm tra. |
| Lần không đạt ngưỡng được tính thế nào? | Giữ trong mẫu số xác suất. Dùng thời điểm hết hạn cho trung bình thời gian giới hạn và lưu cờ không đạt. |
| Vì sao phiếu đầu có thể đắt hơn? | Chuyển bộ đếm từ 0 có chi phí lưu trữ khác với cập nhật giá trị đã có. Đối chiếu thứ tự receipt trước khi kết luận. |
| Gas có phải phí tiền thật? | Gas là lượng tài nguyên tính toán. Phí còn phụ thuộc giá Gas. Kịch bản chạy trên Anvil cục bộ. |
| Demo xác nhận điều gì? | Quy tắc một địa chỉ một phiếu cho cùng kết quả giữa Python và Solidity trên các vector đã thử. |
