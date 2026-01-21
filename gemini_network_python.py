from google import genai
from google.genai import types

import pickle
import time
import json
import streamlit as st


# 1. グラフのロード
with open("history_graph.pkl", "rb") as f:
    G = pickle.load(f)

# secretsからキーを取得
API_KEY = st.secrets["GOOGLE_API_KEY"]

# クライアントの初期化（環境変数 GEMINI_API_KEY があれば引数不要）
client = genai.Client(api_key=API_KEY)

#model_name = "gemini-2.5-flash"
model_name = "gemini-2.5-flash-lite"
#model_name = "gemini-3-flash-preview"
#model_name = "gemini-2.5-pro"


def get_era_context(graph, era_name):
    # 指定した時代（例：室町時代）のノードを年代順に取得
    era_nodes = [n for n, d in graph.nodes(data=True) if d.get('era') == era_name]
    era_nodes.sort(key=lambda n: graph.nodes[n]['year'])
    
    summary = []
    for node_id in era_nodes:
        d = graph.nodes[node_id]
        summary.append(f"- {d['year']}年: {d['topic']}（重要度:{d['importance']}）")
    
    return "\n".join(summary)


def generate_history_exam(target_id, use_web_search=True):
    # 問題出題者用system promptの読み込み
    with open('tutor_system_gemini.txt', 'r', encoding='utf-8') as f:
        tutor_prompt = f.read()

    # 2. get_context_for_rag（相当）の処理で情報を収集
    target_data = G.nodes[target_id]
    
    # 前の出来事（原因）と後の出来事（影響）のトピック名を取得
    causes = [G.nodes[p]['topic'] for p in G.predecessors(target_id)]
    effects = [G.nodes[n]['topic'] for n in G.successors(target_id)]

    # 3. システムプロンプトと指示の組み立て
    # 歴史データの構造をそのままLLMに伝えます
    context = f"""
    【対象の出来事】: {target_data['topic']} ({target_data['year']}年)
    【原因】: {target_data['context_cause']} (関連: {', '.join(causes)})
    【内容】: {target_data['event_detail']}
    【結果・影響】: {target_data['context_effect']} (関連: {', '.join(effects)})
    【重要人物】: {', '.join(target_data['key_persons'])}
    【重要語句】: {', '.join(target_data['keywords'])}
    """

#    最初にQ:をつけて出力してください。
    prompt = f"""
    以下の【資料】を読み、中学受験生が「歴史の因果関係」を理解できているかを確認するための問題を1問作成してください。
    【資料】
    {context}
    【問題作成の指針】
    - STYLE:空欄に重要語句を充填する問題で、資料に関する問題を出力する。
    """
    
    # Web検索ツールの設定
    tools = [types.Tool(google_search=types.GoogleSearch())] if use_web_search else []
    # AIにメッセージを送るり、ストリームで受け取る
    # response = client.models.generate_content_stream(
    response = client.models.generate_content(
        model = model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=tutor_prompt,
            tools=tools,
        )
    )
    # # ジェネレーターから1文字（1トークン）ずつ取り出して表示
    # for chunk in response:
    #     # 最新SDKでは chunk.text で内容を取得
    #     if chunk.text:
    #         print(chunk.text, end='', flush=True)
    #         yield chunk.text
    return response.text


def generate_history_answer(target_id, q_text, use_web_search=True):
    # 問題出題者用system promptの読み込み
    with open('tutor_answer_system.txt', 'r', encoding='utf-8') as f:
        tutor_prompt = f.read()

    # 2. get_context_for_rag（相当）の処理で情報を収集
    target_data = G.nodes[target_id]
    
    # 前の出来事（原因）と後の出来事（影響）のトピック名を取得
    causes = [G.nodes[p]['topic'] for p in G.predecessors(target_id)]
    effects = [G.nodes[n]['topic'] for n in G.successors(target_id)]

    # 3. システムプロンプトと指示の組み立て
    # 歴史データの構造をそのままLLMに伝えます
    context = f"""
    【対象の出来事】: {target_data['topic']} ({target_data['year']}年)
    【原因】: {target_data['context_cause']} (関連: {', '.join(causes)})
    【内容】: {target_data['event_detail']}
    【結果・影響】: {target_data['context_effect']} (関連: {', '.join(effects)})
    【重要人物】: {', '.join(target_data['key_persons'])}
    【重要語句】: {', '.join(target_data['keywords'])}
    """

    prompt = f"""
    以下の【問題】と【資料】を読み、【問題】に対する正確な解答を中学生が理解できるように作成してください。
    【問題】
    {q_text}
    【資料】
    {context}
    【解答作成の指針】
    - STYLE1:空欄に重要語句を充填する問題の方針に従って、解答を作成してください。
    """

    # Web検索ツールの設定
    tools = [types.Tool(google_search=types.GoogleSearch())] if use_web_search else []
    # AIにメッセージを送るり、ストリームで受け取る
    response = client.models.generate_content(
        model = model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=tutor_prompt,
            tools=tools,
        )
    )

    return response.text


