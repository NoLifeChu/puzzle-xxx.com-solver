from itertools import permutations
from playwright.sync_api import sync_playwright
import tkinter as tk
def fetch_skyscrapers(url="https://www.puzzle-skyscrapers.com/"):
    """
    新版高楼无头抓取器（适配 pz-board SVG 引擎）
    返回 (size, row_task, col_task, grid)
    """
    print(f"正在后台抓取高楼: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-grid path")

        data = page.evaluate("""() => {
            let gridEl = document.querySelector('.pz-l-grid');
            let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

            let gridPath = Array.from(gridEl.querySelectorAll('path')).map(p => p.getAttribute('d') || '').join(' ');
            let regCell = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*h\\s*([\\d.-]+)\\s*v\\s*([\\d.-]+)/g;
            let rawX = [], rawY = [];
            let m;

            while ((m = regCell.exec(gridPath)) !== null) {
                let x = parseFloat(m[1]), y = parseFloat(m[2]);
                let w = parseFloat(m[3]), h = parseFloat(m[4]);
                if (w > 15) rawX.push(x + w / 2);
                if (h > 15) rawY.push(y + h / 2);
            }

            function cluster(values) {
                values.sort((a, b) => a - b);
                let res = [];
                values.forEach(v => {
                    if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
                });
                return res.sort((a, b) => a - b);
            }

            let colCenters = cluster(rawX);
            let rowCenters = cluster(rawY);
            let size = rowCenters.length;
            let step = colCenters[1] - colCenters[0];

            function getNearest(val, arr) {
                let bestIdx = 0, minDiff = 999999;
                for (let i = 0; i < arr.length; i++) {
                    let diff = Math.abs(val - arr[i]);
                    if (diff < minDiff) { minDiff = diff; bestIdx = i; }
                }
                return bestIdx;
            }

            let row_task = Array.from({length: size}, () => [0, 0]);
            let col_task = Array.from({length: size}, () => [0, 0]);
            let grid = Array.from({length: size}, () => Array(size).fill(0));

            textEls.forEach(t => {
                let num = parseInt(t.textContent.trim(), 10);
                if (isNaN(num)) return;
                let x = parseFloat(t.getAttribute('x'));
                let y = parseFloat(t.getAttribute('y'));

                if (t.classList.contains('pz-t-given')) {
                    grid[getNearest(y, rowCenters)][getNearest(x, colCenters)] = num;
                } else if (t.classList.contains('pz-t-clue')) {
                    if (x < colCenters[0] - step * 0.45) {
                        row_task[getNearest(y, rowCenters)][0] = num;
                    } else if (x > colCenters[size - 1] + step * 0.45) {
                        row_task[getNearest(y, rowCenters)][1] = num;
                    } else if (y < rowCenters[0] - step * 0.45) {
                        col_task[getNearest(x, colCenters)][0] = num;
                    } else if (y > rowCenters[size - 1] + step * 0.45) {
                        col_task[getNearest(x, colCenters)][1] = num;
                    }
                }
            });

            return { size: size, row_task: row_task, col_task: col_task, grid: grid };
        }""")

        browser.close()
        row_task = [tuple(p) for p in data["row_task"]]
        col_task = [tuple(p) for p in data["col_task"]]
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']}")
        return data["size"], row_task, col_task, data["grid"]

