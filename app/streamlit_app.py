"""DAO Governance Simulator — Streamlit web interface over real dao_abm and Anvil."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.backend import (
    DEFAULT_PACKAGE,
    AnvilSession,
    create_abm_session,
    format_receipt_rows,
    interpret_abm_run,
    interpret_monte_carlo_mini,
    load_research_package,
    run_monte_carlo_mini,
)
from dao_abm.model import quorum_count

st.set_page_config(
    page_title="DAO Governance Simulator",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
.hero-card {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    color: #f8fafc;
    padding: 1.4rem 1.6rem;
    border-radius: 12px;
    border: 1px solid #334155;
    margin-bottom: 1.2rem;
}
.hero-card h1 {
    margin: 0 0 0.35rem 0;
    font-size: 1.75rem;
    color: #f8fafc;
}
.hero-card p {
    margin: 0;
    color: #cbd5e1;
    font-size: 0.98rem;
}
.pipeline-box {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 0.9rem 1rem;
    height: 100%;
}
.pipeline-step {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    color: #0369a1;
    letter-spacing: 0.04em;
}
.pipeline-title {
    font-size: 1.02rem;
    font-weight: 700;
    color: #0f172a;
    margin: 0.2rem 0 0.35rem 0;
}
.pipeline-desc {
    font-size: 0.88rem;
    color: #334155;
    margin: 0;
}
</style>
"""


@st.cache_data(show_spinner=False)
def get_research_data():
    return load_research_package(DEFAULT_PACKAGE)


def _init_state(data: dict) -> None:
    if "abm_session" not in st.session_state:
        manifest = data["manifest"]
        primary = manifest["primary_design"]
        selected_model = manifest["selections"][primary]["selected"]
        st.session_state.abm_session = create_abm_session(
            manifest=manifest,
            processed_dir=DEFAULT_PACKAGE / "processed",
            design_id=primary,
            model_name=selected_model,
            n=20,
            quorum_bp=2000,
        )
    if "anvil_session" not in st.session_state:
        st.session_state.anvil_session = AnvilSession()


