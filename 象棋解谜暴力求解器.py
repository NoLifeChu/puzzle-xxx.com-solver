from playwright.sync_api import sync_playwright
from collections import deque
import time
import tkinter as tk


def timer(func):
    def wrapper(*args, **kwargs):
        print("---------------开始运行---------------")
        start = time.perf_counter()
        result = func(*args, **kwargs)
        print("--------------结束运行---------------")
        print(f"用时：{time.perf_counter() - start:.4f}秒")
        return result
    return wrapper

def fetch_chess(url="https://www.puzzle-chess-ranger.com/"):
    """
    三合一通用象棋解谜抓取器 (自动识别 独棋/单人象棋/背水一战)
    返回: (mode, board)
    - mode: 'ranger' | 'solo' | 'melee' | 'unknown'
    - board: {(x, y): (piece, color)}，(0,0)为左下角a1，color为'w'/'g'/'b'
    """
    print(f"正在后台抓取象棋页面: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-glyph-given path")

        data = page.evaluate("""() => {
            let infoText = (document.querySelector('.puzzleInfo')?.innerText || '').toLowerCase();
            let mode = 'unknown';
            if (infoText.includes('独棋') || infoText.includes('chess ranger')) {
                mode = 'ranger';
            } else if (infoText.includes('单人象棋') || infoText.includes('solo chess')) {
                mode = 'solo';
            } else if (infoText.includes('背水一战') || infoText.includes('chess melee')) {
                mode = 'melee';
            }

            const SIG_MAP = {
                'Mccccchcccccz': 'P',
                'Mcccccccczmccccccccccccz': 'B',
                'Mlcccccccccclcccz': 'N',
                'Mlllllllllllllllllllllllllz': 'R',
                'Mlcccccllllcccccllccccclccccccccccclccccczmccccz': 'Q',
                'Mccccclclcccz': 'K',
                'Mccccclllcccccccccz': 'P',
                'Mccllccccccclcclcccccccccccccllcccllccccccllcz': 'B',
                'Mclllcccccccccllclccccllccllcccclcllcccclccz': 'N',
                'Mlllllllllllllllllllllllllllllllllllllllz': 'R',
                'Mlccccccccllccccccccllccccccccllcccccccclccllcccccccllccccllcccccccccllcccclccccccccz': 'Q',
                'Mccllccllcccccccccllcccclcccccccccllcclz': 'K'
            };

            let paper = document.querySelector('.pz-l-paper');
            let glyph = document.querySelector('.pz-l-glyph-given');
            let b = paper.getBBox();
            let step = b.width / 8;
            let result = [];

            glyph.querySelectorAll('path[class*="pz-s-ch-p"]').forEach(p => {
                let cls = p.getAttribute('class') || '';
                let color = cls.includes('ch-b') ? 'b' : (cls.includes('ch-moved') ? 'g' : 'w');
                let sig = (p.getAttribute('d') || '').replace(/[^a-zA-Z]/g, '');
                let piece = SIG_MAP[sig];
                if (!piece) return;

                let box = p.getBBox();
                let x = Math.floor((box.x + box.width / 2 - b.x) / step);
                let y = 7 - Math.floor((box.y + box.height / 2 - b.y) / step);
                result.push([x, y, piece, color]);
            });

            return { mode: mode, pieces: result };
        }""")

        browser.close()
        board = {(x, y): (piece, color) for x, y, piece, color in data["pieces"]}
        print(f"✔ 抓取成功！模式: {data['mode']} | 共识别 {len(board)} 颗棋子")
        return data["mode"], board