def generate_history_written_exam(target_id, use_web_search=True):
    # 問題出題者用system promptの読み込み
    with open('tutor_system_w_gemini.txt', 'r', encoding='utf-8') as f:
        tutor_prompt = f.read()

    # 2. get_context_for_rag（相当）の処理で情報を収集
    target_data = G.nodes[target_id]
    
    # 前の出来事（原因）と後の出来事（影響）のトピック名を取得
    causes = [G.nodes[p]['topic'] for p in G.predecessors(target_id)]
    effects = [G.nodes[n]['topic'] for n in G.successors(target_id)]

    # 3. システムプロンプトと指示の組み立て
    # 歴史データの構造をそのままLLMに伝えます
    context = f"""
    【対象の出来事】: {target_data['topic']} ({target_data['year']}年)
    【原因】: {target_data['context_cause']} (関連: {', '.join(causes)})
    【内容】: {target_data['event_detail']}
    【結果・影響】: {target_data['context_effect']} (関連: {', '.join(effects)})
    【重要人物】: {', '.join(target_data['key_persons'])}
    【重要語句】: {', '.join(target_data['keywords'])}
    """

#    最初にQ:をつけて出力してください。
    prompt = f"""
    以下の【資料】を読み、中学受験生が歴史の流れや原因、影響を理解できているかを確認するための問題を1問作成してください。
    【資料】
    {context}
    【問題作成の指針】
    - STYLE:記述問題のRULEやEXSAMPLEに従い、資料に関連する問題を出力する。
    - 問題文に、「【資料】を読み」などは書かない。なぜなら、回答者には【資料】を見せていない。
    """
    # Web検索ツールの設定
    tools = [types.Tool(google_search=types.GoogleSearch())] if use_web_search else []

    #response = client.models.generate_content_stream(
    response = client.models.generate_content(
        model = model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=tutor_prompt,
            tools=tools,
        )
    )
    # # ジェネレーターから1文字（1トークン）ずつ取り出して表示
    # for chunk in response:
    #     # 最新SDKでは chunk.text で内容を取得
    #     if chunk.text:
    #         print(chunk.text, end='', flush=True)
    #         yield chunk.text
    return response.text



def generate_history_written_answer(target_id, q_text, use_web_search=True):
    # 問題出題者用system promptの読み込み
    with open('tutor_answer_system_w.txt', 'r', encoding='utf-8') as f:
        tutor_prompt = f.read()
    #print(tutor_prompt)

    # 2. get_context_for_rag（相当）の処理で情報を収集
    target_data = G.nodes[target_id]
    
    # 前の出来事（原因）と後の出来事（影響）のトピック名を取得
    causes = [G.nodes[p]['topic'] for p in G.predecessors(target_id)]
    effects = [G.nodes[n]['topic'] for n in G.successors(target_id)]

    # 3. システムプロンプトと指示の組み立て
    # 歴史データの構造をそのままLLMに伝えます
    context = f"""
    【対象の出来事】: {target_data['topic']} ({target_data['year']}年)
    【原因】: {target_data['context_cause']} (関連: {', '.join(causes)})
    【内容】: {target_data['event_detail']}
    【結果・影響】: {target_data['context_effect']} (関連: {', '.join(effects)})
    【重要人物】: {', '.join(target_data['key_persons'])}
    【重要語句】: {', '.join(target_data['keywords'])}
    """

    prompt = f"""
    以下の【問題】と【資料】を読み、【問題】に対する正確な解答を中学生が理解できるように作成してください。
    【問題】
    {q_text}
    【資料】
    {context}
    【解答作成の指針】
    - STYLE1:記述問題の方針に従って、解答を作成してください。
    """

    tools = [types.Tool(google_search=types.GoogleSearch())] if use_web_search else []
    # AIにメッセージを送るり、ストリームで受け取る
    response = client.models.generate_content(
        model = model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=tutor_prompt,
            tools=tools,
        )
    )
    
    return response.text

