import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(
    page_title="T-CELL LAB | 송연윤주",
    page_icon="🧬",
    layout="wide",
)

st.markdown(
    """
<style>
.stApp {
    background-color: #10182D;
    color: #F8FAFC;
}
.stMarkdown, .stText, h1, h2, h3, h4, h5, h6, label {
    color: #F8FAFC !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    color: #0F172A !important;
    font-weight: 600 !important;
}
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] * {
    color: #CBD5E1 !important;
}
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] * {
    color: #FFFFFF !important;
}
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] * {
    color: #CBD5E1 !important;
}
[data-testid="stSidebar"] {
    background-color: #18233E;
}
[data-testid="stSidebar"] * {
    color: #F8FAFC !important;
}
.stButton > button {
    background-color: #2563EB;
    color: #FFFFFF !important;
    border: 1px solid #60A5FA;
    font-weight: 600;
}
.stButton > button:hover {
    background-color: #1D4ED8;
    color: #FFFFFF !important;
}
.block-container {
    padding-top: 1.2rem;
}
</style>
""",
    unsafe_allow_html=True,
)


def limit(value, low, high):
    return max(low, min(high, value))


def make_state():
    return {
        "A": 1.0,    # 산성화 정도 (1.0 산성 -> 0.0 완화)
        "F": 0.25,   # CD8+ T세포 기능 (0.0 ~ 1.0)
        "N": 100.0,  # 종양세포 상대량 (초기 100)
    }


for key, default_val in [
    ("left", make_state()),
    ("right", make_state()),
    ("time", 0),
    ("auto_running", False),
    ("phase2_on", False),
    ("history", []),
    ("last_tick", -1),
]:
    if key not in st.session_state:
        st.session_state[key] = (
            make_state()
            if key in ("left", "right")
            else ([] if key == "history" else default_val)
        )


def advance(state, support, acid_relief, recovery_rate):
    A = max(0.0, state["A"] - acid_relief)

    environment_effect = max(0.10, 1.0 - A * 0.65)
    F = state["F"] + (environment_effect - state["F"]) * 0.05

    if support:
        F += recovery_rate

    F = limit(F, 0.0, 1.0)

    growth = 0.015 - 0.04 * F
    N = max(0.0, state["N"] * (1.0 + growth))

    return {"A": A, "F": F, "N": N}


def next_step(acid_relief, recovery_rate):
    st.session_state.left = advance(
        st.session_state.left,
        st.session_state.phase2_on,
        acid_relief,
        recovery_rate,
    )
    st.session_state.right = advance(
        st.session_state.right,
        False,
        acid_relief,
        recovery_rate,
    )
    st.session_state.time += 1

    st.session_state.history.append(
        {
            "시간": st.session_state.time,
            "개입군 T세포 기능(%)": round(st.session_state.left["F"] * 100, 1),
            "비교군 T세포 기능(%)": round(st.session_state.right["F"] * 100, 1),
            "개입군 종양세포": round(st.session_state.left["N"], 1),
            "비교군 종양세포": round(st.session_state.right["N"], 1),
        }
    )


def reset_all():
    st.session_state.left = make_state()
    st.session_state.right = make_state()
    st.session_state.time = 0
    st.session_state.auto_running = False
    st.session_state.phase2_on = False
    st.session_state.history = []
    st.session_state.last_tick = -1


def render_simple_cell(state, is_phase2=False):
    t_r = 12 + limit(state["F"], 0.0, 1.0) * 10
    n_r = 10 + min(limit(state["N"] / 100.0, 0.0, 1.2), 1.2) * 14
    t_color = "#38BDF8" if is_phase2 else "#A78BFA"

    svg = f"""
    <div style="background:#0F172A; border:1px solid #334155; border-radius:10px; padding:4px 8px; margin-bottom:8px;">
        <svg viewBox="0 0 240 56" width="100%" height="52">
            <circle cx="65" cy="28" r="{t_r:.1f}" fill="{t_color}"/>
            <text x="95" y="32" fill="#E2E8F0" font-size="11">T세포 {state['F']*100:.0f}%</text>
            <circle cx="155" cy="28" r="{n_r:.1f}" fill="#F43F5E"/>
            <text x="182" y="32" fill="#E2E8F0" font-size="11">종양 {state['N']:.0f}</text>
        </svg>
    </div>
    """
    st.markdown(svg, unsafe_allow_html=True)


st.title("🧬 T-CELL LAB | 송연윤주")

