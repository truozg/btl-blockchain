# Nhật ký kiểm chứng nguồn

Ngày kiểm tra 25/11/2026. **OBSERVED** ở đây bao gồm nội dung đã đọc trong tài liệu và phản hồi mạng đã nhận. Một nguồn mô tả DAO có thể xác minh định danh được công bố. Độ bao phủ dữ liệu biểu quyết cần được kiểm riêng từ API.

| Nguồn | Trạng thái | Quan sát và cách dùng |
|---|---|---|
| Tài liệu API Snapshot | PASS | Đọc được từ GitHub. Mô tả truy vấn space, proposals, votes, messages và giới hạn 60 yêu cầu/phút. [Tài liệu đã ghim](https://github.com/snapshot-labs/snapshot-docs/blob/1354a32a94cfa3b0613c2e8fc7e8c5725985fecf/tools/api/README.md) |
| Mã nguồn Snapshot Hub | PASS | Schema xác nhận trường truy vấn. Resolver sắp xếp theo timestamp rồi ID và có giới hạn offset. Đã kiểm ba truy vấn với schema công khai. Phiên bản đang triển khai ở máy chủ là UNVERIFIED. [Schema](https://github.com/snapshot-labs/snapshot-hub/blob/35216827e56ef714987fc6b552772e26e754eba7/src/graphql/schema.gql) · [Resolver đề xuất](https://github.com/snapshot-labs/snapshot-hub/blob/35216827e56ef714987fc6b552772e26e754eba7/src/graphql/operations/proposals.ts) · [Resolver phiếu](https://github.com/snapshot-labs/snapshot-hub/blob/35216827e56ef714987fc6b552772e26e754eba7/src/graphql/operations/votes.ts) |
| FAQ Snapshot về sửa phiếu | PASS | Trong thời gian bỏ phiếu, phiếu mới ghi đè phiếu trước. Một dòng hiện tại cho mỗi ví vẫn có thể che khuất lần tham gia đầu tiên. [FAQ](https://github.com/snapshot-labs/snapshot-docs/blob/1354a32a94cfa3b0613c2e8fc7e8c5725985fecf/faq/im-a-snapshot-user/voting.md) |
| Snapshot Hub trực tiếp | BLOCKED | Cả ba truy vấn `space` trả mã curl 56. Proxy báo CONNECT 403, curl ghi HTTP 000 vì không nhận HTTP từ endpoint GraphQL. [Nhật ký từng truy vấn](evidence/snapshot-proxy-20261125.jsonl) |
| DAO Ecosystem Census | PASS với README. BLOCKED với Zenodo | README ghi Snapshot được thu thập ngày 23–27/06/2023. Dùng phương pháp và cấu trúc dữ liệu để tham khảo. Bản ghi Zenodo, tệp và giấy phép dataset chưa được kiểm trực tiếp do CONNECT 403. [README đã ghim](https://github.com/Grasia/dao-ecosystem-census/blob/cd624b2588a1603646b56c3af1850317ba1103f1/README.md) · [Zenodo](https://zenodo.org/records/10794916) |
| Bài nghiên cứu đi kèm Census | BLOCKED với nhà xuất bản | README ghi *Concentration of Power and Participation in Online Governance: the Ecosystem of Decentralized Autonomous Organizations* và DOI bên dưới. Metadata nhà xuất bản và toàn văn là UNVERIFIED do CONNECT 403. [DOI](https://doi.org/10.1145/3589335.3651481) · [ACM](https://dl.acm.org/doi/10.1145/3589335.3651481) |
| Chuẩn ODD | BLOCKED | DOI do người dùng cung cấp. DOI và trang JASSS bị proxy chặn. Toàn văn và metadata là UNVERIFIED trong lượt này. [DOI](https://doi.org/10.18564/jasss.4259) |

## Ba space ứng viên

| DAO | ID xác nhận qua tài liệu công khai | Điểm cần kiểm tiếp | Dữ liệu Hub 2024–2025 |
|---|---|---|---|
| ENS DAO | `ens.eth`. Đề xuất 6.24.2 trong bộ tài liệu ENS có liên kết Snapshot theo ID này. | Có đề xuất dùng cơ chế đếm tùy chỉnh như 6.10. Kiểm loại phiếu trước khi dùng điểm đồng thuận. [6.24.2](https://github.com/ensdomains/docs/blob/f3d1708ee21f84c0f075cd86351ee5a40d0f0f8f/src/pages/dao/proposals/6.24.2.mdx) · [6.10](https://github.com/ensdomains/docs/blob/f3d1708ee21f84c0f075cd86351ee5a40d0f0f8f/src/pages/dao/proposals/6.10.mdx) | UNVERIFIED |
| Arbitrum DAO | `arbitrumfoundation.eth` trong hướng dẫn của Foundation. | Snapshot được tài liệu mô tả là bước thăm dò ngoài chuỗi (temperature check). Giữ kết luận trên quần thể đề xuất được quan sát ở bước đó. [Hướng dẫn](https://github.com/ArbitrumFoundation/docs/blob/7cea494c5cf64f9141af8feea4fc4810dc3d20f3/content/docs/how-tos/create-submit-dao-proposal.mdx) | UNVERIFIED |
| GnosisDAO | `gnosis.eth` trong tài liệu yêu cầu của GnosisDAO. | Kiểm loại đề xuất và mức bao phủ của space trong kỳ nghiên cứu. [Tài liệu GnosisDAO](https://github.com/gnosis/dao/blob/4d1a010fe79aa289db15b23857b1db4e0b0e0509/daorequirements.md) | UNVERIFIED |

Chưa chọn DAO. Chưa có số đề xuất hoặc số phiếu quan sát được cho bất kỳ ứng viên nào trong lượt thí điểm.

## SHA-256 của tài liệu đọc từ GitHub

| Tệp nguồn | SHA-256 |
|---|---|
| Snapshot API README | `dcad9e419a9b6b82ebbf79030d46904a10efd4e53f9f1e2521f9ea6d0d6bf450` |
| DAO Ecosystem Census README | `97c71fca07dcbe74b93d8613b42e6168a8b671acaba1f9bbce6d9f2465a49e63` |

## Tái kiểm schema đã ghim

Thí điểm thực tế chỉ cần Python và curl. Bước kiểm schema độc lập sau dùng `graphql-core` trong thư mục tạm. SHA-256 dưới đây là của schema nguồn GitHub, không phải checksum dataset.

```bash
check_dir=$(mktemp -d)
curl -fsSL 'https://raw.githubusercontent.com/snapshot-labs/snapshot-hub/35216827e56ef714987fc6b552772e26e754eba7/src/graphql/schema.gql' -o "$check_dir/schema.gql"
printf '%s  %s\n' '73f65421d6f97d37cc1fa7243b5ee71cb270e8b418b4d5431681b4a1b4c3d483' "$check_dir/schema.gql" | sha256sum -c
python3 -m pip install --target "$check_dir/vendor" graphql-core==3.2.8
PYTHONPATH="$check_dir/vendor" python3 - "$check_dir/schema.gql" <<'PY'
from pathlib import Path
import sys
from graphql import build_schema, parse, validate
from scripts.snapshot_pilot import SPACE, PROPOSALS, VOTES
schema = build_schema(Path(sys.argv[1]).read_text())
for query in (SPACE, PROPOSALS, VOTES):
    document = parse(query)
    errors = validate(schema, document)
    if errors:
        raise SystemExit(errors)
    print(document.definitions[0].name.value)
PY
```

Bản nháp mạng của môi trường đã lưu quyền truy cập giới hạn cho `hub.snapshot.org`, `snapshot.box`, `zenodo.org`, `doi.org`, `dl.acm.org`, `www.jasss.org` và `www.gnosis.io`. Các quyền này phục vụ API và đối chiếu với nguồn. Công cụ lưu bản nháp yêu cầu xuất bản trước khi xác nhận cấu hình có hiệu lực. Sau khi lưu bản nháp, lần chạy thí điểm vẫn gặp CONNECT 403.
