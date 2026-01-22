import streamlit as st
from streamlit_sortables import sort_items
import random
import gemini_network_python as myai # 既存のライブラリ
import ast
import whisper # 追加
import tempfile
import os


# --- ページ設定 (必ず最初に行う) ---
st.set_page_config(layout="wide", page_title="学習アシスタント")

# --- データ定義 (共通) ---
eras_data = {
    "旧石器時代": [f"HIS_{i:03}" for i in range(1, 3)], 
    "縄文時代": [f"HIS_{i}" for i in range(101, 104)],
    "弥生時代": [f"HIS_{i}" for i in range(201, 205)],
    "飛鳥時代": [f"HIS_{i}" for i in range(301, 305)],
    "奈良時代": [f"HIS_{i}" for i in range(401, 404)],
    "平安時代": [f"HIS_{i}" for i in range(501, 505)],
    "鎌倉時代": [f"HIS_{i}" for i in range(601, 606)],
    "室町時代": [f"HIS_{i}" for i in range(701, 712)],
    "安土桃山時代": [f"HIS_{i}" for i in range(801, 809)],
    "江戸時代": [f"HIS_{i}" for i in range(901, 924)],
    "明治時代": [f"HIS_{i}" for i in range(1001, 1008)],
    "大正時代": [f"HIS_{i}" for i in range(1101, 1106)],
    "昭和時代": [f"HIS_{i}" for i in range(1201, 1218)],
    "平成時代": [f"HIS_{i}" for i in range(1301, 1306)]
}
# --- ヘルパー関数 ---
def display_box(text, min_height="300px"):
    st.markdown(
        f"""<div style="padding: 15px; border-radius: 8px; font-family: sans-serif; 
        white-space: pre-wrap; line-height: 1.6; border: 1px solid #ddd; min-height: {min_height};">
        {text if text else ""}</div>""", unsafe_allow_html=True
    )

@st.cache_data(show_spinner=False)
def get_cached_answer(problem_id, question_text):
    return myai.generate_history_answer(problem_id, question_text, True)

@st.cache_data(show_spinner=False)
def get_cached_written_answer(problem_id, question_text):
    return myai.generate_history_written_answer(problem_id, question_text, True)

@st.cache_data(show_spinner=False)
def get_cached_history_written_judge(problem_id, question_text, anser, user_anser) :
    return myai.generate_history_written_judge(problem_id, question_text, anser, user_anser,True)
    
# 関数の外（グローバル）で呼び出すことで、アプリ起動と同時にロードが始まります
@st.cache_resource
def load_model():
    #return whisper.load_model("turbo")# turboは性能が良いが無料公開リソースではVRAMが足りない
    return whisper.load_model("small")

@st.cache_data(show_spinner=False)
def get_cached_sound(sound_path, terms) :
    model = load_model()
    return model.transcribe(sound_path, language="ja",initial_prompt=terms)

# 起動時に一度実行してキャッシュさせる
_ = load_model()