def show_chess(mode, board, solution_moves):
    """
    象棋解谜时间轴回放看板 (适配 独棋 / 单人象棋 / 背水一战)
    - mode: 'ranger' | 'solo' | 'melee'
    - board: fetch_chess 返回的初始字典 {(x, y): (piece, color)}
    - solution_moves: solve_solo_chess 返回的步法列表 [((sx, sy), (ex, ey), mover, captured), ...]
    """
    if not solution_moves:
        print("无解，无法生成时间轴回放！")
        return

    # 1. 预演并记录时间轴上的每一步盘面快照
    snapshots = [dict(board)]
    cur = dict(board)
    for (sx, sy), (ex, ey), mover, _ in solution_moves:
        cur = dict(cur)
        piece, color = cur.pop((sx, sy))
        if mode == 'solo':
            color = {'w': 'g', 'g': 'b', 'b': 'b'}[color]
        cur[(ex, ey)] = (piece, color)
        snapshots.append(cur)

    total_steps = len(solution_moves)
    mode_names = {'ranger': '独棋 (Chess Ranger)', 'solo': '单人象棋 (Solo Chess)', 'melee': '背水一战 (Chess Melee)'}

    root = tk.Tk()
    root.title(f"{mode_names.get(mode, '象棋解谜')} - 时间轴回放 [←/→单步 | 空格播放]")

    sq = 66
    margin = 36
    board_px = sq * 8
    cw = board_px + margin * 2
    ch = board_px + margin * 2

    # 顶部状态栏
    info_var = tk.StringVar()
    tk.Label(root, textvariable=info_var, font=("Microsoft YaHei", 12, "bold"), pady=8).pack()

    # 棋盘画布
    canvas = tk.Canvas(root, width=cw, height=ch, bg="#F5F5F5", highlightthickness=0)
    canvas.pack()

    # 底部时间轴控件
    ctrl_frame = tk.Frame(root, pady=8)
    ctrl_frame.pack(fill=tk.X, padx=20)

    step_var = tk.IntVar(value=0)
    is_playing = [False]
    after_id = [None]

    GLYPHS = {'K': '♚', 'Q': '♛', 'R': '♜', 'B': '♝', 'N': '♞', 'P': '♟'}

    def notation(x, y):
        return f"{chr(x + 97)}{y + 1}"

    def draw_step(step):
        canvas.delete("all")
        state = snapshots[step]

        # 高亮当前步的起点与终点
        last_move = solution_moves[step - 1] if step > 0 else None
        hl_start = last_move[0] if last_move else None
        hl_end = last_move[1] if last_move else None

        # 更新标题文字
        if step == 0:
            info_var.set(f"Step 0 / {total_steps} | 初始局面（共 {len(state)} 子）")
        else:
            (sx, sy), (ex, ey), mover, cap = last_move
            cap_piece = cap[0] if isinstance(cap, tuple) else cap
            info_var.set(f"Step {step} / {total_steps} | {mover} ({notation(sx, sy)}) 吃掉 {cap_piece} ({notation(ex, ey)})")

        # 绘制 8x8 棋盘与坐标轴
        for col in range(8):
            for row in range(8):  # row 0=顶部8行, 7=底部1行
                x = col
                y = 7 - row
                x1 = margin + col * sq
                y1 = margin + row * sq
                x2, y2 = x1 + sq, y1 + sq

                is_light = (col + row) % 2 == 0
                bg = "#F0D9B5" if is_light else "#B58863"
                if (x, y) == hl_start:
                    bg = "#F6F669"
                elif (x, y) == hl_end:
                    bg = "#A9D18E"

                canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline="#8B6B4D", width=0.5)

        # 绘制坐标标签 (a-h, 1-8)
        font_coord = ("Arial", 10, "bold")
        for i in range(8):
            canvas.create_text(margin + (i + 0.5) * sq, margin + board_px + 16, text=chr(97 + i), font=font_coord, fill="#444444")
            canvas.create_text(margin - 16, margin + (i + 0.5) * sq, text=str(8 - i), font=font_coord, fill="#444444")

        # 若为当前刚走完的步，画一条清晰的吃子方向箭头
        if last_move:
            (sx, sy), (ex, ey), _, _ = last_move
            ax1 = margin + (sx + 0.5) * sq
            ay1 = margin + (7 - sy + 0.5) * sq
            ax2 = margin + (ex + 0.5) * sq
            ay2 = margin + (7 - ey + 0.5) * sq
            canvas.create_line(ax1, ay1, ax2, ay2, fill="#D32F2F", width=3.5, arrow=tk.LAST, arrowshape=(12, 15, 5))

        # 绘制棋子（带投影，确保白/灰/黑在深浅格上都清晰）
        font_piece = ("Segoe UI Symbol", int(sq * 0.58))
        for (x, y), (piece, color) in state.items():
            cx = margin + (x + 0.5) * sq
            cy = margin + (7 - y + 0.5) * sq
            glyph = GLYPHS.get(piece, piece)

            if color == 'w':
                canvas.create_text(cx + 1.5, cy + 1.5, text=glyph, font=font_piece, fill="#222222")
                canvas.create_text(cx, cy, text=glyph, font=font_piece, fill="#FFFFFF")
            elif color == 'g':
                canvas.create_text(cx + 1.5, cy + 1.5, text=glyph, font=font_piece, fill="#222222")
                canvas.create_text(cx, cy, text=glyph, font=font_piece, fill="#90A4AE")
            else:
                canvas.create_text(cx + 1, cy + 1, text=glyph, font=font_piece, fill="#E0E0E0")
                canvas.create_text(cx, cy, text=glyph, font=font_piece, fill="#111111")

    def set_step(val):
        s = max(0, min(total_steps, int(val)))
        step_var.set(s)
        draw_step(s)

    def toggle_play():
        if is_playing[0]:
            is_playing[0] = False
            play_btn.config(text="▶ 播放")
            if after_id[0]:
                root.after_cancel(after_id[0])
        else:
            if step_var.get() >= total_steps:
                set_step(0)
            is_playing[0] = True
            play_btn.config(text="⏸ 暂停")
            tick()

    def tick():
        if not is_playing[0]:
            return
        cur_s = step_var.get()
        if cur_s < total_steps:
            set_step(cur_s + 1)
            after_id[0] = root.after(800, tick)
        else:
            is_playing[0] = False
            play_btn.config(text="▶ 播放")

    # 滑块时间轴
    scale = tk.Scale(ctrl_frame, from_=0, to=total_steps, orient=tk.HORIZONTAL,
                     variable=step_var, showvalue=False, command=lambda v: draw_step(int(v)))
    scale.pack(fill=tk.X, pady=(0, 6))

    # 控制按钮区
    btn_frame = tk.Frame(ctrl_frame)
    btn_frame.pack()
    tk.Button(btn_frame, text="|◀ 起点", width=8, command=lambda: set_step(0)).pack(side=tk.LEFT, padx=4)
    tk.Button(btn_frame, text="◀ 上一步", width=8, command=lambda: set_step(step_var.get() - 1)).pack(side=tk.LEFT, padx=4)
    play_btn = tk.Button(btn_frame, text="▶ 播放", width=8, command=toggle_play)
    play_btn.pack(side=tk.LEFT, padx=4)
    tk.Button(btn_frame, text="下一步 ▶", width=8, command=lambda: set_step(step_var.get() + 1)).pack(side=tk.LEFT, padx=4)
    tk.Button(btn_frame, text="终点 ▶|", width=8, command=lambda: set_step(total_steps)).pack(side=tk.LEFT, padx=4)

    # 键盘快捷键
    root.bind("<Left>", lambda e: set_step(step_var.get() - 1))
    root.bind("<Right>", lambda e: set_step(step_var.get() + 1))
    root.bind("<space>", lambda e: toggle_play())

    draw_step(0)
    root.mainloop()

