# Từ điển dữ liệu thí điểm

Các trường dưới đây đến từ schema công khai đã kiểm. Bộ ENS hiện hành đã được thu, đối chiếu và đóng gói trong deliverables/research; xem docs/kiem-chung-nguon.md. Các giới hạn trường dữ liệu bên dưới vẫn áp dụng.

| Đối tượng và trường Snapshot | Định nghĩa và kiểm tra |
|---|---|
| `space.id`, `space.name` | ID và tên của đơn vị quan sát trên Snapshot. Kiểm tra ID trả về bằng ID yêu cầu và đối chiếu tài liệu DAO. |
| `proposal.id`, `proposal.space.id`, `title` | Định danh proposal và liên kết Space. Khóa đề xuất trong bộ tổng hợp là cặp space–proposal. Dùng tiêu đề để đối chiếu công khai. |
| `proposal.start`, `proposal.end`, `proposal.created` | Unix timestamp tính bằng giây. Chọn đề xuất theo `start`, xác minh `end > start`. `created` chỉ thời gian tạo đề xuất. |
| `proposal.state`, `privacy`, `scores_state` | Trạng thái thời gian, chế độ riêng tư và trạng thái điểm. Kiểm tra proposal đã đóng và phân biệt kết quả hiện có với điểm còn đang xử lý. |
| `proposal.type`, `choices` | Quy tắc biểu quyết và lựa chọn có thứ tự. Đồng thuận theo số địa chỉ chỉ tính theo loại có ánh xạ rõ ràng. |
| `proposal.votes`, `scores` | Số phiếu API báo cáo và điểm theo lựa chọn. So sánh số dòng thu thập với `votes`. Điểm có thể dùng trọng số và không dùng thay số địa chỉ. |
| `vote.id`, `voter`, `proposal.id`, `space.id` | ID dòng, địa chỉ ví và khóa liên kết. Giữ địa chỉ nguyên gốc trong raw. Chuẩn hóa chữ thường cho địa chỉ EVM trong xử lý. Kiểm trùng ID và nhóm theo space–proposal–voter. |
| `vote.created` | Timestamp của bản ghi phiếu Snapshot hiện trả về. Chưa xác minh độ chênh với lúc hệ thống ghi nhận và lần bỏ phiếu đầu tiên. |
| `vote.choice` | JSON có kiểu tùy cách biểu quyết. Với loại chọn đơn, kiểm chỉ số bắt đầu từ 1 và không vượt quá số lựa chọn. Chưa ép nhiều loại phiếu về một kiểu. |
| `vote.vp`, `vp_state` | Sức nặng phiếu và trạng thái tính. Giữ giá trị thiếu là thiếu. Tách sức nặng quan sát được khỏi quy tắc dựa trên số địa chỉ. |
| `vote.ipfs`, nhật ký `request_file`, `response_file`, `response_sha256` | Đầu mối truy xuất bản ghi. Raw được lưu nguyên byte nếu nhận được. Liên kết tới đoạn phản hồi bằng tên tệp và ID bản ghi. |

## Kiểm tra khi API mở