def render_overview(data: dict) -> None:
    manifest = data["manifest"]
    scenarios = data["scenarios"]
    metrics = data["metrics"]
    replay_cmp = data["replay_comparison"]
    gas = data["gas"]

    st.markdown(
        """
        <div class="hero-card">
            <h1>DAO Governance Simulator — ENS ABM &amp; Anvil</h1>
            <p>Khảo sát ảnh hưởng của quy mô DAO (N) đến tỷ lệ tham gia bỏ phiếu và xác suất đạt ngưỡng (quorum) bằng mô hình dựa trên tác nhân (ABM), dữ liệu thực tế ENS Snapshot và đối chiếu thực thi Solidity trên Anvil local.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Đề xuất ENS (lịch sử + đích)", "39 đề xuất", "13.649 phiếu hợp lệ")
    c2.metric("Đề xuất đích (2024–2025)", "27 đề xuất", "16 train · 5 val · 6 test")
    c3.metric("Quỹ đạo Monte Carlo", "72.000 lượt", f"{len(scenarios) * 1000 // 3:,} lượt / ngưỡng")
    c4.metric(
        "Đối chiếu Python – Solidity",
        "Khớp 100%" if replay_cmp.get("match") else "Lệch",
        f"{len(gas)} kịch bản Anvil",
    )

    st.subheader("Kiến trúc hệ thống & Luồng tái lập")
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        st.markdown(
            """
            <div class="pipeline-box">
                <div class="pipeline-step">Bước 1 · Dữ liệu thực</div>
                <div class="pipeline-title">ENS Snapshot</div>
                <p class="pipeline-desc">39 đề xuất liên kết tài liệu chính thức (2023–2025). Trích xuất hoạt động lịch sử theo cửa sổ W180/W90/W60.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p2:
        st.markdown(
            """
            <div class="pipeline-box">
                <div class="pipeline-step">Bước 2 · Hiệu chỉnh ABM</div>
                <div class="pipeline-title">Logistic &amp; Mesa</div>
                <p class="pipeline-desc">Khớp mô hình độc lập (M0) và tương tác theo kỳ trước (M1) trên 16 đề xuất train; chọn mô hình trên 5 validation.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p3:
        st.markdown(
            """
            <div class="pipeline-box">
                <div class="pipeline-step">Bước 3 · Thí nghiệm</div>
                <div class="pipeline-title">Monte Carlo (N=20..1000)</div>
                <p class="pipeline-desc">Mô phỏng 1.000 quỹ đạo mỗi cấu hình qua 12 kỳ (B12) để đo trung bình, SD và xác suất vượt ngưỡng 10%/20%/30%.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p4:
        st.markdown(
            """
            <div class="pipeline-box">
                <div class="pipeline-step">Bước 4 · On-chain</div>
                <div class="pipeline-title">Solidity &amp; Anvil</div>
                <p class="pipeline-desc">Triển khai DaoVote.sol lên Anvil local, phát lại từng phiếu ABM theo timestamp và đối chiếu kết quả cuối kỳ.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    col_left, col_right = st.columns([1.15, 1])

    with col_left:
        st.subheader("Kết quả chính trên cấu hình chuẩn (W180 / B12)")
        w180_m1 = scenarios[
            (scenarios["design_id"] == "w180-b12-pairs")
            & (scenarios["model"] == "M1")
            & (scenarios["threshold_bp"] == 2000)
        ].sort_values("n")
        w180_m1_q30 = scenarios[
            (scenarios["design_id"] == "w180-b12-pairs")
            & (scenarios["model"] == "M1")
            & (scenarios["threshold_bp"] == 3000)
        ].sort_values("n")

        summary_df = pd.DataFrame(
            {
                "Quy mô N": w180_m1["n"].values,
                "Tỷ lệ TB (%)": (w180_m1["mean_turnout"].values * 100).round(2),
                "SD (điểm %)": (w180_m1["sd_turnout"].values * 100).round(2),
                "P(đạt 20%)": (w180_m1["quorum_probability"].values * 100).round(1),
                "P(đạt 30%)": (w180_m1_q30["quorum_probability"].values * 100).round(1),
            }
        )
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

    with col_right:
        st.subheader("Sai số dự báo trên 6 đề xuất Test (W180/B12)")
        test_rows = metrics[
            (metrics["stage"] == "test") & (metrics["design_id"] == "w180-b12-pairs")
        ][["model", "mae", "path_mae", "brier_3000"]].copy()
        test_rows["MAE cuối kỳ (đpt)"] = (test_rows["mae"] * 100).round(2)
        test_rows["Path MAE (đpt)"] = (test_rows["path_mae"] * 100).round(2)
        test_rows["Brier 30%"] = test_rows["brier_3000"].round(4)
        st.dataframe(
            test_rows[["model", "MAE cuối kỳ (đpt)", "Path MAE (đpt)", "Brier 30%"]],
            use_container_width=True,
            hide_index=True,
        )
        st.info(
            f"**Ghi chú khoa học:** `{manifest['primary_design']}` chọn **M1** theo validation "
            "(tránh chọn lại bằng test). Kết quả phản ánh hiệu ứng quy mô hữu hạn trên luật và "
            "hệ số đã khớp — không suy diễn thành quan hệ nhân quả cho mọi DAO ngoài thực tế."
        )


def _build_agent_grid_figure(agents_df: pd.DataFrame, current_step: int, just_voted_ids: set[int]) -> go.Figure:
    n = len(agents_df)
    cols = min(25, max(5, math.ceil(math.sqrt(n * 1.4))))
    rows = math.ceil(n / cols)

    xs, ys, colors, texts = [], [], [], []
    for _, row in agents_df.iterrows():
        idx = int(row["agent_id"])
        r = idx // cols
        c = idx % cols
        xs.append(c)
        ys.append(rows - 1 - r)
        voted = bool(row["voted"])
        if idx in just_voted_ids:
            colors.append(2)
            state_lbl = f"Vừa vote ở kỳ {current_step}"
        elif voted:
            colors.append(1)
            state_lbl = f"Đã vote ở kỳ {int(row['vote_bin'])}"
        else:
            colors.append(0)
            state_lbl = "Chưa bỏ phiếu"
        texts.append(
            f"Agent #{idx}<br>{state_lbl}<br>Activity: {row['activity']:.3f}<br>"
            f"P(bin 1): {row['first_bin_prob']:.3f}"
        )

    colorscale = [
        [0.0, "#e2e8f0"],
        [0.49, "#e2e8f0"],
        [0.5, "#2563eb"],
        [0.89, "#2563eb"],
        [0.9, "#16a34a"],
        [1.0, "#16a34a"],
    ]
    fig = go.Figure(
        data=go.Scatter(
            x=xs,
            y=ys,
            mode="markers",
            marker=dict(
                size=16 if n <= 100 else (10 if n <= 300 else 6),
                symbol="square",
                color=colors,
                colorscale=colorscale,
                cmin=0,
                cmax=2,
                line=dict(width=0.6, color="#ffffff"),
            ),
            text=texts,
            hoverinfo="text",
        )
    )
    fig.update_layout(
        height=max(240, min(460, rows * 28 + 60)),
        margin=dict(l=10, r=10, t=30, b=10),
        title="Trạng thái từng tác nhân (Xám: chưa vote · Xanh dương: đã vote · Xanh lá: vừa vote kỳ này)",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        plot_bgcolor="#ffffff",
    )
    return fig


def render_abm_simulation(data: dict) -> None:
    manifest = data["manifest"]
    selections = manifest["selections"]
    design_options = list(selections.keys())

    st.header("ABM Simulation — Mô phỏng tương tác từng kỳ")
    st.caption(
        "Chạy trực tiếp lớp `dao_abm.model.Participation` (Mesa) với hệ số đã hiệu chỉnh và tập hoạt động lịch sử thật của ENS."
    )

    with st.container(border=True):
        c1, c2, c3, c4, c5 = st.columns([1.4, 0.9, 1.0, 0.9, 0.9])
        design_id = c1.selectbox(
            "Thiết kế dữ liệu",
            design_options,
            index=design_options.index(manifest["primary_design"]),
        )
        model_name = c2.selectbox("Mô hình", ["M1", "M0"], index=0)
        n_agents = c3.select_slider(
            "Quy mô DAO (N)",
            options=[5, 10, 20, 50, 100, 250, 500, 1000],
            value=20,
        )
        quorum_pct = c4.selectbox("Ngưỡng quorum", [10, 20, 30], index=1, format_func=lambda x: f"{x}%")
        seed_val = c5.number_input("Seed", min_value=0, value=int(manifest["config"]["seed"]), step=1)

        b1, b2, b3, b4 = st.columns([1, 1, 1, 2])
        reset_clicked = b1.button("🔄 Khởi tạo / Reset", use_container_width=True)
        step_clicked = b2.button("⏭️ Bước tiếp (+1 kỳ)", type="primary", use_container_width=True)
        run_all_clicked = b3.button("⏩ Chạy hết các kỳ", use_container_width=True)

    sim = st.session_state.abm_session
    quorum_bp = quorum_pct * 100
    params_changed = (
        sim.design_id != design_id
        or sim.model_name != model_name
        or sim.n != n_agents
        or sim.quorum_bp != quorum_bp
        or sim.seed != int(seed_val)
    )

    if reset_clicked or params_changed:
        sim = create_abm_session(
            manifest=manifest,
            processed_dir=DEFAULT_PACKAGE / "processed",
            design_id=design_id,
            model_name=model_name,
            n=n_agents,
            quorum_bp=quorum_bp,
            seed=int(seed_val),
        )
        st.session_state.abm_session = sim
        st.session_state.just_voted_ids = set()

    just_voted_ids: set[int] = st.session_state.get("just_voted_ids", set())
    if step_clicked and not sim.is_finished:
        before_voted = set(np.where(sim.model.vote_bins >= 0)[0].tolist())
        sim.step_once()
        after_voted = set(np.where(sim.model.vote_bins >= 0)[0].tolist())
        just_voted_ids = after_voted - before_voted
        st.session_state.just_voted_ids = just_voted_ids
    elif run_all_clicked and not sim.is_finished:
        before_voted = set(np.where(sim.model.vote_bins >= 0)[0].tolist())
        sim.run_all()
        after_voted = set(np.where(sim.model.vote_bins >= 0)[0].tolist())
        just_voted_ids = after_voted - before_voted
        st.session_state.just_voted_ids = just_voted_ids

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Kỳ hiện tại", f"{sim.current_step} / {sim.bins}")
    m2.metric("Tổng phiếu đã bỏ", f"{sim.total_votes} / {sim.n}", f"{sim.total_votes / sim.n * 100:.1f}%")
    m3.metric("Ngưỡng cần đạt", f"{sim.required_quorum} phiếu", f"{quorum_pct}% của N={sim.n}")
    m4.metric("Trạng thái quorum", "ĐẠT NGƯỠNG" if sim.quorum_reached else "CHƯA ĐẠT")

    chart_col, grid_col = st.columns([1.05, 1])

    with chart_col:
        if sim.history:
            hist_df = pd.DataFrame(sim.history)
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    x=hist_df["bin"],
                    y=hist_df["new_votes"],
                    name="Phiếu mới trong kỳ",
                    marker_color="#93c5fd",
                    yaxis="y2",
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=hist_df["bin"],
                    y=hist_df["cumulative_rate"] * 100,
                    mode="lines+markers",
                    name="Tỷ lệ tích lũy (%)",
                    line=dict(color="#1d4ed8", width=3),
                )
            )
            fig.add_hline(
                y=quorum_pct,
                line_dash="dash",
                line_color="#dc2626",
                annotation_text=f"Ngưỡng {quorum_pct}% ({sim.required_quorum} phiếu)",
            )
            fig.update_layout(
                title=f"Diễn biến bỏ phiếu theo {sim.bins} kỳ ({sim.model_name}, W{sim.window})",
                xaxis=dict(title="Kỳ (Bin)", dtick=1, range=[0.5, sim.bins + 0.5]),
                yaxis=dict(title="Tỷ lệ tích lũy (%)", range=[0, max(quorum_pct + 15, 50)]),
                yaxis2=dict(title="Phiếu mới", overlaying="y", side="right", showgrid=False),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                height=370,
                margin=dict(l=10, r=10, t=55, b=10),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Nhấn **Bước tiếp (+1 kỳ)** hoặc **Chạy hết các kỳ** để quan sát quỹ đạo bỏ phiếu.")

    agents_df = sim.agents_dataframe()
    with grid_col:
        st.plotly_chart(
            _build_agent_grid_figure(agents_df, sim.current_step, just_voted_ids),
            use_container_width=True,
        )

    if sim.history:
        baseline_t = selections[design_id].get("baseline_turnout")
        notes = interpret_abm_run(sim, baseline_turnout=baseline_t)
        with st.container(border=True):
            st.markdown("**Nhận xét lượt chạy (tự động từ số liệu):**")
            st.markdown("\n".join(f"- {line}" for line in notes))

    tab_agents, tab_history, tab_coef, tab_mc = st.tabs(
        [
            "Bảng từng tác nhân",
            "Nhật ký theo kỳ (Bins)",
            "Hệ số mô hình đã fit",
            "Chạy nhanh đa quỹ đạo (Monte Carlo mini)",
        ]
    )
    with tab_agents:
        st.dataframe(agents_df, use_container_width=True, hide_index=True)
    with tab_history:
        if sim.history:
            st.dataframe(pd.DataFrame(sim.history), use_container_width=True, hide_index=True)
        else:
            st.caption("Chưa có kỳ nào được chạy.")
    with tab_coef:
        coef_rows = [{"Tham số": f"Bin {i + 1} intercept", "Giá trị": sim.coefficients[i]} for i in range(sim.bins)]
        coef_rows.append({"Tham số": "Activity weight (log-odds)", "Giá trị": sim.coefficients[sim.bins]})
        if len(sim.coefficients) == sim.bins + 2:
            coef_rows.append({"Tham số": "Prior turnout signal F_{b-1} (M1)", "Giá trị": sim.coefficients[-1]})
        st.dataframe(pd.DataFrame(coef_rows), use_container_width=True, hide_index=True)
    with tab_mc:
        st.caption("Chạy nhiều seed liên tiếp bằng `dao_abm.model.simulate_path` để quan sát phân phối tỷ lệ tham gia và xác suất đạt ngưỡng tại cấu hình đang chọn.")
        mc_c1, mc_c2 = st.columns([1.2, 1])
        num_seeds = mc_c1.slider("Số lượng quỹ đạo (seeds)", min_value=20, max_value=300, value=100, step=20)
        run_mc = mc_c2.button("▶ Chạy Monte Carlo mini", type="primary", use_container_width=True)
        if run_mc:
            st.session_state.mc_mini_result = run_monte_carlo_mini(
                manifest=manifest,
                processed_dir=DEFAULT_PACKAGE / "processed",
                design_id=design_id,
                model_name=model_name,
                n=n_agents,
                quorum_bp=quorum_bp,
                num_seeds=num_seeds,
                base_seed=int(seed_val),
            )
        mc_res = st.session_state.get("mc_mini_result")
        if mc_res is not None:
            mc_sum = mc_res["summary"]
            mc_df = mc_res["replicates"]
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Tỷ lệ TB", f"{mc_sum['mean_rate'] * 100:.2f}%")
            k2.metric("Độ lệch chuẩn (SD)", f"{mc_sum['sd_rate'] * 100:.2f} đpt")
            k3.metric(f"Xác suất đạt {quorum_pct}%", f"{mc_sum['quorum_prob'] * 100:.1f}%")
            k4.metric("Khoảng 2.5%–97.5%", f"{mc_sum['p025'] * 100:.1f}% – {mc_sum['p975'] * 100:.1f}%")

            hist_fig = px.histogram(
                mc_df,
                x=mc_df["final_rate"] * 100,
                nbins=min(25, max(8, len(mc_df) // 4)),
                title=f"Phân phối tỷ lệ tham gia cuối kỳ ({mc_sum['num_seeds']} quỹ đạo · N={mc_sum['n']}, {mc_sum['model']})",
                labels={"x": "Tỷ lệ tham gia cuối kỳ (%)", "count": "Số quỹ đạo"},
            )
            hist_fig.add_vline(x=quorum_pct, line_dash="dash", line_color="#dc2626", annotation_text=f"Ngưỡng {quorum_pct}%")
            st.plotly_chart(hist_fig, use_container_width=True)

            mc_notes = interpret_monte_carlo_mini(mc_sum)
            st.info("\n".join(f"- {line}" for line in mc_notes))

            dl1, dl2 = st.columns(2)
            dl1.download_button(
                "⬇ Tải báo cáo JSON",
                data=json.dumps({"summary": mc_sum, "replicates": mc_df.to_dict(orient="records")}, indent=2),
                file_name=f"mc_mini_{mc_sum['design_id']}_{mc_sum['model']}_n{mc_sum['n']}.json",
                mime="application/json",
                use_container_width=True,
            )
            dl2.download_button(
                "⬇ Tải bảng CSV",
                data=mc_df.to_csv(index=False).encode("utf-8"),
                file_name=f"mc_mini_{mc_sum['design_id']}_{mc_sum['model']}_n{mc_sum['n']}.csv",
                mime="text/csv",
                use_container_width=True,
            )


def render_research_results(data: dict) -> None:
    scenarios = data["scenarios"]
    metrics = data["metrics"]
    gas = data["gas"]

    st.header("Research Results — Phân tích kết quả thực nghiệm")
    st.caption("Dữ liệu được đọc trực tiếp từ `deliverables/research/run/scenarios.csv`, `evaluation/metrics.csv` và `anvil-current/gas.csv`.")

    tab_scale, tab_eval, tab_sens = st.tabs(
        ["1. Quy mô DAO (N) & Quorum", "2. Kiểm định dự báo (MAE)", "3. Độ nhạy cửa sổ & Chi phí Gas"]
    )

    with tab_scale:
        f1, f2, f3 = st.columns(3)
        design_choice = f1.selectbox(
            "Thiết kế",
            ["w180-b12-pairs", "w90-b12-pairs", "w60-b12-pairs", "w180-b6-pairs", "w180-b24-pairs"],
            index=0,
        )
        model_filter = f2.multiselect("Mô hình", ["M0", "M1"], default=["M0", "M1"])
        threshold_choice = f3.selectbox("Ngưỡng xem xác suất", [1000, 2000, 3000], index=1, format_func=lambda x: f"{x // 100}%")

        sub = scenarios[(scenarios["design_id"] == design_choice) & (scenarios["model"].isin(model_filter))].copy()
        sub_q = sub[sub["threshold_bp"] == threshold_choice].sort_values(["model", "n"])

        c_left, c_right = st.columns(2)
        with c_left:
            fig_turnout = go.Figure()
            for m_name, grp in sub_q.groupby("model"):
                fig_turnout.add_trace(
                    go.Scatter(
                        x=grp["n"].astype(str),
                        y=grp["mean_turnout"] * 100,
                        error_y=dict(type="data", array=(grp["sd_turnout"] * 100).tolist(), visible=True),
                        mode="lines+markers",
                        name=f"{m_name} (Mean ± SD)",
                    )
                )
            fig_turnout.update_layout(
                title=f"Tỷ lệ tham gia trung bình & SD theo quy mô N ({design_choice})",
                xaxis_title="Quy mô DAO (N)",
                yaxis_title="Tỷ lệ tham gia (%)",
                height=390,
            )
            st.plotly_chart(fig_turnout, use_container_width=True)

        with c_right:
            all_q_m1 = sub[sub["model"] == "M1"].sort_values(["threshold_bp", "n"])
            all_q_m1["Ngưỡng"] = (all_q_m1["threshold_bp"] // 100).astype(str) + "%"
            fig_q = px.line(
                all_q_m1,
                x=all_q_m1["n"].astype(str),
                y=all_q_m1["quorum_probability"] * 100,
                color="Ngưỡng",
                markers=True,
                title=f"Xác suất đạt ngưỡng 10% / 20% / 30% (M1 · {design_choice})",
                labels={"x": "Quy mô DAO (N)", "y": "Xác suất đạt ngưỡng (%)"},
            )
            fig_q.update_layout(height=390)
            st.plotly_chart(fig_q, use_container_width=True)

        sd_fig = px.bar(
            sub_q,
            x=sub_q["n"].astype(str),
            y=sub_q["sd_turnout"] * 100,
            color="model",
            barmode="group",
            title="Độ lệch chuẩn tỷ lệ tham gia (SD, điểm %) giảm khi N tăng",
            labels={"x": "Quy mô DAO (N)", "y": "SD (điểm %)"},
        )
        sd_fig.update_layout(height=320)
        st.plotly_chart(sd_fig, use_container_width=True)

    with tab_eval:
        stage_choice = st.radio("Tập đánh giá", ["test", "validation"], horizontal=True)
        eval_sub = metrics[
            (metrics["stage"] == stage_choice)
            & (metrics["design_id"].isin(["w180-b12-pairs", "w180-b6-pairs", "w180-b24-pairs", "w90-b12-pairs", "w60-b12-pairs"]))
        ].copy()
        eval_sub["MAE (%)"] = eval_sub["mae"] * 100
        fig_mae = px.bar(
            eval_sub,
            x="design_id",
            y="MAE (%)",
            color="model",
            barmode="group",
            title=f"So sánh MAE cuối kỳ trên tập {stage_choice} (Baseline vs M0 vs M1)",
            labels={"design_id": "Thiết kế", "MAE (%)": "MAE (điểm %)"},
        )
        st.plotly_chart(fig_mae, use_container_width=True)
        st.dataframe(
            eval_sub[["stage", "design_id", "model", "proposals", "MAE (%)", "path_mae", "brier_3000"]],
            use_container_width=True,
            hide_index=True,
        )

    with tab_sens:
        st.subheader("Độ nhạy theo cửa sổ lịch sử (M1, B12, pairs)")
        sens_df = scenarios[
            (scenarios["design_id"].isin(["w180-b12-pairs", "w90-b12-pairs", "w60-b12-pairs"]))
            & (scenarios["model"] == "M1")
            & (scenarios["threshold_bp"] == 2000)
        ].copy()
        sens_df["Cửa sổ"] = "W" + sens_df["window"].astype(str)
        fig_sens = px.line(
            sens_df,
            x=sens_df["n"].astype(str),
            y=sens_df["mean_turnout"] * 100,
            color="Cửa sổ",
            markers=True,
            title="Ảnh hưởng của cửa sổ lịch sử (W180 vs W90 vs W60) lên tỷ lệ tham gia dự báo",
            labels={"x": "Quy mô DAO (N)", "y": "Tỷ lệ tham gia TB (%)"},
        )
        st.plotly_chart(fig_sens, use_container_width=True)
        st.warning(
            "Khi rút ngắn cửa sổ xuống W90 hoặc W60, tập địa chỉ từng hoạt động $H$ bị thu hẹp nên tỷ lệ trung bình trên $H$ tăng lên (~48,7% và ~54,1% tại N=1000). Do đó W180 được chọn trước khi fit."
        )

        st.subheader("Chi phí Gas trên Anvil theo quy mô DAO (N)")
        gas_view = gas.copy()
        fig_gas = px.bar(
            gas_view,
            x=gas_view["n"].astype(str),
            y=["deploy_gas", "proposal_total_gas"],
            color="profile",
            facet_col="profile",
            barmode="group",
            title="Gas triển khai (deploy) & Gas thực thi đề xuất trên DaoVote.sol",
            labels={"value": "Gas", "x": "Quy mô DAO (N)"},
        )
        st.plotly_chart(fig_gas, use_container_width=True)
        st.dataframe(gas_view, use_container_width=True, hide_index=True)


def render_blockchain_demo(data: dict) -> None:
    st.header("Blockchain Demo & Transaction Explorer (Anvil Local)")
    st.caption("Kết nối trực tiếp node Ethereum local Anvil (`.tools/bin/anvil.exe`, chainId `31337`), triển khai `DaoVote.sol` và đối chiếu Python – Solidity.")

    anvil: AnvilSession = st.session_state.anvil_session
    abm_sim = st.session_state.abm_session

    tab_live, tab_saved = st.tabs(["Thực thi trực tiếp trên Anvil", "Bằng chứng Replay đã lưu (deliverables/research/replay)"])

    with tab_live:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([1, 1, 1, 1.3])
            n_wallets = c1.selectbox("Số ví Anvil (N)", [20, 50, 100], index=0)
            quorum_pct = c2.selectbox("Ngưỡng DaoVote", [10, 20, 30], index=1, format_func=lambda x: f"{x}%")
            start_btn = c3.button("🚀 Khởi động Anvil", type="primary", use_container_width=True)
            stop_btn = c4.button("🛑 Dừng Anvil", use_container_width=True, disabled=not anvil.is_running)

            if start_btn:
                try:
                    info = anvil.start(n_accounts=n_wallets)
                    st.success(f"Đã khởi động Anvil tại 127.0.0.1:{info['port']} (Chain ID {info['chain_id']}, {info['accounts_count']} ví).")
                except Exception as exc:
                    st.error(f"Không khởi động được Anvil: {exc}")
            if stop_btn:
                anvil.stop()
                st.info("Đã dừng Anvil.")

        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Trạng thái Anvil", f"Running :{anvil.port}" if anvil.is_running else "Stopped")
        s2.metric("Contract DaoVote", f"{anvil.contract_address[:10]}..." if anvil.contract_address else "Chưa deploy")
        s3.metric("Proposal ID", f"#{anvil.proposal_id}" if anvil.proposal_id else "Chưa tạo")
        s4.metric("Số giao dịch đã ký", str(len(anvil.receipts)))

        if anvil.is_running:
            a1, a2, a3, a4 = st.columns(4)
            if a1.button("1. Deploy DaoVote.sol", use_container_width=True):
                try:
                    addr = anvil.deploy(quorum_bp=quorum_pct * 100)
                    st.success(f"Đã deploy tại `{addr}`")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

            if a2.button("2. Tạo Proposal mới", use_container_width=True, disabled=not anvil.contract_address):
                try:
                    pid = anvil.create_proposal(duration_seconds=1200)
                    st.success(f"Đã tạo Proposal #{pid}")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

            can_replay = bool(anvil.proposal_id and not anvil.finalized and abm_sim.n == len(anvil.accounts))
            if a3.button(
                "3A. Replay phiếu từ ABM",
                use_container_width=True,
                disabled=not can_replay,
                help="Cần quy mô N của ABM Simulation khớp với số ví Anvil hiện tại.",
            ):
                try:
                    if not abm_sim.is_finished:
                        abm_sim.run_all()
                    ballots = anvil.replay_abm_ballots(abm_sim.model.vote_bins, abm_sim.bins)
                    st.success(f"Đã phát lại {len(ballots)} phiếu từ ABM lên Anvil!")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

            if a4.button(
                "4. Chốt Proposal (finalize)",
                use_container_width=True,
                disabled=not (anvil.proposal_id and not anvil.finalized),
            ):
                try:
                    cmp_res = anvil.finalize_and_verify()
                    if cmp_res["match"]:
                        st.success("Đã finalize! Kết quả Python và Solidity khớp 100%.")
                    else:
                        st.error("Phát hiện sai lệch giữa Python và Solidity!")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

            if anvil.contract_address and anvil.proposal_id and not anvil.finalized:
                with st.expander("3B. Bỏ phiếu thủ công theo từng ví Anvil"):
                    available = [i for i in range(len(anvil.accounts)) if i not in anvil.voted_indices]
                    if available:
                        vc1, vc2, vc3 = st.columns([2, 1, 1])
                        chosen_idx = vc1.selectbox(
                            "Chọn ví thành viên",
                            available,
                            format_func=lambda i: f"Member #{i} ({anvil.accounts[i]})",
                        )
                        vote_choice = vc2.radio("Lựa chọn", ["YES", "NO"], horizontal=True)
                        if vc3.button("Gửi vote()", use_container_width=True):
                            try:
                                anvil.cast_vote(chosen_idx, vote_choice == "YES")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc))
                    else:
                        st.info("Tất cả thành viên đã bỏ phiếu.")

            if anvil.proposal_id:
                live_res = anvil.fetch_result()
                st.subheader("Trạng thái Proposal trên DaoVote.sol")
                r1, r2, r3, r4, r5 = st.columns(5)
                r1.metric("Yes", live_res["yes"])
                r2.metric("No", live_res["no"])
                r3.metric("Quorum", "Đạt" if live_res["quorum"] else "Chưa đạt")
                r4.metric("Passed", "Thông qua" if live_res["passed"] else "Chưa/Không đạt")
                r5.metric("Finalized", "Đã chốt" if live_res["finalized"] else "Đang mở")

            if anvil.comparison:
                st.subheader("Đối chiếu Python – Solidity")
                cmp_df = pd.DataFrame(
                    [
                        {
                            "Nguồn": "Python ABM / Logic",
                            "Yes": anvil.comparison["python_result"][0],
                            "No": anvil.comparison["python_result"][1],
                            "Quorum": anvil.comparison["python_result"][2],
                            "Passed": anvil.comparison["python_result"][3],
                            "Finalized": anvil.comparison["python_result"][4],
                        },
                        {
                            "Nguồn": "Solidity DaoVote.sol",
                            "Yes": anvil.comparison["solidity_result"][0],
                            "No": anvil.comparison["solidity_result"][1],
                            "Quorum": anvil.comparison["solidity_result"][2],
                            "Passed": anvil.comparison["solidity_result"][3],
                            "Finalized": anvil.comparison["solidity_result"][4],
                        },
                    ]
                )
                st.dataframe(cmp_df, use_container_width=True, hide_index=True)

            if anvil.receipts:
                st.subheader("Transaction Explorer (Phiên Anvil trực tiếp)")
                tx_df = format_receipt_rows(anvil.receipts)
                st.dataframe(tx_df, use_container_width=True, hide_index=True)

    with tab_saved:
        cmp_saved = data["replay_comparison"]
        ballots_saved = data["replay_ballots"]
        receipts_saved = data["replay_receipts"]
        st.success(
            f"Bằng chứng replay gốc: Model **{cmp_saved['model']}**, N={cmp_saved['n']}, "
            f"phiếu={cmp_saved['vote_count']}, quorum={cmp_saved['quorum_bp'] // 100}%, "
            f"Python == Solidity: **{cmp_saved['match']}**."
        )
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Danh sách phiếu đã phát lại (`ballots.json`)**")
            st.dataframe(pd.DataFrame(ballots_saved), use_container_width=True, hide_index=True)
        with c2:
            st.markdown("**Kết quả đối chiếu (`comparison.json`)**")
            st.json(cmp_saved)
        st.markdown("**Transaction Explorer (`receipts.json`)**")
        st.dataframe(format_receipt_rows(receipts_saved), use_container_width=True, hide_index=True)


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    data = get_research_data()
    _init_state(data)

    with st.sidebar:
        st.title("🗳️ DAO Simulator")
        page = st.radio(
            "Điều hướng",
            ["Overview", "ABM Simulation", "Research Results", "Blockchain Demo"],
            index=0,
        )
        st.divider()
        st.caption("Dữ liệu: ENS Snapshot (39 đề xuất, 13.649 phiếu)")
        st.caption(f"Cấu hình chính: `{data['manifest']['primary_design']}`")
        anvil = st.session_state.anvil_session
        st.caption(f"Anvil: {'🟢 Running :' + str(anvil.port) if anvil.is_running else '⚪ Stopped'}")

    if page == "Overview":
        render_overview(data)
    elif page == "ABM Simulation":
        render_abm_simulation(data)
    elif page == "Research Results":
        render_research_results(data)
    elif page == "Blockchain Demo":
        render_blockchain_demo(data)


if __name__ == "__main__":
    main()
