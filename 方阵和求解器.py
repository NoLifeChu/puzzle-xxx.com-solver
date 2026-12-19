from itertools import product
from playwright.sync_api import sync_playwright
import tkinter as tk
def fetch_kakurasu(url="https://www.puzzle-kakurasu.com/"):
    """
    新版方阵和无头抓取器（适配 pz-board SVG 引擎）
    返回 (row_task, col_task)
    """
    print(f"正在后台抓取方阵和: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-dock-top text.pz-t-kk-clue")

        data = page.evaluate("""() => {
            let colEls = Array.from(document.querySelectorAll('.pz-l-dock-top text.pz-t-kk-clue'));
            let rowEls = Array.from(document.querySelectorAll('.pz-l-dock-side text.pz-t-kk-clue'));

            colEls.sort((a, b) => parseFloat(a.getAttribute('x')) - parseFloat(b.getAttribute('x')));
            rowEls.sort((a, b) => parseFloat(a.getAttribute('y')) - parseFloat(b.getAttribute('y')));

            return {
                row_task: rowEls.map(el => parseInt(el.textContent.trim(), 10)),
                col_task: colEls.map(el => parseInt(el.textContent.trim(), 10))
            };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: {len(data['col_task'])}x{len(data['row_task'])}")
        return data["row_task"], data["col_task"]

def show_kakurasu(ll, row_task, col_task):
    """
    方阵和 (Kakurasu) 可视化看板
    - ll: 2D 矩阵 (1: 涂黑, 0: 留白)
    - row_task: 右侧行目标和
    - col_task: 底部列目标和
    - 自动核对每行/列实际加权和，达标显示深绿，未达标标红
    """
    height = len(ll)
    width = len(ll[0])

    root = tk.Tk()
    root.title(f"Kakurasu ({width}x{height}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(28, min(48, 650 // max(width, height)))
    margin_tl = max(44, cell_size + 10)  # 留给顶部/左侧 1,2,3... 权重标尺
    margin_rb = max(56, cell_size + 16)  # 留给右侧/底部 row_task, col_task

    board_w = width * cell_size
    board_h = height * cell_size
    total_w = margin_tl + board_w + margin_rb
    total_h = margin_tl + board_h + margin_rb

    view_w = min(total_w + 30, int(screen_w * 0.85))
    view_h = min(total_h + 30, int(screen_h * 0.85))
    root.geometry(f"{view_w}x{view_h}+{(screen_w - view_w)//2}+{(screen_h - view_h)//2}")

    frame = tk.Frame(root)
    frame.pack(fill=tk.BOTH, expand=True)

    canvas = tk.Canvas(frame, bg="#2B2B2B", scrollregion=(0, 0, total_w, total_h))
    h_bar = tk.Scrollbar(frame, orient=tk.HORIZONTAL, command=canvas.xview)
    v_bar = tk.Scrollbar(frame, orient=tk.VERTICAL, command=canvas.yview)
    canvas.configure(xscrollcommand=h_bar.set, yscrollcommand=v_bar.set)
    h_bar.pack(side=tk.BOTTOM, fill=tk.X)
    v_bar.pack(side=tk.RIGHT, fill=tk.Y)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    for btn in ("<ButtonPress-1>", "<ButtonPress-2>", "<ButtonPress-3>"):
        canvas.bind(btn, lambda e: canvas.scan_mark(e.x, e.y))
    for motion in ("<B1-Motion>", "<B2-Motion>", "<B3-Motion>"):
        canvas.bind(motion, lambda e: canvas.scan_dragto(e.x, e.y, gain=1))
    canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

    # 白色画板底衬
    canvas.create_rectangle(10, 10, total_w - 10, total_h - 10, fill="#FAFAFA", outline="#CCCCCC")

    font_weight = ("Arial", max(9, int(cell_size * 0.30)))
    font_task = ("Arial", max(10, int(cell_size * 0.34)), "bold")

    # 1. 绘制棋盘格子 (1=黑, 0=白)
    for r in range(height):
        for c in range(width):
            x1 = margin_tl + c * cell_size
            y1 = margin_tl + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            val = ll[r][c]
            if val == 1:
                fill_col = "#222222"
            elif val == 0:
                fill_col = "#FFFFFF"
            else:
                fill_col = "#E0E0E0"

            canvas.create_rectangle(x1, y1, x2, y2, fill=fill_col, outline="#888888", width=1)

    # 棋盘加粗外框
    canvas.create_rectangle(margin_tl, margin_tl, margin_tl + board_w, margin_tl + board_h,
                            outline="#000000", width=2.5)

    # 2. 绘制顶部 & 左侧权重标尺 (1, 2, 3...)，以及右侧 row_task & 底部 col_task
    for r in range(height):
        cy = margin_tl + (r + 0.5) * cell_size
        # 左侧权重
        canvas.create_text(margin_tl - cell_size * 0.45, cy, text=str(r + 1),
                           font=font_weight, fill="#666666")
        # 右侧目标和 + 自动验算配色
        actual_sum = sum((c + 1) for c in range(width) if ll[r][c] == 1)
        col_ok = "#1B5E20" if actual_sum == row_task[r] else "#D32F2F"
        canvas.create_text(margin_tl + board_w + cell_size * 0.52, cy, text=str(row_task[r]),
                           font=font_task, fill=col_ok)

    for c in range(width):
        cx = margin_tl + (c + 0.5) * cell_size
        # 顶部权重
        canvas.create_text(cx, margin_tl - cell_size * 0.45, text=str(c + 1),
                           font=font_weight, fill="#666666")
        # 底部目标和 + 自动验算配色
        actual_sum = sum((r + 1) for r in range(height) if ll[r][c] == 1)
        col_ok = "#1B5E20" if actual_sum == col_task[c] else "#D32F2F"
        canvas.create_text(cx, margin_tl + board_h + cell_size * 0.52, text=str(col_task[c]),
                           font=font_task, fill=col_ok)

    root.mainloop()

def main():
    size = len(row_task)
    
    # 1. 生成四库全书：存纯粹的 0/1 元组，根据加权和归类
    # 比如 biglist[14] 存所有加权和等于 14 的 (0, 1, 0, ...) 序列
    biglist = {}
    weights = [i + 1 for i in range(size)] # [1, 2, 3, ..., size]
    
    for bits in product([0, 1], repeat=size):
        # 计算当前 01 序列的加权和
        current_sum = sum(b * w for b, w in zip(bits, weights))
        if current_sum not in biglist:
            biglist[current_sum] = []
        biglist[current_sum].append(bits)

    answer = [[-1] * size for _ in range(size)]
    effect = 1
    
    while effect > 0:
        effect = 0
        
        # --- 行检查 ---
        for i in range(size):
            target = row_task[i]
            # 取出所有总和符合要求的备选方案
            possibility = biglist.get(target, [])
            
            # 用列表推导式过滤，彻底告别一边循环一边 remove 的 Bug！
            for j in range(size):
                if answer[i][j] == 0:
                    possibility = [p for p in possibility if p[j] == 0]
                elif answer[i][j] == 1:
                    possibility = [p for p in possibility if p[j] == 1]
            
            if not possibility:
                continue # 没有备选方案说明可能发生矛盾
                
            # 统计这一行在每一个未知格上的共识
            for j in range(size):
                if answer[i][j] != -1:
                    continue
                # 取出所有备选方案在第 j 格上的取值集合
                values_at_j = {p[j] for p in possibility}
                if values_at_j == {1}: # 所有解法都必须选它
                    answer[i][j] = 1
                    effect += 1
                elif values_at_j == {0}: # 所有解法都不能选它
                    answer[i][j] = 0
                    effect += 1

        # --- 列检查（和行检查完全镜像，直接复制改几个下标就行！） ---
        for j in range(size):
            target = col_task[j]
            possibility = biglist.get(target, [])
            
            for i in range(size):
                if answer[i][j] == 0:
                    possibility = [p for p in possibility if p[i] == 0]
                elif answer[i][j] == 1:
                    possibility = [p for p in possibility if p[i] == 1]
                    
            if not possibility:
                continue
                
            for i in range(size):
                if answer[i][j] != -1:
                    continue
                values_at_i = {p[i] for p in possibility}
                if values_at_i == {1}:
                    answer[i][j] = 1
                    effect += 1
                elif values_at_i == {0}:
                    answer[i][j] = 0
                    effect += 1

    return answer

#
row_task = [47,72,77,55,39,56,74,57,70,30,44,63]
col_task = [33,67,47,65,61,75,44,67,32,51,52,65]

#
row_task,col_task=fetch_kakurasu('https://cn.puzzle-kakurasu.com/?size=12')

ll = main()
show_kakurasu(ll,row_task,col_task)