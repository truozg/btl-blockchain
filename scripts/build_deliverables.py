"""Build the Word and PowerPoint deliverables from verified local Anvil receipts."""
import gzip
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.shared import Inches as WordInches, Pt as WordPt
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables"
TITLE = "Khảo sát ảnh hưởng của quy mô tổ chức phi tập trung"
SUBTITLE = "Investigating the Impact of Organizational Size on Decentralized Autonomous Organizations"

SECTIONS = [
    ("Phạm vi và câu hỏi nghiên cứu",
     "Bài tập lớn chủ đề 4 sử dụng mô hình dựa trên tác nhân (ABM) để nghiên cứu mối liên hệ "
     "giữa quy mô, tỷ lệ tham gia và việc đạt ngưỡng biểu quyết. Quy mô có ba nghĩa cần tách "
     "riêng: tổng địa chỉ đủ điều kiện, số địa chỉ hoạt động đã quan sát từ lịch sử và số tác "
     "nhân trong mô phỏng. Kiểm thử Solidity đo chi phí của quy tắc một địa chỉ một phiếu."),
    ("Nguồn và tiêu chí chọn DAO",
     "ENS DAO (ens.eth), Arbitrum DAO (arbitrumfoundation.eth) và GnosisDAO (gnosis.eth) "
     "đã xác nhận ID qua tài liệu. Cả ba yêu cầu GraphQL bị proxy từ chối CONNECT 403 trước "
     "khi nhận phản hồi Hub. Phạm vi đề xuất là kỳ mở trong năm 2025, với lịch sử từ 2024. "
     "Chỉ chốt một DAO sau khi kiểm số đề xuất, độ phủ theo thời gian, độ đầy đủ của phiếu và "
     "đối chiếu nguồn công khai. README của DAO Ecosystem Census ghi đợt Snapshot diễn ra "
     "tháng 6/2023. Vì vậy, dữ liệu đợt đó nằm ngoài kỳ nghiên cứu."),
    ("Định nghĩa dữ liệu",
     "Tại thời điểm mở S, chỉ dùng các phiếu trong [S−W, S) của đề xuất đã đóng trước S. "
     "W chính là 90 ngày, kiểm độ nhạy ở 60 và 180 ngày. Mẫu số của tỷ lệ tham gia là số địa "
     "chỉ trong tập lịch sử độc lập với phiếu của đề xuất đang xét. Tách số địa chỉ ngoài tập "
     "lịch sử và các đề xuất có mẫu số bằng 0. Phiếu hiện hành có thể ghi đè phiếu trước. "
     "Nếu chưa tái dựng lịch sử, thời điểm quan sát cần được gọi là thời điểm phiếu còn lưu."),
    ("Đặc tả ABM theo ODD",
     "Mỗi tác nhân có ID, đặc trưng hoạt động a(i), trạng thái đã bỏ phiếu và mốc kỳ bỏ phiếu. "
     "Trong M0, h(i,t) = sigmoid(α(t) + β₁a(i)). M1 thêm β₂F(t−1), trong đó F là tỷ lệ đã "
     "tham gia cuối kỳ trước. Mỗi kỳ bắt đầu với cùng tín hiệu trễ cho mọi tác nhân và cập "
     "nhật các quyết định đồng thời. Hệ số lấy từ log-loss có phạt L2 trên tập nguy cơ. "
     "β₂ chỉ có vai trò dự báo vì có thể phản ánh dị biệt đề xuất hoặc xu hướng chung."),
    ("Thiết kế thực nghiệm và kiểm định",
     "Chia theo thời điểm mở gần 60/20/20, giữ nhóm mở cùng thời điểm và bỏ nhãn còn mở ở "
     "mốc chia. Dùng Brier và MAE để chọn M0/M1 trên validation. Đánh giá tập test bằng tỷ lệ "
     "cuối kỳ, quỹ đạo và ngưỡng. Đặt B=12 khoảng thời gian tương đối, quy mô 20 đến 1.000 tác "
     "nhân và thử ngưỡng 10%, 20%, 30%. Mỗi kịch bản bắt đầu 100 lần lặp, tăng đến khi đạt "
     "mục tiêu sai số Monte Carlo hoặc tới giới hạn đã định. Các lần không đạt ngưỡng vẫn "
     "đóng góp vào mẫu số xác suất và được ghi kiểm duyệt bên phải."),
    ("Giới hạn và khả năng phản biện",
     "Quy mô hoạt động phụ thuộc loại đề xuất, tần suất và phạm vi quản trị của từng Snapshot "
     "space. Một địa chỉ có thể đại diện nhiều người. Đồng thuận chỉ mô tả loại phiếu có thể "
     "quy đổi nhất quán theo địa chỉ. Chưa dùng kết quả ABM để kết luận về mức tham gia, "
     "nhân quả, quy mô tối ưu hoặc độ ổn định của lựa chọn phiếu. Anvil có hardfork, cấu hình "
     "và mô hình phí riêng. Số đo Gas tại đây chỉ áp dụng cho hợp đồng và cấu hình đã kiểm."),
]


