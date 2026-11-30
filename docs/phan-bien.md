# Demo và câu hỏi phản biện hiện hành

Cập nhật 28/11/2026. Hướng dẫn này áp dụng cho ENS; bản trước nằm trong archive/pre-20261128.

## Demo

1. Chạy `.venv/Scripts/python.exe scripts/demo.py`. M1/W180/N20/12 bước cho 5 phiếu, ngưỡng 20% cần 4 phiếu.
2. Chạy replay theo README vào thư mục mới. comparison.json ghi Python và Solidity khớp: 3 đồng ý, 2 phản đối, đã chốt và thông qua. Yes/no là kịch bản riêng.
3. Mở deliverables/research-supplement/figures/abm-sensitivity-m1.png. M1 tại N1000 có trung bình 23,86% với W180, 48,72% với W90, 54,14% với W60. Đổi W đổi H và hồ sơ hoạt động.
4. Đọc evaluation/metrics.csv: MAE test baseline 22,53; M0 11,85; M1 13,79 điểm phần trăm. Giữ M1 đã chọn trên validation.

## Câu hỏi khi bảo vệ

- N đo gì? Số tác nhân đại diện địa chỉ từng hoạt động theo H, không phải số người duy nhất hay toàn bộ thành viên DAO.
- Vì sao W180? W90 có 5 H rỗng, W180 không có trong mẫu chính. Chọn trước fit, giữ W90/60 làm độ nhạy.
- Nhóm đông luôn tốt hơn? Chỉ giảm dao động của tỷ lệ trong luật cố định. Chưa đo chất lượng quyết định hay quy mô tối ưu.
- 24% áp dụng chung? Không. Mức và chiều của một ngưỡng cụ thể nhạy với cách định nghĩa lịch sử.
- M1 chứng minh hiệu ứng đám đông? Chưa; đây là tín hiệu dự báo, có thể phản ánh bối cảnh đề xuất.
- Brier bằng 0 có hoàn hảo? Không. Cả 6 test cùng đạt các ngưỡng, chưa kiểm được nhận diện trường hợp không đạt.
- Khoảng mô phỏng có chắc chắn ngoài đời? Không; điều kiện trên hệ số fit, chưa gồm đầy đủ bất định hệ số/dữ liệu.
- N nào ngoại suy? Train chính 150–1392; N20/50/100 ngoại suy về nhóm nhỏ.
- 0/1000 có bất khả thi? Không; cận trên Wilson 95% khoảng 0,38%.
- Blockchain xác nhận gì? Logic EVM và sự nhất quán khi phát lại local; không xác nhận mô hình hành vi hoặc mạng nhiều node.

Bài nói ở deliverables/Kich-ban-thuyet-trinh-5-phut-DAO.docx. Ngân sách 5 phút gồm chuyển slide, cần bấm giờ diễn tập.
