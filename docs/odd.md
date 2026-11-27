# Đặc tả ODD cho ABM tham gia biểu quyết DAO

ODD là Overview, Design Concepts, Details. Xem tình trạng kiểm chứng DOI và dữ liệu ở [nhật ký nguồn](kiem-chung-nguon.md).

## Overview

### 1. Mục đích và mẫu hình

Kiểm tra khi quy mô tác nhân thay đổi thì tỷ lệ tham gia, phân bố thời gian đạt ngưỡng và độ biến động giữa các lần chạy thay đổi thế nào. Dữ liệu đối chiếu gồm quỹ đạo tham gia tích lũy, tỷ lệ cuối kỳ và chỉ báo đạt ngưỡng theo đề xuất. Ngưỡng nghiên cứu tính theo số địa chỉ. Quy tắc quản trị thực phụ thuộc từng DAO và đề xuất.

### 2. Thực thể, trạng thái và thang đo

- Một tác nhân biểu diễn một địa chỉ trong tập lịch sử khi kiểm định. Trong kịch bản, tác nhân nhận một hồ sơ lịch sử lấy mẫu có hoàn lại. Trạng thái gồm ID, hoạt động quá khứ, chỉ báo đã tham gia và kỳ biểu quyết của tác nhân.
- Mỗi proposal có thời điểm bắt đầu/kết thúc. Một lượt chạy có B kỳ có độ dài tương đối bằng nhau, mặc định B=12. Trạng thái chung lưu số tác nhân đã biểu quyết ở cuối mỗi kỳ.
- Cửa sổ lịch sử chính 180 ngày, đối chiếu 90/60 ngày. Chọn trước fit ENS vì W90 có H rỗng, còn W180 đủ H cho mẫu chính. Proposal với tập lịch sử rỗng được giữ trong bảng mô tả và tỷ lệ tham gia không xác định.
- M0/M1 mô hình hóa sự kiện tham gia. Dữ liệu lựa chọn được lưu riêng. Thước đo đồng thuận mô tả áp dụng cho đề xuất chọn đơn/cơ bản với các lựa chọn hợp lệ.

### 3. Quy trình và thứ tự

Ở đầu kỳ t, cố định F(t−1), tỷ lệ đã tham gia cuối kỳ trước. Mỗi tác nhân chưa bỏ phiếu có xác suất h(i,t). Sinh các số ngẫu nhiên Uniform(0,1), lập tập tác nhân mới tham gia, rồi cập nhật đồng thời ở cuối kỳ. Một tác nhân đóng góp tối đa một phiếu. Dừng khi hết B kỳ, kể cả khi đã đạt ngưỡng sớm.

## Design Concepts

### 4. Nguyên lý thiết kế

| Khái niệm | Triển khai |
|---|---|
| Nguyên lý | Discrete-time hazard: xác suất biểu quyết trong kỳ với điều kiện chưa biểu quyết trước đó. |
| Hiện tượng nổi lên | Tỷ lệ tham gia, thời gian đạt ngưỡng và độ phân tán giữa các lần chạy phát sinh từ hành vi cá thể. |
| Thích nghi, học và mục tiêu | Đặc trưng lịch sử cố định trong một đề xuất. M1 phản ứng với trạng thái tập thể. Hệ số được hiệu chỉnh ngoài mô phỏng. Tác nhân không có mục tiêu tối ưu hóa hay học trực tuyến. |
| Quan sát và tương tác | Tất cả tác nhân ở M1 đọc cùng F từ kỳ trước. Hệ số phản hồi là liên hệ dự báo. |
| Ngẫu nhiên | Seed riêng cho lấy đặc trưng và quyết định bỏ phiếu. Ghép seed để so sánh các cấu hình, các lần lặp độc lập trong một cấu hình. |
| Tập thể | Một tập tác nhân cố định mỗi lần chạy. Ghi thống kê theo đề xuất và lần lặp. |

## Details

### 5. Khởi tạo

F(0)=0 và mọi tác nhân chưa tham gia. Trong kiểm định, lấy a(i) từ tập lịch sử có tại thời điểm mở. Trong kịch bản, lấy từ phân bố a(i) của phần hiệu chỉnh và giữ phân bố gốc cố định theo N trong cùng cửa sổ. Phân bố theo cặp tác nhân–đề xuất, nên địa chỉ hoạt động lặp lại và đề xuất có nhiều ví đóng góp nhiều hàng.

### 6. Dữ liệu