def verified_gas():
    directory = OUT / "anvil"
    manifest = json.loads((directory / "manifest.json").read_text())
    for name, expected in manifest["outputs_sha256"].items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Output checksum mismatch: {name}")
    with gzip.open(directory / "receipts.jsonl.gz", "rt") as stream:
        receipts = [json.loads(line) for line in stream]
    hashes = {r["receipt"]["transactionHash"]: r for r in receipts}
    if len(receipts) != manifest["receipt_count"] or len(hashes) != len(receipts):
        raise ValueError("Receipt count or transaction uniqueness differs from manifest")
    if any(r["receipt"]["status"] != "0x1" for r in receipts):
        raise ValueError("An Anvil receipt did not succeed")
    frame = pd.read_csv(directory / "gas.csv")
    for row in frame.itertuples():
        checks = {"deploy": (row.deploy_tx, row.deploy_gas),
                  "create": (row.create_tx, row.create_gas),
                  "finalize": (row.finalize_tx, row.finalize_gas)}
        for kind, (tx, gas) in checks.items():
            evidence = hashes[tx]
            if (evidence["operation"] != kind or evidence["n"] != row.n
                or int(evidence["receipt"]["gasUsed"], 16) != gas):
                raise ValueError(f"Invalid {kind} evidence for {row.n}")
        votes = [r for r in receipts if r["n"] == row.n and r["profile"] == row.profile
                 and r["operation"] == "vote"]
        total = sum(int(r["receipt"]["gasUsed"], 16) for r in votes)
        yes = sum(r["support"] for r in votes)
        if (len(votes) != row.ballots or yes != row.yes or len(votes) - yes != row.no
            or total != row.vote_sum_gas or total + row.create_gas + row.finalize_gas != row.proposal_total_gas
            or int(row.quorum) != (len(votes) * 10000 >= row.quorum_bp * row.n)
            or int(row.passed) != (row.quorum and row.yes > row.no) or not row.python_match):
            raise ValueError(f"Invalid vote evidence for {row.n}, {row.profile}")
    return frame, manifest


def gas_chart(frame):
    palette = ("#067c69", "#245693")
    fig, axes = plt.subplots(1, 2, figsize=(10.7, 4), layout="constrained")
    quarter = frame[frame.profile == "quarter_turnout"]
    axes[0].plot(quarter.n, quarter.deploy_gas / 1e6, "o-", color=palette[0], label="Triển khai")
    axes[0].plot(quarter.n, quarter.proposal_total_gas / 1e6, "o-", color=palette[1],
                 label="Tổng mỗi đề xuất (~25% bỏ phiếu)")
    axes[0].set(ylabel="Triệu Gas", title="Chi phí theo quy mô")
    axes[0].legend(fontsize=8, loc="upper left")
    handles = {"quarter_turnout": "~25% bỏ phiếu", "below_quorum": "~10% bỏ phiếu"}
    for color, (name, profile) in zip(palette, frame.groupby("profile")):
        axes[1].plot(profile.n, profile.vote_mean_gas / 1000, "o-", color=color, label=handles[name])
    axes[1].set(ylabel="Nghìn Gas/phiếu", title="Chi phí trung bình của một phiếu")
    axes[1].legend(fontsize=8)
    for axis in axes:
        axis.set_xlabel("Số thành viên cố định")
        axis.grid(alpha=.25)
    path = OUT / "gas-anvil.png"
    fig.savefig(path, dpi=190, facecolor="white")
    plt.close(fig)
    return path