def to_chess_notation(x, y):
    """辅助函数：将坐标 (0,0) 转换为 'a1'"""
    return f"{chr(x + 97)}{y + 1}"


def generate_moves(turn, state:dict):
    """
    生成所有合法移动。
    返回列表，每个元素为: (new_state, move_description)
    move_description 格式: ((start_x, start_y), (end_x, end_y), moving_piece, captured_piece)
    """
    results = []
    
    # 遍历当前棋盘上的每一个棋子
    for (x, y), piece123 in list(state.items()):
        piece,left_step,kind=piece123
        # 背水一战：没到你的轮次可不能移动
        if (kind==1 and turn==-1) or (kind==-1 and turn==1):
            continue
        # 单人象棋：移动次数用尽的可不能再移动了
        if left_step==0:
            continue
        # 定义各类棋子的移动规则，同时就检测是否吃子，最后留下的可能移动全部是吃子移动
        possible_moves = []
        
        if piece == 'K': # King
            directions = [(-1,-1), (-1,0), (-1,1), (0,-1), 
                         (0,1), (1,-1), (1,0), (1,1)]
            for dx, dy in directions:
                if (nx:=x+dx) in range(8) and (ny:=y+dy) in range(8):
                    if (nx, ny) in state:
                        possible_moves.append((nx, ny))
                    
        elif piece == 'Q': # Queen
            dirs = [(-1,0), (1,0), (0,-1), (0,1),
                    (-1,-1), (-1,1), (1,-1), (1,1)]
            for dx, dy in dirs:
                step = 1
                while (nx:=x+dx*step) in range(8) and (ny:=y+dy*step) in range(8):
                    if (nx, ny) in state:# 遇到棋子（无论敌我）停止
                        possible_moves.append((nx, ny))
                        break
                    step += 1
                    
        elif piece == 'R': # Rook
            for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                step = 1
                while (nx:=x+dx*step) in range(8) and (ny:=y+dy*step) in range(8):
                    if (nx, ny) in state:# 遇到棋子（无论敌我）停止
                        possible_moves.append((nx, ny))
                        break
                    step += 1
                    
        elif piece == 'B': # Bishop
            for dx, dy in [(-1,-1), (-1,1), (1,-1), (1,1)]:
                step = 1
                while (nx:=x+dx*step) in range(8) and (ny:=y+dy*step) in range(8):
                    if (nx, ny) in state:# 遇到棋子（无论敌我）停止
                        possible_moves.append((nx, ny))
                        break
                    step += 1
                    
        elif piece == 'N': # Knight
            for dx, dy in [(-2,-1), (-2,1), (-1,-2), (-1,2),
                          (1,-2), (1,2), (2,-1), (2,1)]:
                if (nx:=x+dx) in range(8) and (ny:=y+dy) in range(8):
                    if (nx, ny) in state:
                        possible_moves.append((nx, ny))
                    
        elif piece == 'P': # Pawn (注意：这里沿用了原代码的规则，即向右/左对角线移动)
            if kind==-1:
                dir = ((-1,-1),(1,-1))
            else:
                dir = ((-1,1),(1,1)) 
            for dx, dy in dir:
                if (nx:=x+dx) in range(8) and (ny:=y+dy) in range(8):
                    if (nx, ny) in state:
                        possible_moves.append((nx, ny))

        # 检查所有生成的潜在移动是否有效（已经确保都是吃子了；但必须吃正确的子）
        for nx, ny in possible_moves:

            captured = state[(nx, ny)]

            if captured[2]==3 or kind+captured[2]==2 or kind+captured[2]==-2:#吃到不该吃的了
                continue
            
            # 创建新状态
            new_state = dict(state)
            del new_state[(x, y)]      # 移除原位置
            new_state[(nx, ny)] = (piece,left_step-1,kind) # 移动到新位置（覆盖被吃掉的棋子）
            
            # 记录详细的移动信息
            move_info = ((x, y), (nx, ny), piece, captured)
            results.append((new_state, move_info))
    
    return results