1. Chạy pilot mới. Xem `requests.jsonl` cùng `summary.json`. Kiểm số trang, thời gian, checksum, HTTP, lỗi GraphQL và ID trùng. Sắp xếp theo thời gian và giữ offset trong nhóm cùng timestamp theo resolver đã kiểm. Giữ một lần trích xuất riêng biệt nếu cần lặp lại để kiểm tính nhất quán.
2. Mở trang công khai của ít nhất một đề xuất trong mẫu mỗi DAO có dữ liệu. Ghi URL, giờ kiểm tra, ID, tiêu đề, mốc thời gian, trạng thái, số phiếu và nếu hiển thị thì một số phiếu ở đầu/cuối. Trích xuất mốc UTC và kiểm sai lệch do trình duyệt hiển thị theo múi giờ người xem. Trang ứng dụng và GraphQL có thể dựa vào cùng backend, nên cuộc đối chiếu này kiểm nhất quán giao diện và dữ liệu trả về. Dùng nguồn DAO công khai để xác minh bối cảnh và liên kết.
3. Kiểm số phiếu thiếu trường, bỏ ngoài hạn, bị ghi đè và sai quan hệ với proposal. Công cụ đếm riêng sự kiện đúng giây `end` để xác nhận quy tắc biên. Giữ dòng lỗi để kiểm toán. Chỉ tổng hợp sau khi đã định nghĩa luật loại dòng từ bằng chứng.
4. Kiểm phiếu sửa qua lịch sử `messages` và payload IPFS nếu truy xuất được và có thể nối với ID proposal. Bản ghi hiện hành chỉ cho biết phiếu còn hiệu lực theo FAQ. Nếu thiếu lịch sử đầy đủ, sử dụng nhãn thời điểm của phiếu cuối quan sát được, hoặc bỏ mục tiêu hiệu chỉnh hazard theo lần đầu nếu độ sai lệch chưa đánh giá được. Với kết quả đồng thuận cuối kỳ, cần đối chiếu lựa chọn cuối và trạng thái điểm.
5. Với mỗi space, báo số đề xuất, độ phủ theo tháng, bản ghi hợp lệ, thiếu, trùng, ngoài hạn, tỷ lệ đề xuất có đủ lịch sử và phân bố loại phiếu. Báo các hạn chế có thể ảnh hưởng tới ba tập thời gian. Chỉ lúc đó mới ghi quyết định chọn DAO và mở giai đoạn 2.

Dữ liệu raw của một lần trích xuất thành công mang nhãn **OBSERVED**. Các đếm và kiểm tra do mã tính từ raw mang nhãn **DERIVED**. Các hồ sơ lỗi truyền tải lưu làm bằng chứng, với checksum phản hồi để trống khi không có byte phản hồi.

## Bảng xử lý sau khi chọn DAO

| Tệp | Khóa và trường chính |
|---|---|
| `proposals.csv` | `space_id` và `id`, thời gian `start/end`, `state/type`, `title`, `choices_json`, `votes_reported`, trang nguồn. |
| `votes.csv.gz` | `space_id/proposal_id/vote_id`, `voter`, Unix `created`, `choice_json`, `voting_power`, trạng thái trọng số và trang nguồn. Phiếu hợp lệ tạm áp dụng `start ≤ created < end`. |
| `cohorts.csv` | Cặp `window/proposal_id`, thời điểm, độ lớn tập lịch sử, số proposal lịch sử, địa chỉ ngoài tập và số địa chỉ trong tập có phiếu. |
| `agents.csv.gz` | Cặp `window/proposal_id/address`, `activity` trong [0,1] và `vote_time` nếu tham gia. Trống khi không có phiếu hợp lệ của địa chỉ trong proposal. |
| `agreement.csv` | Proposal và loại phiếu, số địa chỉ, trường `status` của kiểm khả dụng, tỷ lệ phương án dẫn đầu `dominant_share` và tập phương án đồng dẫn đầu nếu có. Chỉ tính trên loại chọn đơn/cơ bản với chỉ số hợp lệ. |
| `provenance.json` | SHA-256 của manifest raw, cơ sở timestamp và các cờ chất lượng. |

Mã so sánh số dòng phiếu raw với tổng API, đồng thời từ chối hiệu chỉnh khi phát hiện ID trùng, nhiều dòng hợp lệ cho cùng địa chỉ–đề xuất hoặc liên kết sai. Các trường bắt buộc sai định dạng cần được điều tra bằng trang nguồn. Nếu thiếu lựa chọn hay trọng số, trường dẫn xuất giữ trạng thái thiếu. Không suy ra lựa chọn hoặc trọng số từ số lượt bỏ phiếu.