def result_notes(frame, manifest):
    quarter = frame[frame.profile == "quarter_turnout"].sort_values("n")
    smallest, largest = quarter.iloc[0], quarter.iloc[-1]
    return [
        f"Đối chiếu khớp {sum(frame.python_match)}/{len(frame)} kịch bản. "
        f"Có {manifest['receipt_count']} receipt thành công trên Anvil.",
        f"Gas triển khai tăng từ {smallest.deploy_gas:,} ở N={smallest.n} "
        f"lên {largest.deploy_gas:,} ở N={largest.n}. Constructor ghi quyền thành viên cho từng địa chỉ.",
        f"Trong nhóm khoảng 25% tham gia, Gas trung bình mỗi phiếu giảm từ "
        f"{smallest.vote_mean_gas:,.0f} xuống {largest.vote_mean_gas:,.0f}. "
        "Chi phí khởi tạo bộ đếm ở vài phiếu đầu được phân bổ trên nhiều phiếu hơn. "
        "Hàm bỏ phiếu không duyệt danh sách thành viên.",
        "Gas tạo đề xuất thứ nhất và thứ hai khác nhau do trạng thái lưu trữ khác nhau. "
        "Mỗi N chạy một lần triển khai. Bảng tổng Gas đề xuất gồm tạo, các phiếu và kết thúc.",
    ]