def show_skyscrapers(size, row_task, col_task, grid):
    """
    高楼 (Skyscrapers) 可视化看板
    - 还原四向箭牌外围提示，并自动验算四向可见楼层数（吻合绿，冲突红）
    """
    root = tk.Tk()
    root.title(f"Skyscrapers ({size}x{size}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(36, min(58, 640 // size))
    pad_side = max(56, cell_size + 14)  # 四周留给箭头提示的空间
    board_px = size * cell_size

    total_w = pad_side * 2 + board_px
    total_h = pad_side * 2 + board_px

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

    def count_visible(line):
        if 0 in line:
            return None
        seen, mx = 0, 0
        for h in line:
            if h > mx:
                seen += 1
                mx = h
        return seen

    def clue_color(line, target):
        seen = count_visible(line)
        if seen is None:
            return "#111111"
        return "#1B5E20" if seen == target else "#D32F2F"

    def draw_arrow_badge(cx, cy, direction, text_str, text_col):
        r = cell_size * 0.34
        tip = r * 1.25
        if direction == "down":
            pts = [cx - r, cy - r, cx + r, cy - r, cx + r, cy + r * 0.35, cx, cy + tip, cx - r, cy + r * 0.35]
        elif direction == "up":
            pts = [cx - r, cy + r, cx + r, cy + r, cx + r, cy - r * 0.35, cx, cy - tip, cx - r, cy - r * 0.35]
        elif direction == "right":
            pts = [cx - r, cy - r, cx + r * 0.35, cy - r, cx + tip, cy, cx + r * 0.35, cy + r, cx - r, cy + r]
        else:  # left
            pts = [cx + r, cy - r, cx - r * 0.35, cy - r, cx - tip, cy, cx - r * 0.35, cy + r, cx + r, cy + r]
        canvas.create_polygon(*pts, fill="#E0E0E0", outline="#666666", width=1.5)
        if text_str:
            canvas.create_text(cx, cy, text=text_str, font=("Arial", max(10, int(cell_size * 0.34)), "bold"), fill=text_col)

    font_main = ("Arial", max(13, int(cell_size * 0.42)), "bold")

    # 1. 绘制棋盘格子与数字
    for r in range(size):
        for c in range(size):
            x1 = pad_side + c * cell_size
            y1 = pad_side + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size
            canvas.create_rectangle(x1, y1, x2, y2, fill="#FFFFFF", outline="#444444", width=1.2)
            val = grid[r][c]
            if val != 0:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=str(val), font=font_main, fill="#111111")

    canvas.create_rectangle(pad_side, pad_side, pad_side + board_px, pad_side + board_px, outline="#000000", width=2.5)

    # 2. 绘制四周箭头提示徽章
    offset = cell_size * 0.58
    for r in range(size):
        cy = pad_side + (r + 0.5) * cell_size
        row_vals = grid[r]
        left_t, right_t = row_task[r]
        if left_t != 0:
            draw_arrow_badge(pad_side - offset, cy, "right", str(left_t), clue_color(row_vals, left_t))
        if right_t != 0:
            draw_arrow_badge(pad_side + board_px + offset, cy, "left", str(right_t), clue_color(row_vals[::-1], right_t))

    for c in range(size):
        cx = pad_side + (c + 0.5) * cell_size
        col_vals = [grid[r][c] for r in range(size)]
        top_t, bot_t = col_task[c]
        if top_t != 0:
            draw_arrow_badge(cx, pad_side - offset, "down", str(top_t), clue_color(col_vals, top_t))
        if bot_t != 0:
            draw_arrow_badge(cx, pad_side + board_px + offset, "up", str(bot_t), clue_color(col_vals[::-1], bot_t))

    root.mainloop()

def view_count(a):
    view=0
    highest=0
    for i in a:
        if i>highest:
            view+=1
            highest=i
    return view

def delete_candidates(): #删除候选数；虽然每次都完整删较复杂，但size=9下无所谓
    for i in range(size):
        for j in range(size):
            if grid[i][j]!=0:
                candidates[i][j]=[]
                for k in range(size):
                    candidates[k][j]=[a for a in candidates[k][j] if a!=grid[i][j]]
                for k in range(size):
                    candidates[i][k]=[a for a in candidates[i][k] if a!=grid[i][j]]

