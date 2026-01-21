import networkx as nx
#import matplotlib.pyplot as plt
from pyvis.network import Network
import json
import pickle

# JSONデータの読み込み（先ほどのデータをファイルに保存している前提、または直接変数に代入）

json_path = "docs\muromachi.json"
with open(json_path, 'r', encoding='utf-8') as f:
    history_data = json.load(f)


def make_network_RAG(data):

    # グラフの作成
    G = nx.DiGraph() # 方向付きグラフ
    # 1. ノードの追加
    for item in data:
        # ノードと属性を追加　**itemで全属性を保存
        G.add_node(item['id'], **item)

    # 2. エッジ（矢印）の追加
    # next_events の ID をもとに線を引く
    # 全ノードのIDをセット（集合）にしておくと、チェックが高速になる
    node_ids = set(G.nodes()) 
    for item in data:
        u = item['id']
        for v in item.get('next_events', []):
            # 相手のノードがデータ内に存在する場合のみ線を引く
            if v in node_ids: # 高速な存在チェック
                G.add_edge(u, v)

    # RAG用に保存
    with open("history_graph.pkl", "wb") as f:
        pickle.dump(G, f)


def draw_interactive_history(data):
    # 1. Pyvisのネットワークオブジェクトを作成
    # directed=Trueで矢印を有効化
    net = Network(height="800px", width="100%", bgcolor="#ffffff", font_color="black", directed=True)

    # 年代ごとのノード数をカウントするための辞書
    year_counts = {} # 重なり防止ロジックのための追加 

    # 2. データの追加
    for item in data:

        node_id = item['id']
        year = item['year']
        importance = item.get('importance', 3) # デフォルトは3

        # --- 重要度(1-5)に応じた色設定 ---
        if importance >= 5:
            node_color = "#ff4d4d"  # 濃い赤（最重要）
        elif importance == 4:
            node_color = "#ff944d"  # オレンジ（重要）
        elif importance == 3:
            node_color = "#ffd11a"  # 黄色（普通）
        else:
            node_color = "#4db8ff"  # 水色（補足的）
        
        # --- 重なり防止ロジック --- # 追加
        if year not in year_counts:
            year_counts[year] = 0
        else:
            year_counts[year] += 1
        
        # 同じ年の場合、Y座標を 150 ずつ下にずらす
        y_pos = year_counts[year] * 150
        # X座標は年代を強調するため少し広げる（* 10）
        x_pos = year * 10 

        # ポップアップに表示する内容をHTML形式で作成
        # ここにevent_detailやcauseなどを盛り込む
        detail_html = (
            f"【{item['topic']}】\n"
            f"年代: {year}年\n"
            f"場所: {item.get('location', '不明')}\n"
            f"--------------------\n"
            f"原因: {item.get('context_cause', '')}\n"
            f"詳細: {item.get('event_detail', '')}\n"
            f"影響: {item.get('context_effect', '')}\n"
            f"主要人物: {item.get('key_persons', '')}\n"
            f"重要語句: {item.get('keywords', '')}"
        )
    
        
        # ノードの追加
        # titleが「ホバー/クリック」時に表示される内容になります
        net.add_node(
            item['id'], 
            label=f"{item['topic']}\n({item['year']})", 
            title=detail_html,  # ここがクリック/ホバー時の詳細
            shape="dot",
            size=20,
            color=node_color,
            x=x_pos, 
            y=y_pos, # 計算したY座標を適用
            physics=False # 座標を固定するために物理演算をオフにする
        )

    for item in data:
        u = item['id']
        for v in item.get('next_events', []):
            # 接続先が存在する場合のみ矢印を引く
            if any(d['id'] == v for d in data):
                #net.add_edge(u, v, color="#999999", width=2, arrowStrikethrough=False)
                 # エッジの設定を詳細化
                net.add_edge(
                    u, v, 
                    color="#999999", 
                    width=2, 
                    smooth={
                        'type': 'curvedCW', # 時計回りにカーブさせる（重なり防止）
                        'roundness': 0.2    # カーブの強さ（0.1〜0.5程度で調整）
                    },
                    arrows={'to': {'enabled': True, 'scaleFactor': 1}}
                )

    # 4. オプション設定（物理シミュレーションをオフにすると年代順の配置が崩れにくい）
    #net.toggle_physics(False) 
    # エッジの重なりを自動計算する設定をセットする
    net.set_options("""
    var options = {
      "edges": {
        "smooth": {
          "type": "curvedCW",
          "forceDirection": "none",
          "roundness": 0.2
        }
      },
      "physics": {
        "enabled": false
      }
    }
    """)

    # 5. 保存して表示
    net.show("history_graph.html", notebook=False)



# 実行
if __name__ == "__main__":
    # RAG用にネットワークの作成
    make_network_RAG(history_data)
    # 表示用ネットワークの作成
    draw_interactive_history(history_data)