# ==========================================
# ページ1: 歴史学習クイズ (既存のロジック)
# ==========================================
def show_history_quiz():
    st.title("📜 歴史学習アシスタント-穴埋め問題-")

    # セッション状態の初期化
    if 'selected_id' not in st.session_state: st.session_state.selected_id = ""
    if 'q_full_text' not in st.session_state: st.session_state.q_full_text = ""
    if 'explanation' not in st.session_state: st.session_state.explanation = ""
    if 'original_items' not in st.session_state: st.session_state.original_items = None
    if 'show_explanation' not in st.session_state: st.session_state.show_explanation = False
    if 'user_sorted' not in st.session_state: st.session_state.user_sorted = []
    if 'answer' not in st.session_state: st.session_state.answer = []
    if 'answer_written' not in st.session_state: st.session_state.answer_written = ""
    if 'user_written_ans' not in st.session_state: st.session_state.user_written_ans = ""
    


    # サイドバー（ページ固有の設定）
    with st.sidebar:
        st.subheader("設定")
        selected_eras = st.multiselect(
            "出題する時代を選んでください",
            options=list(eras_data.keys()),
            default=["江戸時代"]
        )
        current_pool = []
        for era in selected_eras:
            current_pool.extend(eras_data[era])

    col_btn1, col_btn2, _ = st.columns([1, 1, 2])
    st.divider()
    c1, c2, c3 = st.columns(3)

    with col_btn1:
        if st.button("問題を出す", use_container_width=True):
            if not current_pool:
                st.warning("時代を選択してください。")
            else:
                # 状態リセット処理
                st.session_state.q_full_text = ""
                st.session_state.explanation = ""
                st.session_state.original_items = None
                st.session_state.show_explanation = False
                st.session_state.selected_id = random.choice(current_pool)
                
                with c1:
                    st.subheader("❓ 問題")
                    q_placeholder = st.empty()
                    full_q = ""
                    exam_gen = myai.generate_history_exam(st.session_state.selected_id, True)
                    
                    # for chunk in exam_gen:
                    #     full_q += chunk
                    #     q_placeholder.markdown(f'<div style="padding:15px; border-radius:8px; border:1px solid #ddd; min-height:300px; white-space:pre-wrap;">{full_q}</div>', unsafe_allow_html=True)
                    #st.session_state.q_full_text = full_q

                    #raw_res = get_cached_answer(st.session_state.selected_id, full_q)
                    try:
                        ## '''json  '''とスぺニット形式で主力されることがあったため、スぺニット方式の場合jsonに戻す
                        if "json" in exam_gen:
                            exam_gen = exam_gen.strip("`").replace("json", "", 1).strip()
                        data = ast.literal_eval(exam_gen)
                        if isinstance(data, list): data = data[0]
                        full_q = data["question"]
                        q_placeholder.markdown(f'<div style="padding:15px; border-radius:8px; border:1px solid #ddd; min-height:300px; white-space:pre-wrap;">{full_q}</div>', unsafe_allow_html=True)
                        st.session_state.q_full_text = full_q
                        st.session_state.answer = data["answer"].copy()
                        shuffled_ans = data["answer"].copy()
                        random.shuffle(shuffled_ans)
                        st.session_state.original_items = [
                             {'header': '選択肢',  'items': shuffled_ans},
                             {'header': '【 A 】', 'items': []}, {'header': '【 B 】', 'items': []},
                             {'header': '【 C 】', 'items': []}, {'header': '【 D 】', 'items': []}
                        ]
                        st.session_state.explanation = data.get("explanation", "")
                    except:
                        st.error("解析失敗")
                st.rerun()

    with col_btn2:
        if st.button("解説を表示", use_container_width=True):
            st.session_state.show_explanation = True

    # 表示エリア
    with c1:
        st.subheader("❓ 問題")
        if st.session_state.q_full_text: display_box(st.session_state.q_full_text)
    with c2:
        st.subheader("✍️ 回答")
        if st.session_state.original_items:
            current_sort = sort_items(st.session_state.original_items, multi_containers=True, key=f"sorter_{st.session_state.selected_id}")
            temp_sorted = []
            for container in current_sort[1:5]:
                temp_sorted.extend(container.get('items', []))
            st.session_state.user_sorted = temp_sorted
        else:
            display_box("問題を出すと選択肢が現れます。", min_height="100px")
    with c3:
        st.subheader("💡 解説・判定")
        if st.session_state.show_explanation:
            if not st.session_state.user_sorted: st.info("回答を埋めてください")
            elif st.session_state.user_sorted == st.session_state.answer: st.success("✨ 正解！")
            else: st.error("❌ 残念")
            if st.session_state.explanation: display_box(st.session_state.explanation)