st.sidebar.header("⚙️ 시뮬레이션 설정")
threshold = st.sidebar.slider("2단계 시작 기준 (산성화 이하)", 0.1, 0.9, 0.45, 0.05)
acid_relief = st.sidebar.slider("1단계: 산성화 완화 속도", 0.005, 0.05, 0.02, 0.005)
recovery_rate = st.sidebar.slider("2단계: T세포 회복 지원 강도", 0.01, 0.10, 0.04, 0.01)
speed = st.sidebar.select_slider("진행 속도", options=["느리게", "보통", "빠르게"], value="보통")
interval = {"느리게": 1000, "보통": 500, "빠르게": 200}[speed]

if st.session_state.auto_running:
    tick = st_autorefresh(interval=interval, key="simulation_refresh")
    if tick != st.session_state.last_tick:
        st.session_state.last_tick = tick
        if not st.session_state.phase2_on and st.session_state.left["A"] <= threshold:
            st.session_state.auto_running = False
        else:
            next_step(acid_relief, recovery_rate)

st.markdown(f"**⏱️ 진행 시간 : {st.session_state.time}**")
b1, b2, b3, b4 = st.columns(4)
with b1:
    if st.button("▶ 자동 진행", use_container_width=True):
        st.session_state.auto_running = True
        st.rerun()
with b2:
    if st.button("⏸ 일시정지", use_container_width=True):
        st.session_state.auto_running = False
        st.rerun()
with b3:
    if st.button("⏭ 1스텝", use_container_width=True):
        next_step(acid_relief, recovery_rate)
        st.rerun()
with b4:
    if st.button("↻ 초기화", use_container_width=True):
        reset_all()
        st.rerun()

can_start_phase2 = (not st.session_state.phase2_on) and (st.session_state.left["A"] <= threshold)

if st.session_state.phase2_on:
    st.success("✅ [2단계: T세포 회복 지원] 작동 중")
elif can_start_phase2:
    st.warning(f"🔔 산성화({st.session_state.left['A']:.3f})가 기준({threshold:.2f}) 이하 도달!")
    if st.button("🧬 2단계: T세포 회복 지원 시작", use_container_width=True):
        st.session_state.phase2_on = True
        st.session_state.auto_running = False
        st.rerun()
else:
    st.info(f"ℹ️ 1단계 산성화 완화 중 (산성화 {threshold:.2f} 이하 시 2단계 가능)")

col1, col2 = st.columns(2)


def show_panel(title, state, is_left):
    with st.container(border=True):
        st.markdown(f"**{title}**")
        render_simple_cell(state, is_phase2=(is_left and st.session_state.phase2_on))

        st.metric("산성화 정도", f"{state['A']:.3f}")
        st.progress(limit(1.0 - state["A"], 0.0, 1.0))

        st.metric("CD8⁺ T세포 기능", f"{state['F'] * 100:.1f}%")
        st.progress(limit(state["F"], 0.0, 1.0))

        tumor_reduction = limit((100.0 - state["N"]) / 100.0, 0.0, 1.0)
        st.metric("종양세포 상대량", f"{state['N']:.1f}")
        st.progress(tumor_reduction)


with col1:
    show_panel("🟣 개입군", st.session_state.left, True)

with col2:
    show_panel("🔵 비교군", st.session_state.right, False)

if st.session_state.history:
    st.markdown("#### 📈 시간에 따른 변화")
    times = [r["시간"] for r in st.session_state.history]
    t_left = [r["개입군 T세포 기능(%)"] for r in st.session_state.history]
    t_right = [r["비교군 T세포 기능(%)"] for r in st.session_state.history]
    n_left = [r["개입군 종양세포"] for r in st.session_state.history]
    n_right = [r["비교군 종양세포"] for r in st.session_state.history]

    g1, g2 = st.columns(2)
    with g1:
        st.caption("T세포 기능(%)")
        if len(times) >= 2:
            st.line_chart({"개입군": t_left, "비교군": t_right})
        else:
            st.write(f"1스텝 완료 — 개입군: {t_left[-1]}% / 비교군: {t_right[-1]}% (2스텝부터 선 그래프 표시)")

    with g2:
        st.caption("종양세포 상대량")
        if len(times) >= 2:
            st.line_chart({"개입군": n_left, "비교군": n_right})
        else:
            st.write(f"1스텝 완료 — 개입군: {n_left[-1]} / 비교군: {n_right[-1]}")

st.caption("※ 교육용 가상 시뮬레이션이며 실제 임상 예측 도구가 아닙니다.")