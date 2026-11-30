# Trạng thái nghiên cứu hiện hành

Cập nhật 28/11/2026. Dữ liệu và lượt mô phỏng khóa ngày 27/11/2026. Lượt này sửa phân tích và tài liệu, không đổi dữ liệu gốc.

ENS có 39 đề xuất lịch sử/đích, 13.649 phiếu; 27 đề xuất đích chia 16 học, 5 chọn, 6 kiểm tra. W180 chốt trước fit vì W90 có H rỗng. M1 chọn trên validation; M0 tốt hơn trên test. Sáu test đều đạt các ngưỡng, chưa đánh giá được nhận diện trường hợp không đạt.

M1/W180/B12: trung bình 23,66% đến 23,86% khi N20 lên N1000; SD 10,29 xuống 1,43 điểm phần trăm. Khoảng Monte Carlo chênh lệch trung bình chứa 0. q20 tăng 69,9% lên 99,7%; q30 từ 32,9% xuống 0/1000. Đây là hiệu ứng quy mô hữu hạn trong luật cố định, không chứng minh nhân quả trên DAO thực tế.

M1 tại N1000: W90 trung bình 48,72%, W60 54,14%, khác W180 23,86%. Đổi W đổi H và hồ sơ hoạt động. Không khái quát số tuyệt đối hoặc chiều của ngưỡng 30% ngoài cấu hình chính.

deliverables/research giữ nguyên checksum. research-supplement chứa đánh giá chạy lại, hình M0/M1 và hồ sơ nguồn bổ sung. Báo cáo, hướng dẫn, kịch bản 5 phút và PowerPoint hiện hành ở deliverables; bản trước ở deliverables/archive/pre-20261128.

Replay Anvil N20 có 5 phiếu, Python/Solidity khớp. Mã đánh giá mới yêu cầu đủ cặp và số lượt cố định, từ chối khoảng cố định cho lượt dừng sớm. Kiểm cuối được ghi trong research-supplement/verification.json khi hoàn tất.