# ==========================================
# ページ2: 音声入力 (Speech to Text)
# ==========================================
def show_voice_input():
    st.title("🎤 記述問題")
    
    # --- 1. セッション状態の初期化 ---
    # ここでは「器」を作るだけで、中身を消去（リセット）してはいけません
    if 'selected_id_voice' not in st.session_state: st.session_state.selected_id_voice = "initial"
    if 'q_full_text_voice' not in st.session_state: st.session_state.q_full_text_voice = ""
    if 'user_written_ans' not in st.session_state: st.session_state.user_written_ans = ""
    if 'show_explanation_voice' not in st.session_state: st.session_state.show_explanation_voice = False

    # サイドバー（ページ固有の設定）
    with st.sidebar:
        st.subheader("設定")
        selected_eras = st.multiselect(
            "時代を選んでください", options=list(eras_data.keys()),
            default=["江戸時代"], key="v_era_select_box"
        )
        current_pool = [id for era in selected_eras for id in eras_data[era]]

    col_btn1, col_btn2, _ = st.columns([1, 1, 2])
    st.divider()
    c1, c2, c3 = st.columns(3)

    # --- 2. 出題ロジック ---
    with col_btn1:
        if st.button("問題を出す", use_container_width=True, key="btn_v_q"):
            if not current_pool:
                st.warning("時代を選択してください。")
            else:
                # ボタンを押した時だけデータをリセットして新しく生成する
                st.session_state.selected_id_voice = random.choice(current_pool)
                st.session_state.user_written_ans = ""
                st.session_state.show_explanation_voice = False
                st.session_state.answer_written = ""
                
                with c1:
                    st.subheader("❓ 問題")
                    q_placeholder = st.empty()
                    full_q = ""
                    # ジェネレーターでストリーミング表示
                    exam_gen = myai.generate_history_written_exam(st.session_state.selected_id_voice, True)
                    #前後の ```json と ``` を取り除く
                    if "json" in exam_gen:
                        exam_gen = exam_gen.strip("`").replace("json", "", 1).strip()
                    data = ast.literal_eval(exam_gen)
                    if isinstance(data, list): data = data[0]
                    full_q = data["question"]
                    answer_written_txt = data["answer"]

                    q_placeholder.markdown(f'<div style="padding:15px; border-radius:8px; border:1px solid #ddd; min-height:300px; white-space:pre-wrap;">{full_q}</div>', unsafe_allow_html=True)
                    # ★ 完了した問題文を「音声入力用専用のキー」で保存する
                    st.session_state.q_full_text_voice = full_q

                    try:
                        st.session_state.answer_written = answer_written_txt
                    except:
                        st.error("解析失敗")
                st.rerun()
    
    with col_btn2:
        # 上部にも添削ボタンを追加
        if st.button("この内容で添削する", use_container_width=True, key="btn_v_judge_top"):
            if st.session_state.user_written_ans:
                st.session_state.show_explanation_voice = True
            else:
                st.warning("音声で回答を入力してください。")

    # --- 3. 表示エリア（回答・判定） ---
    with c1:
        st.subheader("❓ 問題")
        # st.session_state から読み出すので、やり直し操作をしても消えません
        if st.session_state.q_full_text_voice:
            display_box(st.session_state.q_full_text_voice)
        else:
            display_box("「問題を出す」を押してください。")

    with c2:
        st.subheader("🎤 音声回答")
        # keyにIDを紐づけることで、問題を変えた時だけマイクが新品に戻る
        audio_value = st.audio_input(
            "答えを話してください", 
            key=f"audio_v_{st.session_state.selected_id_voice}"
        )

        if audio_value:
            # 録音・やり直しのたびにここが走り、最新の音声が文字起こしされる
            with st.spinner("音声を解析中..."):
                #model = load_model()
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                    tmp_file.write(audio_value.getvalue())
                    tmp_path = tmp_file.name
                try:
                    history_terms = myai.history_term_selection(st.session_state.selected_id_voice)
                    # model = load_model()
                    # result = model.transcribe(tmp_path, language="ja",initial_prompt=history_terms)
                    result = get_cached_sound(tmp_path, history_terms)
                    st.session_state.user_written_ans = result["text"]
                except Exception as e:
                    st.error(f"音声解析中にエラーが発生しました: {e}")
                finally:
                    if os.path.exists(tmp_path): os.remove(tmp_path)
        
        st.write("**あなたの回答:**")
        display_box(st.session_state.user_written_ans, min_height="100px")
        
        if st.session_state.user_written_ans:
            # 「添削する」ボタンでフラグを立てる。この時 q_full_text_voice を使う。
            if st.button("この内容で添削する", use_container_width=True):
                st.session_state.show_explanation_voice = True

    with c3:
        st.subheader("💡 添削結果")
        if st.session_state.show_explanation_voice:
            with st.spinner("AIが添削中..."):
                # ★ ここで st.session_state.q_full_text_voice をLLMに送る
                # 第2引数として問題文を渡す（myai側の定義に合わせて調整）
                judge_responce = get_cached_history_written_judge(st.session_state.selected_id_voice, st.session_state.q_full_text_voice, st.session_state.answer_written, st.session_state.user_written_ans)
                #judge_responce = myai.generate_history_written_judge(st.session_state.selected_id_voice, st.session_state.q_full_text_voice, st.session_state.answer_written, st.session_state.user_written_ans,True)
                print(judge_responce)
                # data = ast.literal_eval(judge_responce)
                # if isinstance(data, list): data = data[0]
                try:
                    ## '''json  '''とスぺニット形式で主力されることがあったため、スぺニット方式の場合jsonに戻す
                    if "json" in judge_responce:
                        judge_responce = judge_responce.strip("`").replace("json", "", 1).strip()
                    
                    data = ast.literal_eval(judge_responce)
                    if isinstance(data, list): data = data[0]
                    #ai_judgement = data["judgement"]
                    explanation = data["comment"]
                    #st.write(f"### 判定: {data.get('judgement', '不明')}")
                    display_box(explanation)#data.get('comment', '解説がありません'))
                    #st.write(f"模範解答：{st.session_state.answer_written}")
                    st.write(f"模範解答：{st.session_state.answer_written}")
                except:
                    st.write(data)
                    st.error("添削結果の解析に失敗しました。")
        else:
            display_box("添削ボタンを押すとここに結果が表示されます。", min_height="100px")
    
    
    

        

# ==========================================
# メイン制御 (サイドバーでページ切り替え)
# ==========================================
def main():
    st.sidebar.title("📖 メニュー")
    page = st.sidebar.radio("機能を選択", ["穴埋め問題", "説明問題"])

    if page == "穴埋め問題":
        show_history_quiz()
    elif page == "説明問題":
        show_voice_input()

if __name__ == "__main__":
    main()