def solve_solo_chess(mode,initial:dict):
    """BFS核心算法"""
    # 队列存储: (当前状态, 轮次（仅背水一战有用）, 历史动作列表)
    if mode=='melee':
        queue = deque([(initial, 1, [])])
    else:
        queue = deque([(initial, 0, [])])
    # 记录已访问状态的哈希值
    visited = set()
    initial_hash = frozenset(initial.items())
    visited.add(initial_hash)
    
    while queue:
        state, turn, move_history = queue.popleft()
        
        # 胜利条件：只剩一个棋子
        if len(state) == 1:
            return move_history
        
        # 生成并遍历下一步
        for next_state, move_detail in generate_moves(turn, state):
            state_hash = frozenset(next_state.items())
            if state_hash not in visited:
                visited.add(state_hash)
                # 将当前动作加入历史记录
                new_history = move_history + [move_detail]
                queue.append((next_state, turn*-1, new_history))
    
    return None


def main(mode,board):
    #1、根据board初始化
    initial_state={}#(类型，剩余步数，0：通用、1和-1：背水一战的白黑方、3：单人象棋的王)
    if mode=='ranger':
        for i in board:
            initial_state[i]=(board[i][0],len(board),0)
    elif mode=='solo':
        for i in board:
            if board[i][0]=='K':
                initial_state[i]=(board[i][0],{'w':2,'g':1,'b':0}[board[i][1]],3)
            else:
                initial_state[i]=(board[i][0],{'w':2,'g':1,'b':0}[board[i][1]],0)
    else:
        for i in board:
            initial_state[i]=(board[i][0],len(board),{'w':1,'b':-1}[board[i][1]])


    print(f"初始棋子数: {len(initial_state)}")
    print("正在计算解法...\n")

    solution_moves = solve_solo_chess(mode, initial_state)

    if solution_moves:
        print(f"找到解法，共 {len(solution_moves)} 步:")
        print("-" * 40)
        for i, (start, end, mover, captured) in enumerate(solution_moves, 1):
            pos_start = to_chess_notation(*start)
            pos_end = to_chess_notation(*end)
            print(f"Step {i}: {mover} ({pos_start}) 吃掉了 {captured} ({pos_end})")
        print("-" * 40)
        # 最后显示剩下的棋子（通过最后一步的动作推断）
        final_piece = solution_moves[-1][2]
        final_pos = to_chess_notation(*solution_moves[-1][1])
        print(f"最终剩余: {final_piece} 在 {final_pos}")
        show_chess(mode,board,solution_moves)
    else:
        print("无解 (No solution exists)")