def write_word(frame, manifest, chart, notes):
    doc = Document()
    font = doc.styles["Normal"].font
    font.name, font.size = "Calibri", WordPt(11)
    doc.add_heading(TITLE, 0)
    doc.add_paragraph(SUBTITLE)
    doc.add_paragraph("Báo cáo tiến độ và kết quả kiểm thử đã xác minh • 25/11/2026", style="Subtitle")
    doc.add_heading("Tóm tắt", 1)
    doc.add_paragraph(
        "ABM đã được đặc tả, lập trình và kiểm thử kỹ thuật. Thu thập dữ liệu thực tế "
        "gặp giới hạn quyền mạng. Kết quả định lượng hiện có đến từ hợp đồng biểu quyết "
        "đã triển khai cục bộ. " + notes[0])
    for index, (heading, paragraph) in enumerate(SECTIONS[:-1], 1):
        doc.add_heading(f"{index}. {heading}", 1)
        doc.add_paragraph(paragraph)
    doc.add_heading("6. Thực nghiệm Blockchain", 1)
    doc.add_paragraph(
        "Anvil 1.5.1, Solidity 0.8.30, hardfork Prague, chain ID 31337. Thử 6 quy mô. "
        "Mỗi hợp đồng tạo hai đề xuất có khoảng 25% và 10% địa chỉ tham gia, ngưỡng 20%. "
        "Các lựa chọn được xác định trước. Python và Solidity đối chiếu tổng số phiếu, "
        "đạt ngưỡng và đa số. Forge kiểm 9 trường hợp, trong đó một test chạy 256 mẫu fuzz.")
    for note in notes:
        doc.add_paragraph(note, style="List Bullet")
    doc.add_picture(str(chart), width=WordInches(6.3))
    doc.add_paragraph("Hình 1. Gas dẫn xuất từ các receipt Anvil thành công.", style="Caption")
    quarter = frame[frame.profile == "quarter_turnout"].sort_values("n")
    table = doc.add_table(rows=1, cols=4)
    table.style = "Light Shading Accent 1"
    for cell, name in zip(table.rows[0].cells, ("N", "Số phiếu", "Gas triển khai", "Gas/phiếu TB")):
        cell.text = name
    for row in quarter.itertuples():
        for cell, value in zip(table.add_row().cells,
                               (str(row.n), str(row.ballots), f"{row.deploy_gas:,}",
                                f"{row.vote_mean_gas:,.0f}")):
            cell.text = value
    doc.add_heading("7. " + SECTIONS[-1][0], 1)
    doc.add_paragraph(SECTIONS[-1][1])
    doc.add_heading("8. Phân loại dữ liệu và trạng thái", 1)
    rows = [
        ("OBSERVED", "Tài liệu đã đọc, báo lỗi mạng và receipt local."),
        ("DERIVED", "Thống kê Gas, kết quả đối chiếu và bảng từ receipt."),
        ("ASSUMPTION", "Đại diện quy mô bằng địa chỉ hoạt động trước đề xuất."),
        ("SCENARIO", "Quy mô, ngưỡng, cửa sổ và lựa chọn lập sẵn cho test Anvil."),
        ("SIMULATED", "Chưa có kết quả ABM trên dữ liệu quan sát."),
        ("UNVERIFIED", "Đề xuất, phiếu 2024–2025 và nội dung nhà xuất bản chưa truy cập được."),
    ]
    for label, explanation in rows:
        item = doc.add_paragraph()
        item.add_run(label + " ").bold = True
        item.add_run(explanation)
    doc.add_paragraph(
        "Bước còn phụ thuộc quyền truy cập là chạy lại pilot, đối chiếu đề xuất, chốt DAO, "
        "tải raw, xử lý phiếu sửa và chạy đánh giá độc lập. Mã nguồn và lệnh nằm ở README.")
    doc.add_heading("Tài liệu và hồ sơ kiểm chứng", 1)
    for reference in (
        "Slide B2 Mô Hình Hoá & Mô Phỏng Hệ Phi Tập Trung v2, ảnh hướng dẫn và bảng chủ đề.",
        "Snapshot GraphQL, tài liệu và FAQ. https://github.com/snapshot-labs/snapshot-docs",
        "DAO Ecosystem Census, README. https://github.com/Grasia/dao-ecosystem-census",
        "ODD, DOI do đề bài dẫn. Toàn văn chưa xác minh. https://doi.org/10.18564/jasss.4259",
        "Nhật ký nguồn (docs/kiem-chung-nguon.md) và manifest (deliverables/anvil/manifest.json).",
    ):
        doc.add_paragraph(reference, style="List Bullet")
    doc.save(OUT / "bao-cao.docx")