Đầu vào là Snapshot raw có checksum và nguồn truy xuất. Bảng dẫn xuất chứa đề xuất, phiếu hợp lệ, tập lịch sử, các cặp tác nhân–đề xuất và đồng thuận khi áp dụng. Dùng UTC. Phiếu hiện hành có thể ghi đè phiếu trước. Nếu chưa tái tạo được lần đầu, quy trình chỉ dùng thời gian phiếu lưu lại sau khi xác nhận mục tiêu thay thế và ghi giới hạn này.

### 7. Mô hình con và kiểm định

Với kỳ t và tác nhân chưa tham gia, M0 dùng h(i,t) = sigmoid(α(t) + β₁a(i)). M1 thêm β₂F(t−1). Sigmoid(z) = 1/(1+exp(−z)). Ước lượng bằng tổng log-loss cộng phạt L2 λ||θ||²/2. λ=1 là lựa chọn thiết kế trước khi fit. a(i) là số đề xuất lịch sử có phiếu hợp lệ của địa chỉ trong cửa sổ chia cho số đề xuất đã đóng trong cửa sổ. Địa chỉ rời tập nguy cơ từ kỳ sau sự kiện đầu tiên trong mô hình.

Chia theo mốc gần 60/20/20, giữ đề xuất mở cùng thời điểm trong cùng phần và bỏ nhãn còn mở tại từng mốc. Chọn mô hình theo MAE tỷ lệ cuối kỳ rồi Brier ngưỡng 20% trên validation, hòa chọn M0. Baseline dự báo tỷ lệ trung bình train được so bằng MAE cuối kỳ. Dự báo từ khi mở dùng F nội sinh do mô phỏng tạo ra. Đánh giá test bằng MAE tỷ lệ cuối kỳ, MAE quỹ đạo, Brier và MAE thời gian giới hạn đến ngưỡng.

Ngưỡng theo số địa chỉ là ceil(qN). Thời gian phát hiện được ghi cuối kỳ đạt ngưỡng. Trường hợp không đạt có chỉ báo kiểm duyệt bên phải và đóng góp thời gian hết hạn vào trung bình giới hạn. Khi thời hạn cố định, thời gian tương đối có thể nhân với độ dài thực của kịch bản để đổi đơn vị.

Thử N trong {20, 50, 100, 250, 500, 1000}, ngưỡng {20%, 10%, 30%}, cửa sổ {180, 90, 60} ngày. Cấu hình nghiên cứu hiện hành dùng 1000 lần lặp cố định và 1000 lần mô phỏng mỗi proposal kiểm định. Cấu hình cũ vẫn hỗ trợ dừng thích nghi nếu thiếu khóa repeats. Độ nhạy W dùng cùng mốc chia thời gian và so sánh thêm trên giao ID hợp lệ. Kiểm B=6/24 và lấy hồ sơ cân bằng theo proposal được chạy riêng. Báo SD, phân vị, khoảng Wilson và các lần không đạt. Đây là độ bất định có điều kiện trên tham số đã fit. Tập dữ liệu nhỏ, phụ thuộc thời gian, dị biệt đề xuất và bất định tham số cần cân nhắc riêng.

Giả thuyết được đánh giá hai chiều, gồm tỷ lệ tham gia thay đổi, độ biến động thay đổi và M1 có hiệu năng dự báo khác M0. Với M0 độc lập và cấu hình hoạt động cố định, tăng N có thể thu hẹp độ phân tán mà giữ trung bình. Quy tắc làm tròn có thể ảnh hưởng xác suất vượt ngưỡng. Không suy nhân quả từ β₂. Độ ổn định mô phỏng hiện đo phân tán của tỷ lệ tham gia và biến đạt ngưỡng. Độ ổn định lựa chọn cuối chưa định lượng, vì mô hình không sinh lựa chọn.


## Kết quả hiện hành và giới hạn kiểm định

ENS có 39 proposal lịch sử và đích được ID Snapshot liên kết trong tài liệu chính thức, gồm 27 proposal đích năm 2024–2025. Mẫu chính W180 có 16 train, 5 validation, 6 test. Validation chọn M1, nhưng M0 có MAE test thấp hơn M1; giữ lựa chọn trước test và báo cả hai. Baseline test kém hơn hai mô hình trong mẫu này. N train chính trong 150–1392, N20/50/100 là ngoại suy về nhóm nhỏ. Cả 13649 bản ghi được chọn có voting power final; bài đếm địa chỉ không trọng số.

Raw có 51 proposal trong 2023–2025. Quy tắc chọn theo liên kết ID tài liệu áp dụng cho cả lịch sử và đích trước fit ENS. 12 proposal không có liên kết được giữ trong raw và loại khỏi quần thể tài liệu này, chưa bị kết luận là spam. Lượt Gnosis thăm dò có tiêu đề quảng bá, giữ riêng ở deliverables/research-gnosis-space-audit. Xem manifest và báo cáo ENS hiện hành.
