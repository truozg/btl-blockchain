# Nguồn và bằng chứng hiện hành

Cập nhật 28/11/2026. Nhật ký mạng bị chặn ngày 25/11 ở archive/pre-20261128/kiem-chung-nguon.md là lịch sử, không mô tả dữ liệu đã thu ngày 27/11.

## Dữ liệu

Snapshot ens.eth: 51 đề xuất raw năm 2023–2025, lưu trong deliverables/research/raw.zip. Chọn 39 ID được tài liệu ENS chính thức liên kết, kho ensdomains/docs commit f3d1708ee21f84c0f075cd86351ee5a40d0f0f8f. proposal-review.json nối từng ID với tài liệu trong source-documents.zip. Không suy rằng 12 bản ghi không có liên kết là spam.

Có 13.649 phiếu lịch sử/đích, 27 đề xuất đích 2024–2025. 784/4049 phiếu đích ngoài H180 được ghi riêng. Timestamp là bản ghi phiếu còn lưu, chưa tái dựng đầy đủ lần bỏ phiếu đầu tiên.

## Kiểm chứng

dao_abm.artifacts kiểm checksum gói, run và processed. Test Git blob kiểm byte bằng chứng đã commit. Gói gốc bất biến; mã sửa và phân tích bổ sung có hồ sơ/checksum tại deliverables/research-supplement/provenance.json.

Anvil/Foundry 1.5.1, Solidity 0.8.30, chain local 31337. Receipt và comparison.json nối replay với checksum manifest nguồn. Không triển khai public testnet.

## Phương pháp và giới hạn

ODD áp dụng ở docs/odd.md. Tham khảo ODD protocol Grimm và cộng sự, DOI 10.18564/jasss.4259; Mesa 3.3.1; Snapshot API; Census tham khảo thu thập. Trạng thái kiểm nguồn trực tuyến của lượt thí điểm được giữ trong bản lưu trữ, không được coi là xác minh lại nguồn bên ngoài ngày 28/11.

Phân biệt dữ liệu quan sát, mô phỏng và kiểm logic hợp đồng. Đổi W thay định nghĩa H. Chỉ có 6 test, nhãn ngưỡng một phía và chưa lan truyền đầy đủ bất định hệ số. Kết quả không xác định quy mô tối ưu hoặc nhân quả trên DAO thực tế.