#一个独棋
mode = 'ranger'
board = {
    (0, 7): ('B', 'w'),
    (7, 7): ('B', 'w'),
    (1, 6): ('P', 'w'),
    (6, 6): ('P', 'w'),
    (0, 5): ('P', 'w'),
    (1, 5): ('R', 'w'),
    (0, 3): ('N', 'w'),
    (4, 2): ('N', 'w'),
    (7, 2): ('N', 'w'),
    (7, 1): ('R', 'w'),
    (2, 0): ('R', 'w'),
    (5, 0): ('B', 'w')
}

#一个单人象棋
mode = 'solo'
board = {
    (1, 7): ('B', 'w'),
    (5, 7): ('B', 'w'),
    (3, 5): ('R', 'w'),
    (3, 3): ('B', 'w'),
    (5, 3): ('R', 'w'),
    (6, 3): ('P', 'w'),
    (2, 2): ('N', 'w'),
    (1, 1): ('P', 'w'),
    (4, 1): ('K', 'w'),
    (7, 1): ('N', 'w'),
    (5, 1): ('P', 'w'),
    (4, 2): ('P', 'w')
}

#一个背水一战
mode = 'melee'
board = {
    (4, 6): ('N', 'b'),
    (5, 6): ('B', 'w'),
    (4, 5): ('N', 'b'),
    (3, 4): ('P', 'w'),
    (4, 4): ('B', 'b'),
    (1, 3): ('P', 'b'),
    (5, 3): ('R', 'w'),
    (6, 3): ('N', 'w'),
    (1, 2): ('B', 'b'),
    (4, 2): ('N', 'b'),
    (6, 2): ('P', 'w'),
    (1, 1): ('Q', 'w'),
    (2, 1): ('P', 'w'),
    (4, 1): ('B', 'b')
}
mode,board=fetch_chess('https://cn.puzzle-chess.com/chess-melee-monthly/')

main(mode,board)