def generate_history_written_judge(target_id, q_text, a_text, student_text, use_web_search=True):
    # 問題出題者用system promptの読み込み
    with open('tutor_judge_system_w.txt', 'r', encoding='utf-8') as f:
        tutor_prompt = f.read()
    #print(tutor_prompt)

    # 2. get_context_for_rag（相当）の処理で情報を収集
    target_data = G.nodes[target_id]
    
    # 前の出来事（原因）と後の出来事（影響）のトピック名を取得
    causes = [G.nodes[p]['topic'] for p in G.predecessors(target_id)]
    effects = [G.nodes[n]['topic'] for n in G.successors(target_id)]

    # 3. システムプロンプトと指示の組み立て
    # 歴史データの構造をそのままLLMに伝えます
    context = f"""
    【対象の出来事】: {target_data['topic']} ({target_data['year']}年)
    【原因】: {target_data['context_cause']} (関連: {', '.join(causes)})
    【内容】: {target_data['event_detail']}
    【結果・影響】: {target_data['context_effect']} (関連: {', '.join(effects)})
    【重要人物】: {', '.join(target_data['key_persons'])}
    【重要語句】: {', '.join(target_data['keywords'])}
    """

    prompt = f"""
    以下の【問題】と【資料】を読み、【問題】に対する正確な解答を中学生が理解できるように作成してください。
    回答者には【資料】は見えないので、「【資料】を参考に」などと書かいてはいけない。
    【問題】
    {q_text}
    【解答】
    {a_text}
    【生徒の回答】
    {student_text}
    【資料】
    {context}
    【正解判定・コメント作成の指針】
    - STYLE1:記述問題の方針に従って、解答を作成してください。
    """

    tools = [types.Tool(google_search=types.GoogleSearch())] if use_web_search else []
    # AIにメッセージを送るり、ストリームで受け取る
    response = client.models.generate_content(
        model = model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=tutor_prompt,
            tools=tools,
        )
    )    
    return response.text


def history_term_selection(target_id) :
    # 1. 対象のノード
    target_data = G.nodes[target_id]

    # 2. 重要語句
    context = f"{target_data['topic']},{','.join(target_data['key_persons'])},{','.join(target_data['keywords'])}"

    return context

# 実行
if __name__ == "__main__":
    start = time.time()

    # HIS_list = ["HIS_701", "HIS_702", "HIS_703", "HIS_704", "HIS_705", "HIS_706", "HIS_707", "HIS_708"]# 1. リストの定義
    # selected_id = random.choice(HIS_list)
    
    selected_id = "HIS_907"
    q_text = ""
    
    # ## 穴埋め問題 ##
    # q_response = generate_history_exam(selected_id, False)
    # print(q_response)
    # # 前後の ```json と ``` を取り除く
    # if "json" in q_response:
    #     q_response = q_response.strip("`").replace("json", "", 1).strip()
    # q_response = json.loads(q_response)
    # q_text = q_response[0]["question"]
    # answer_list = q_response[0]["answer"]
    # explanation_text = q_response[0]["explanation"]
    # print(f"{q_text},\n{answer_list},\n{explanation_text}")
    
    # 旧穴埋め問題形式
    # for chunk in generate_history_exam(selected_id, False):
    #     q_text += chunk
    
    # ans_responce = generate_history_answer(selected_id, q_text,False)
    # print(ans_responce)

    # # 前後の ```json と ``` を取り除く
    # if "json" in ans_responce:
    #     ans_responce = ans_responce.strip("`").replace("json", "", 1).strip()
    # answer_full = json.loads(ans_responce)
    # answer_list = answer_full[0]["answer"]
    # print(answer_list)
    
    # ### 記述問題 ###
    q_response = generate_history_written_exam(selected_id, False)
    #前後の ```json と ``` を取り除く
    if "json" in q_response:
        q_response = q_response.strip("`").replace("json", "", 1).strip()
    q_response = json.loads(q_response)
    question_text = q_response[0]["question"]
    answer_text = q_response[0]["answer"]

    print(f"{question_text},\n{answer_text}")
    # ### 旧 記述問題 ###
    # for chunk in generate_history_written_exam(selected_id, False):
    #     q_text += chunk
    
    # ans_responce = generate_history_written_answer(selected_id, q_text, True)
    # student_text = "キリスト教弾圧に対し、農民は一揆で対応。大きな混乱を招き、鎖国の徹底に至った。"
    # judge_responce = generate_history_written_judge(selected_id, q_text, ans_responce, student_text, True)
    
    
    # print(ans_responce)
    # print('')
    # print(judge_responce)

    # 語句リスト
    # term = history_term_selection(selected_id)
    # print(term)
    print('')
    print(time.time()-start)