#
row_task = ((0,4),(2,0),(0,4),(4,4),(4,0),(5,0),(0,1),(3,3),(2,2))
col_task = ((0,3),(0,3),(0,2),(0,3),(5,0),(0,2),(0,3),(0,3),(4,0))
grid = [[0,4,0,0,0,6,0,0,2],[0,0,0,0,3,0,0,0,0],[2,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,1,0,0,0],[0,0,7,0,0,0,3,2,0],[0,0,4,0,0,0,0,0,0],[0,0,0,0,0,0,2,0,3],[0,0,0,0,0,0,4,3,0]]
size = len(row_task)
#
size,row_task,col_task,grid=fetch_skyscrapers('https://cn.puzzle-skyscrapers.com/?size=9')

#准备候选数
candidates=[]
for _ in range(size):
    candidates.append([])
    for _ in range(size):
        candidates[-1].append([i for i in range(1,size+1)])
delete_candidates()

#生成四库全书，但9!略大，只储存题目要求的；另外(0,0)不储存
biglist={}
for i in row_task:
    biglist[i]=[]
for i in col_task:
    biglist[i]=[]
for p in permutations(range(1, size + 1)): #p指排列
    sight=(view_count(p),view_count(p[::-1]))
    if sight in biglist:
        biglist[sight].append(p)
    if (sight[0],0) in biglist:
        biglist[(sight[0],0)].append(p)
    if (0,sight[1]) in biglist:
        biglist[(0,sight[1])].append(p)

#正式循环
effect=1
while effect>0:
    effect=0
    #唯一余数
    for i in range(size):
        for j in range(size):
            if len(candidates[i][j])==1:
                effect +=1
                grid[i][j]=candidates[i][j][0]
                delete_candidates()
    #行排除法
    for i in range(size):
        count=[-1]*size
        for j in range(size):
            for k in range(size):
                if k+1 in candidates[i][j]:
                    if count[k]==-1:
                        count[k]=j
                    elif count[k]>=0:
                        count[k]=-99999
        for k in range(size):
            if count[k]>=0:
                effect +=1
                grid[i][count[k]]=k+1
                delete_candidates()
    #列排除法
    for i in range(size):
        count=[-1]*size
        for j in range(size):
            for k in range(size):
                if k+1 in candidates[j][i]:
                    if count[k]==-1:
                        count[k]=j
                    elif count[k]>=0:
                        count[k]=-99999
        for k in range(size):
            if count[k]>=0:
                effect +=1
                grid[count[k]][i]=k+1
                delete_candidates()

    #行高楼
    for i in range(size):
        task=row_task[i]
        possibility = biglist.get(task, [])
        if not possibility:
            continue # 说明是(0,0)
        for j in range(size):
            if grid[i][j]!=0:
                possibility = [a for a in possibility if a[j]==grid[i][j]]
            else:
                possibility = [a for a in possibility if a[j] in candidates[i][j]]
        for j in range(size):
            if grid[i][j]!=0:
                continue
            values_at_j = {p[j] for p in possibility}
            for n in range(1,size+1):
                if (n in candidates[i][j]) and (n not in values_at_j):#只需要统计都不出现，因为“只出现”会淘汰其他候选，从而通过唯一候选出数
                    effect+=1
                    candidates[i][j].remove(n)

    #列高楼
    for i in range(size):
        task=col_task[i]
        possibility = biglist.get(task, [])
        if not possibility:
            continue # 说明是(0,0)
        for j in range(size):
            if grid[j][i]!=0:
                possibility = [a for a in possibility if a[j]==grid[j][i]]
            else:
                possibility = [a for a in possibility if a[j] in candidates[j][i]]
        for j in range(size):
            if grid[j][i]!=0:
                continue
            values_at_j = {p[j] for p in possibility}
            for n in range(1,size+1):
                if (n in candidates[j][i]) and (n not in values_at_j):#只需要统计都不出现，因为“只出现”会淘汰其他候选，从而通过唯一候选出数
                    effect+=1
                    candidates[j][i].remove(n)
    print(effect)
show_skyscrapers(size,row_task,col_task,grid)