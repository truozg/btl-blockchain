# Demo và câu hỏi phản biện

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
