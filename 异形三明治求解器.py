import latin_mode
from latin_mode import Square,Grid
from itertools import product
from itertools import combinations
import tkinter as tk
import colorsys
import math
from playwright.sync_api import sync_playwright

def fetch_sandwich_sudoku(url="https://cn.puzzle-jigsaw-sudoku.com/?size=12"):
    """
    后台静默抓取（异形）三明治数独，返回 (size, grid, regions, row_task, col_task)
    - size: 棋盘尺寸 (9)
    - grid: 9x9 矩阵 (0: 空格, 1~size: 初始数字)
    - regions: 9x9 区域编号矩阵
    - row_task: 行三明治和列表 (int 或 None，注意 0 是有效和)
    - col_task: 列三明治和列表 (int 或 None)
    """
    print(f"正在后台抓取三明治数独: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        page.wait_for_selector(".sandwichTask")

        data = page.evaluate("""() => {
            let container = document.querySelector('#game') || document.body;
            let cells = Array.from(container.querySelectorAll('.sudoku-cell-back .cell.selectable'));
            if (!cells.length) cells = Array.from(container.querySelectorAll('.cell.selectable'));

            let items = cells.map(el => {
                let rect = el.getBoundingClientRect();
                return { el: el, cx: rect.left + rect.width / 2, cy: rect.top + rect.height / 2 };
            });

            function cluster(values) {
                values.sort((a, b) => a - b);
                let res = [];
                values.forEach(v => {
                    if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
                });
                return res.sort((a, b) => a - b);
            }

            let uniqueY = cluster(items.map(it => it.cy));
            let uniqueX = cluster(items.map(it => it.cx));
            let size = uniqueY.length;

            let maxCellX = uniqueX[size - 1] + 5, minCellX = uniqueX[0] - 5;
            let maxCellY = uniqueY[size - 1] + 5, minCellY = uniqueY[0] - 5;

            function getIndex(val, arr) {
                let bestIdx = 0, minDiff = 999999;
                for (let i = 0; i < arr.length; i++) {
                    let diff = Math.abs(val - arr[i]);
                    if (diff < minDiff) { minDiff = diff; bestIdx = i; }
                }
                return bestIdx;
            }

            let gridElements = Array.from({length: size}, () => Array(size).fill(null));
            let grid = Array.from({length: size}, () => Array(size).fill(0));

            function parseNum(txt) {
                txt = txt.trim();
                if (!txt) return 0;
                if (/^\\d+$/.test(txt)) return parseInt(txt, 10);
                if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55;
                return 0;
            }

            items.forEach(({el, cx, cy}) => {
                let r = getIndex(cy, uniqueY);
                let c = getIndex(cx, uniqueX);
                gridElements[r][c] = el;
                if (el.classList.contains('task')) {
                    let numEl = el.querySelector('.number') || el;
                    grid[r][c] = parseNum(numEl.innerText);
                }
            });

            let hasBorders = cells.some(c =>
                c.classList.contains('bt') || c.classList.contains('bb') ||
                c.classList.contains('bl') || c.classList.contains('br')
            );

            let regions = Array.from({length: size}, () => Array(size).fill(-1));
            if (!hasBorders) {
                let box = Math.round(Math.sqrt(size));
                for (let r = 0; r < size; r++) {
                    for (let c = 0; c < size; c++) {
                        regions[r][c] = Math.floor(r / box) * box + Math.floor(c / box);
                    }
                }
            } else {
                let regionId = 0;
                for (let r = 0; r < size; r++) {
                    for (let c = 0; c < size; c++) {
                        if (regions[r][c] !== -1) continue;
                        let queue = [[r, c]];
                        regions[r][c] = regionId;
                        while (queue.length > 0) {
                            let [cr, cc] = queue.shift();
                            let curr = gridElements[cr][cc];
                            if (cr + 1 < size && regions[cr + 1][cc] === -1) {
                                let next = gridElements[cr + 1][cc];
                                if (!curr.classList.contains('bb') && !next.classList.contains('bt')) {
                                    regions[cr + 1][cc] = regionId; queue.push([cr + 1, cc]);
                                }
                            }
                            if (cr - 1 >= 0 && regions[cr - 1][cc] === -1) {
                                let next = gridElements[cr - 1][cc];
                                if (!curr.classList.contains('bt') && !next.classList.contains('bb')) {
                                    regions[cr - 1][cc] = regionId; queue.push([cr - 1, cc]);
                                }
                            }
                            if (cc + 1 < size && regions[cr][cc + 1] === -1) {
                                let next = gridElements[cr][cc + 1];
                                if (!curr.classList.contains('br') && !next.classList.contains('bl')) {
                                    regions[cr][cc + 1] = regionId; queue.push([cr, cc + 1]);
                                }
                            }
                            if (cc - 1 >= 0 && regions[cr][cc - 1] === -1) {
                                let next = gridElements[cr][cc - 1];
                                if (!curr.classList.contains('bl') && !next.classList.contains('br')) {
                                    regions[cr][cc - 1] = regionId; queue.push([cr, cc - 1]);
                                }
                            }
                        }
                        regionId++;
                    }
                }
            }

            let row_task = Array(size).fill(null);
            let col_task = Array(size).fill(null);

            Array.from(container.querySelectorAll('.sandwichTask')).forEach(el => {
                let txt = el.innerText.trim();
                if (!/^\\d+$/.test(txt)) return;
                let num = parseInt(txt, 10);
                let rect = el.getBoundingClientRect();
                let cx = rect.left + rect.width / 2;
                let cy = rect.top + rect.height / 2;
                if (cx > maxCellX || cx < minCellX) {
                    row_task[getIndex(cy, uniqueY)] = num;
                } else if (cy > maxCellY || cy < minCellY) {
                    col_task[getIndex(cx, uniqueX)] = num;
                }
            });

            return { size: size, grid: grid, regions: regions, row_task: row_task, col_task: col_task };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']}")
        return data["size"], data["grid"], data["regions"], data["row_task"], data["col_task"]

def show_sandwich_sudoku(size, grid, regions, row_task, col_task):
    """
    异形三明治数独可视化看板 (适配 latin_mode.Square)
    - 左侧主体：异形粗黑边界 + 柔和分区底色 + 数字/迷你候选数草稿
    - 右侧与底部：自动渲染三明治夹心目标和 (支持 0，自动跳过 None)
    """
    root = tk.Tk()
    root.title(f"Sandwich Sudoku ({size}x{size}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(44, min(68, 700 // size))
    margin_tl = 36
    margin_rb = max(60, cell_size + 16)
    board_px = size * cell_size

    total_w = margin_tl + board_px + margin_rb
    total_h = margin_tl + board_px + margin_rb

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

    # 白色画板底衬（托住外围三明治数字）
    canvas.create_rectangle(margin_tl - 14, margin_tl - 14,
                            margin_tl + board_px + margin_rb - 12,
                            margin_tl + board_px + margin_rb - 12,
                            fill="#FAFAFA", outline="#CCCCCC", width=1)

    def region_color(reg_id):
        h = (reg_id * 0.618033988749895) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.14, 0.99)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

    font_main = ("Arial", max(14, int(cell_size * 0.42)), "bold")
    font_task = ("Arial", max(12, int(cell_size * 0.34)), "bold")
    sub_cols = math.ceil(math.sqrt(size))
    font_cand = ("Arial", max(7, int(cell_size * 0.18)))

    # 1. 绘制格子、数字与迷你候选数
    for r in range(size):
        for c in range(size):
            x1 = margin_tl + c * cell_size
            y1 = margin_tl + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            cell = grid[r][c]
            val = cell if isinstance(cell, int) else cell.value
            cands = [val] if isinstance(cell, int) else cell.candidates

            bg = "#FFCDD2" if len(cands) == 0 else region_color(regions[r][c])
            canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline="#CCCCCC", width=1)

            if val != 0:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                   text=str(val), font=font_main, fill="#111111")
            elif len(cands) == 1:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                   text=str(cands[0]), font=font_main, fill="#1565C0")
            elif len(cands) > 1:
                step = cell_size / sub_cols
                for cand in cands:
                    sr, sc = divmod(cand - 1, sub_cols)
                    cx = x1 + (sc + 0.5) * step
                    cy = y1 + (sr + 0.5) * step
                    canvas.create_text(cx, cy, text=str(cand), font=font_cand, fill="#555555")

    # 2. 绘制异形粗黑区域边界
    for r in range(size):
        for c in range(size):
            x1 = margin_tl + c * cell_size
            y1 = margin_tl + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size
            reg = regions[r][c]

            if r == 0 or regions[r - 1][c] != reg:
                canvas.create_line(x1, y1, x2, y1, fill="#000000", width=3)
            if r == size - 1 or regions[r + 1][c] != reg:
                canvas.create_line(x1, y2, x2, y2, fill="#000000", width=3)
            if c == 0 or regions[r][c - 1] != reg:
                canvas.create_line(x1, y1, x1, y2, fill="#000000", width=3)
            if c == size - 1 or regions[r][c + 1] != reg:
                canvas.create_line(x2, y1, x2, y2, fill="#000000", width=3)

    # 3. 绘制右侧行三明治和 (row_task) & 底部列三明治和 (col_task)
    for r in range(size):
        if row_task[r] is not None:
            tx = margin_tl + board_px + cell_size * 0.45
            ty = margin_tl + (r + 0.5) * cell_size
            canvas.create_text(tx, ty, text=str(row_task[r]), font=font_task, fill="#111111")

    for c in range(size):
        if col_task[c] is not None:
            tx = margin_tl + (c + 0.5) * cell_size
            ty = margin_tl + board_px + cell_size * 0.45
            canvas.create_text(tx, ty, text=str(col_task[c]), font=font_task, fill="#111111")

    root.mainloop()

def digui(unknown:list[Square],zong:set[int],poss: list[set],number:int,index:int):
    cans=set(unknown[index].candidates) & zong
    if index==len(unknown)-1:
        if number not in cans:
            return False
        poss[index].add(number)
        return True
    else:
        if cans==set():
            return False
        thiscan=False
        for can in cans:
            zong1=zong.copy()
            zong1.remove(can)
            iscan=digui(unknown,zong1,poss,number-can,index+1)
            if iscan:
                poss[index].add(can)
                thiscan=True
        return thiscan

def digui_123(unknown:list[Square],zong:set[int],poss: list[set],number:int,index:int):
    cans=(set(unknown[index].candidates) & zong)-{1,9}
    if index==len(unknown)-1:
        if number not in cans:
            return False
        return True
    else:
        if cans==set():
            return False
        thiscan=False
        for can in cans:
            zong1=zong.copy()
            zong1.remove(can)
            iscan=digui_123(unknown,zong1,poss,number-can,index+1)
            if iscan:
                thiscan=True
        return thiscan

#每日1
size = 9
grid = [[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,1,0,0],[0,0,0,0,0,0,0,1,0],[0,0,0,0,0,0,0,0,0],[0,8,0,0,0,0,0,0,0],[0,0,3,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0]]
regions = [[0,0,1,1,1,2,2,2,2],[0,1,1,1,3,2,4,2,2],[0,1,3,3,3,4,4,2,2],[0,1,1,3,3,4,4,5,5],[0,0,0,3,4,4,5,5,5],[6,6,0,3,3,4,4,5,5],[6,7,7,7,7,7,8,8,5],[6,7,6,7,7,8,8,8,5],[6,6,6,6,7,8,8,8,8]]
row_task = [5,0,5,0,0,3,25,15,4]
col_task = [6,13,35,15,35,8,14,8,7]

#每日2
size = 9
grid = [[7,0,0,0,0,0,0,0,0],[0,0,0,8,0,0,0,2,0],[8,0,0,2,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,1,0,0,3],[0,8,0,0,0,5,0,0,0],[0,0,0,0,0,0,0,0,4]]
regions = [[0,1,1,1,1,1,1,2,2],[0,1,3,1,3,1,2,2,2],[0,4,3,3,3,3,3,2,2],[0,4,4,3,3,5,6,2,2],[0,4,4,5,5,5,6,6,6],[0,4,4,5,5,5,6,6,6],[0,4,7,5,8,5,6,6,8],[0,4,7,7,8,8,8,8,8],[0,7,7,7,7,7,7,8,8]]
row_task = [17,29,6,22,6,20,15,11,7]
col_task = [0,22,14,8,20,5,0,27,13]

size,grid,regions,row_task,col_task=fetch_sandwich_sudoku(url="https://cn.puzzle-jigsaw-sudoku.com/?size=12")

grid=Grid([[Square(size,(r,c),grid[r][c])for c in range(size)] for r in range(size)])

#groups里填这个独有的，万能模板会自动填行列
groups=[] 
for i in range(size):
    temp=[]
    for r,c in product(range(size),range(size)):
        if regions[r][c]==i:
            temp.append((r,c))
    groups.append(temp)
latin_mode.fill_rc(size,groups)

@latin_mode.auto_loop
def solve_sandwich_sudoku(size, groups, grid:Grid, row_task:list[int], col_task:list[int]):

    latin_mode.naked_double(size,groups,grid)
    latin_mode.hidden_double(size,groups,grid)
    latin_mode.cheat(size,groups,grid)
    for r in range(size):
        task=row_task[r]
        #检查到哪一个阶段了：1和9是否已经存在
        state=[-1,-1]
        for i in range(size):
            if grid[r][i].value==1:
                state[0]=i
            if grid[r][i].value==9:
                state[1]=i
        if -1 in state:#一阶段
            everycan=[[False,False] for _ in range(size)]
            for i in range(size-1):
                for j in range(i+1,size):
                    able=[1 in grid[r][i].candidates,9 in grid[r][i].candidates,1 in grid[r][j].candidates,9 in grid[r][j].candidates]
                    if able[3]+able[0]==2 or able[1]+able[2]==2:
                        if i+1==j:
                            if task==0:
                                if able[3]+able[0]==2:
                                    everycan[i][0]=True
                                    everycan[j][1]=True
                                if able[1]+able[2]==2:
                                    everycan[i][1]=True
                                    everycan[j][0]=True
                                
                        else:
                            check=grid[r][i+1:j]
                            hahahaha=digui_123(check,set(range(1,size+1)),[set()],task,0)
                            if hahahaha:
                                if able[3]+able[0]==2:
                                    everycan[i][0]=True
                                    everycan[j][1]=True
                                if able[1]+able[2]==2:
                                    everycan[i][1]=True
                                    everycan[j][0]=True
            for i in range(size):
                if not everycan[i][0]:
                    grid[r][i].candidates=[x for x in grid[r][i].candidates if x!=1]
                if not everycan[i][1]:
                    grid[r][i].candidates=[x for x in grid[r][i].candidates if x!=9]
        else:#二阶段
            if task==0:
                continue
            number=task
            numbers:list[Square]=[]
            zong=set(range(1,size+1))
            Range=range(state[0]+1,state[1]) if state[0]<state[1] else range(state[1]+1,state[0])
            for location in Range:
                numbers.append(grid[r][location])
            if len(numbers)>0:
                poss=[set() for _ in range(len(numbers))]
                normal=digui(numbers,zong,poss,number,0)
                if not normal:
                    raise ZeroDivisionError(f'{numbers}没有可能，见{poss}')
                for index,S in enumerate(numbers):
                    if poss[index]!=set(S.candidates):
                        S.candidates=sorted(list(poss[index]))
            

    for c in range(size):
        task=col_task[c]
        #检查到哪一个阶段了：1和9是否已经存在
        state=[-1,-1]
        for i in range(size):
            if grid[i][c].value==1:
                state[0]=i
            if grid[i][c].value==9:
                state[1]=i
        if -1 in state:#一阶段
            everycan=[[False,False] for _ in range(size)]
            for i in range(size-1):
                for j in range(i+1,size):
                    able=[1 in grid[i][c].candidates,9 in grid[i][c].candidates,1 in grid[j][c].candidates,9 in grid[j][c].candidates]
                    if able[3]+able[0]==2 or able[1]+able[2]==2:
                        if i+1==j:
                            if task==0:
                                if able[3]+able[0]==2:
                                    everycan[i][0]=True
                                    everycan[j][1]=True
                                if able[1]+able[2]==2:
                                    everycan[i][1]=True
                                    everycan[j][0]=True
                                
                        else:
                            check=[grid[x][c] for x in range(i+1,j)]
                            hahahaha=digui_123(check,set(range(1,size+1)),[set()],task,0)
                            if hahahaha:
                                if able[3]+able[0]==2:
                                    everycan[i][0]=True
                                    everycan[j][1]=True
                                if able[1]+able[2]==2:
                                    everycan[i][1]=True
                                    everycan[j][0]=True
            for i in range(size):
                if not everycan[i][0]:
                    grid[i][c].candidates=[x for x in grid[i][c].candidates if x!=1]
                if not everycan[i][1]:
                    grid[i][c].candidates=[x for x in grid[i][c].candidates if x!=9]
        else:
            if task==0:
                continue
            number=task
            numbers:list[Square]=[]
            zong=set(range(1,size+1))
            Range=range(state[0]+1,state[1]) if state[0]<state[1] else range(state[1]+1,state[0])
            for location in Range:
                numbers.append(grid[location][c])
            if len(numbers)>0:
                poss=[set() for _ in range(len(numbers))]
                normal=digui(numbers,zong,poss,number,0)
                if not normal:
                    raise ZeroDivisionError(f'{numbers}没有可能，见{poss}')
                for index,S in enumerate(numbers):
                    if poss[index]!=set(S.candidates):
                        S.candidates=sorted(list(poss[index]))

solve_sandwich_sudoku(size, groups, grid, row_task, col_task)
show_sandwich_sudoku(size, grid, regions, row_task, col_task)