def write_slides(chart, notes):
    ppt = Presentation()
    ppt.slide_width, ppt.slide_height = Inches(13.33), Inches(7.5)

    def add_text(slide, lines, x, y, w, h, size, color, bold=False):
        text = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
        text.word_wrap = True
        for i, line in enumerate(lines):
            p = text.paragraphs[0] if i == 0 else text.add_paragraph()
            p.text = line
            p.font.name, p.font.size, p.font.bold = "Calibri", Pt(size), bold
            p.font.color.rgb = RGBColor.from_string(color)
            p.space_after = Pt(22)

    def slide(title, lines=(), footer=None):
        s = ppt.slides.add_slide(ppt.slide_layouts[6])
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = RGBColor.from_string("F6F8F6")
        add_text(s, [title], .65, .52, 12, 1.2, 35, "12342A", True)
        if lines:
            add_text(s, lines, .8, 1.92, 11.75, 4.68, 25, "1E3632")
        if footer:
            add_text(s, [footer], .8, 6.97, 11.9, .26, 11, "49655C")
        return s

    slide(TITLE, [SUBTITLE, "Chủ đề 4 · Agent-Based Modeling",
                  "Phương pháp nghiên cứu và kết quả kiểm thử Blockchain đã xác minh"],
          "Phạm vi dữ liệu đề xuất: 2025, lịch sử từ 2024")
    slide("Quy mô nào đang được đo?", [
        "Trong dữ liệu: địa chỉ hoạt động trong 90 ngày trước đề xuất.",
        "Trong ABM: 20, 50, 100, 250, 500, 1.000 tác nhân.",
        "Tỷ lệ tham gia = địa chỉ trong tập lịch sử có phiếu / số địa chỉ trong tập lịch sử.",
        "Đo thêm thời gian và xác suất đạt ngưỡng, cùng độ biến động giữa các lần chạy.",
    ], "Dùng cửa sổ 60 và 180 ngày để kiểm tra độ nhạy.")
    slide("Ba DAO ứng viên", [
        "ENS DAO · ens.eth",
        "Arbitrum DAO · arbitrumfoundation.eth, bao phủ bước temperature check trên Snapshot.",
        "GnosisDAO · gnosis.eth",
        "GraphQL gặp CONNECT 403. Số đề xuất và độ đầy đủ của phiếu vẫn chưa xác minh.",
    ], "Nguồn định danh và nhật ký truy vấn: docs/kiem-chung-nguon.md")
    slide("M0 và M1 dùng cùng ABM", [
        "M0: sigmoid(α(t) + β₁a(i))",
        "M1: sigmoid(α(t) + β₁a(i) + β₂F(t−1))",
        "Mỗi tác nhân bỏ phiếu tối đa một lần. Cập nhật đồng thời sau từng kỳ.",
        "F(t−1) là tỷ lệ tham gia cuối kỳ trước. β₂ có ý nghĩa dự báo.",
    ], "Đặc tả ODD: docs/odd.md")
    slide("Kiểm định theo trật tự thời gian", [
        "Chia gần 60/20/20. Bỏ nhãn đề xuất chưa đóng tại mốc chia.",
        "Chọn M0/M1 theo Brier và MAE trên phần validation. Giữ phần test tới khi khóa mô hình.",
        "Chạy từ 100 lần mỗi tổ hợp. Lưu seed, sai số Monte Carlo và trường hợp không đạt ngưỡng.",
        "Hiệu chỉnh và chạy trên DAO thật đang chờ dữ liệu.",
    ], "Cấu hình: configs/experiment.json")
    slide("Quy tắc biểu quyết chạy trên Anvil", [
        "Tư cách cố định. Một địa chỉ thử nghiệm một phiếu. Ngưỡng tham gia 20%.",
        "Hai hồ sơ tham gia thử tại mỗi N: khoảng 25% và khoảng 10%.",
        notes[0],
        "Forge: 9 test đạt, gồm một test kiểm bằng 256 mẫu fuzz.",
    ], "Anvil 1.5.1 · Solidity 0.8.30 · Hardfork Prague")
    s = slide("Gas tăng chủ yếu ở khâu khởi tạo thành viên", footer="Nguồn: deliverables/anvil/gas.csv và receipts.jsonl.gz")
    s.shapes.add_picture(str(chart), Inches(.9), Inches(1.46), width=Inches(11.35))
    add_text(s, ["Biểu đồ dùng Gas từ giao dịch local của hợp đồng đã thử."],
             .95, 6.02, 11.2, .55, 17, "1E3632")
    slide("Giới hạn và phần cần hoàn tất", [
        "Phiếu bị ghi đè có thể làm muộn timestamp đang quan sát.",
        "Quyền mạng cần có hiệu lực trước khi chọn DAO và kiểm dữ liệu gốc.",
        "12 kịch bản đã kiểm chỉ xác nhận logic Python–Solidity của môi trường thử.",
        "Thực nghiệm ABM và kết luận về quy mô DAO còn chờ đầu vào đã xác minh.",
    ], "Demo và câu hỏi phản biện: docs/phan-bien.md")
    ppt.save(OUT / "thuyet-trinh.pptx")


def main():
    frame, manifest = verified_gas()
    chart = gas_chart(frame)
    notes = result_notes(frame, manifest)
    write_word(frame, manifest, chart, notes)
    write_slides(chart, notes)
    print(f"Verified {manifest['receipt_count']} receipts and rendered both documents.")


if __name__ == "__main__":
    raise SystemExit('Historical stage-one builder is disabled. Use scripts/build_research_report.py for the current verified study; see README.md for the current slides.')
