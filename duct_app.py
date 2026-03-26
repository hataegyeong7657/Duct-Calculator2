import streamlit as st
import pandas as pd
import math

# --- 페이지 기본 설정 ---
st.set_page_config(page_title="Duct Design Program", layout="wide")

RHO = 1.204  # 공기 밀도 (kg/m3)

# --- 전체 부속품 데이터베이스 (파일명 기준 전체 반영) ---
db = {
    "Line (직관)": ["일반 아연도강판(Galvanized)", "플렉시블 덕트(Flexible)"],
    "Inlet": ["MUSHROOM VENT", "GOOSENECK VENT", "LOUVER"],
    "Mesh": ["ME-0H(Round)", "ME-1H(Rect)"],
    "Outlet": ["OUT-01(Rect)", "OUT-02(Round)", "Diffuser"],
    "Damper": ["FD (방화댐퍼)", "VD (볼륨댐퍼)", "MD (모터댐퍼)", "BD (백드래프트)"],
    "Fittings (Elbow)": ["90 Deg Elbow", "45 Deg Elbow", "Mitered Elbow"],
    "Fittings (Tee/Branch)": ["Tee Div.", "Trunk Div.", "4way Div."],
    "Cont. & Trans. (축소/확대)": ["Contraction (축소)", "Transition (확대)"],
    "기타형상 (Etc)": ["기타 저항요소 1", "기타 저항요소 2"],
    "Fan (장비)": ["Fan Discharge", "Fan Suction", "AHU Internal"]
}

category_list = ["선택 안됨"] + list(db.keys())

if 'num_nodes' not in st.session_state:
    st.session_state.num_nodes = 0

def add_node():
    st.session_state.num_nodes += 1

def clear_nodes():
    st.session_state.num_nodes = 0

# --- 사이드바 ---
st.sidebar.title("🛠️ Duct Design Menu")
system_type = st.sidebar.radio("배관 타입", ["Supply Type", "Exhaust Type"])
st.sidebar.markdown("---")
st.sidebar.button("➕ 배관(노드) 추가하기", on_click=add_node, use_container_width=True)
st.sidebar.button("🔄 전체 초기화", on_click=clear_nodes, use_container_width=True)

st.title(f"🌬️ {system_type} Calculation")
st.markdown("입력 단위: **유량 = CMH (m³/h)** / **규격 = mm**")

results = []
total_loss = 0.0

# --- 메인 화면 ---
for i in range(st.session_state.num_nodes):
    node_name = chr(65 + i) 
    
    with st.expander(f"🔴 Node {node_name} 설정", expanded=True):
        # 1층: 부속 및 형태 선택
        c1, c2, c3 = st.columns([1.5, 1.5, 1])
        category = c1.selectbox("부속 분류", category_list, key=f"cat_{i}")
        detail_type = c2.selectbox("상세 모델", db.get(category, ["-"]), key=f"type_{i}")
        shape = c3.radio("덕트 형태", ["사각 (Rect)", "원형 (Round)"], horizontal=True, key=f"shape_{i}")
        
        st.write("") # 줄바꿈용 여백
        
        # 2층: 수치 입력 및 결과
        c4, c5, c6, c7 = st.columns([1.5, 2.5, 1.5, 2.0])
        
        # 유량 입력
        q_val = c4.number_input("유량 Q (CMH)", min_value=0.0, step=100.0, key=f"q_{i}")
        
        # 규격 입력 (사각/원형)
        w_val, h_val, d_val = 0.0, 0.0, 0.0
        with c5:
            if shape == "사각 (Rect)":
                sc1, sc2 = st.columns(2)
                w_val = sc1.number_input("가로 W (mm)", min_value=0.0, step=50.0, key=f"w_{i}")
                h_val = sc2.number_input("세로 H (mm)", min_value=0.0, step=50.0, key=f"h_{i}")
            else:
                d_val = st.number_input("직경 D (mm)", min_value=0.0, step=50.0, key=f"d_{i}")
        
        with c6:
            # 직관(Line)일 때와 부속품(Fittings)일 때의 입력창을 다르게 표시
            if category == "Line (직관)":
                length_val = st.number_input("직관 길이 L (m)", min_value=0.0, value=10.0, step=1.0, key=f"len_{i}")
                fric_val = st.number_input("마찰저항 (Pa/m)", min_value=0.0, value=1.0, step=0.1, key=f"fric_{i}")
                cv_val = 0.0
            else:
                # Cv 기본값 가라 세팅 (엑셀에 맞춰 추후 수정 가능)
                default_cv = 0.50
                if detail_type == "MUSHROOM VENT": default_cv = 1.50
                elif detail_type == "GOOSENECK VENT": default_cv = 1.20
                elif detail_type == "ME-0H(Round)": default_cv = 2.50
                elif "Elbow" in detail_type: default_cv = 0.25
                elif "Tee" in detail_type or "Div" in detail_type: default_cv = 0.80
                elif "Trans" in category or "Cont" in category: default_cv = 0.15
                
                cv_val = st.number_input("Cv 값", value=default_cv, step=0.1, format="%.2f", key=f"cv_{i}")
                length_val, fric_val = 0.0, 0.0
        
        # 실시간 계산 로직
        with c7:
            vel, pd_val, loss = 0.0, 0.0, 0.0
            if q_val > 0:
                area = 0.0
                if shape == "사각 (Rect)" and w_val > 0 and h_val > 0:
                    area = (w_val / 1000.0) * (h_val / 1000.0)
                elif shape == "원형 (Round)" and d_val > 0:
                    area = math.pi * ((d_val / 1000.0) ** 2) / 4.0
                
                if area > 0:
                    vel = (q_val / 3600.0) / area
                    pd_val = 0.5 * RHO * (vel ** 2)
                    
                    # 직관은 (길이 x 마찰저항), 나머지는 (Cv x 동압)
                    if category == "Line (직관)":
                        loss = length_val * fric_val
                    else:
                        loss = cv_val * pd_val
            
            # 결과 표시
            if category == "Line (직관)":
                st.markdown(f"**길이:** :blue[{length_val} m] | **저항:** :blue[{fric_val} Pa/m]")
            else:
                st.markdown(f"**적용 Cv값:** :blue[{cv_val:.2f}]")
                
            st.markdown(f"**풍속:** {vel:.2f} m/s | **동압:** {pd_val:.2f} Pa")
            st.success(f"**Loss:** {loss:.2f} Pa")
            
            # 엑셀 데이터 저장용
            if category != "선택 안됨":
                data_str = f"Q={q_val}, WxH={w_val}x{h_val}" if shape == "사각 (Rect)" else f"Q={q_val}, D={d_val}"
                
                if category == "Line (직관)":
                    cv_display = f"L={length_val}m"
                else:
                    cv_display = str(cv_val)

                results.append({
                    "Node": node_name,
                    "Name": category,
                    "Application": detail_type,
                    "Data": data_str,
                    "Cv / Length": cv_display,
                    "Loss (Pa)": round(loss, 3)
                })
                total_loss += loss

st.markdown("---")

# --- 최종 결과 출력 ---
st.header("📊 Duct Friction Loss Calculation Result")
if st.button("결과 보기 (Result)", type="primary", use_container_width=True):
    if not results:
        st.warning("계산할 노드가 없습니다. 배관을 추가하고 값을 입력해주세요.")
    else:
        df = pd.DataFrame(results)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.info(f"💡 **Total Loss = {total_loss:.3f} Pa**")