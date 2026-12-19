import latin_mode
from latin_mode import Square,Grid
from itertools import product
from itertools import combinations
import tkinter as tk
import colorsys
import math
from playwright.sync_api import sync_playwright

def fetch_sandwich_sudoku(url="https://www.puzzle-jigsaw-sudoku.com/"):
    """
    新版三明治数独无头抓取器（适配 pz-board SVG 引擎）
    返回 (size, grid, regions, row_task, col_task)
    """
    print(f"正在后台抓取三明治数独: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-text-given text")

        data = page.evaluate("""() => {
            let paperEl = document.querySelector('.pz-l-paper');
            let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

            function getPathStrings(selector) {
                let res = [];
                document.querySelectorAll(selector).forEach(el => {
                    if (el.tagName.toLowerCase() === 'path') {
                        res.push(el.getAttribute('d') || '');
                    } else {
                        el.querySelectorAll('path').forEach(p => res.push(p.getAttribute('d') || ''));
                    }
                });
                return res;
            }

            let regEdge = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*([hvHV])\\s*([\\d.-]+)/g;
            let segments = [];
            let minLen = Infinity;
            getPathStrings('.pz-l-edge-given .pz-s-region').forEach(d => {
                let m;
                while ((m = regEdge.exec(d)) !== null) {
                    let x = parseFloat(m[1]), y = parseFloat(m[2]), cmd = m[3].toLowerCase(), len = parseFloat(m[4]);
                    segments.push({ x, y, cmd, len });
                    if (Math.abs(len) > 5 && Math.abs(len) < minLen) minLen = Math.abs(len);
                }
            });

            let step = minLen;
            if (!isFinite(step) || step <= 0) {
                let xs = Array.from(new Set(textEls.map(t => Math.round(parseFloat(t.getAttribute('x')) * 10) / 10))).sort((a, b) => a - b);
                for (let i = 1; i < xs.length; i++) {
                    if (xs[i] - xs[i - 1] > 15 && xs[i] - xs[i - 1] < step) step = xs[i] - xs[i - 1];
                }
            }

            let bbox = paperEl.getBBox();
            let size = Math.round(bbox.width / step);
            let originX = bbox.x + (bbox.width - size * step) / 2;
            let originY = bbox.y + (bbox.height - size * step) / 2;

            let regions = Array.from({length: size}, () => Array(size).fill(-1));
            if (!segments.length) {
                let box = Math.round(Math.sqrt(size));
                for (let r = 0; r < size; r++) {
                    for (let c = 0; c < size; c++) regions[r][c] = Math.floor(r / box) * box + Math.floor(c / box);
                }
            } else {
                let hWall = Array.from({length: size + 1}, () => Array(size).fill(false));
                let vWall = Array.from({length: size}, () => Array(size + 1).fill(false));
                segments.forEach(({ x, y, cmd, len }) => {
                    let c0 = Math.round((x - originX) / step), r0 = Math.round((y - originY) / step);
                    let cnt = Math.round(Math.abs(len) / step), dir = len >= 0 ? 1 : -1;
                    if (cmd === 'h') {
                        for (let k = 0; k < cnt; k++) {
                            let cc = dir > 0 ? c0 + k : c0 - 1 - k;
                            if (r0 >= 0 && r0 <= size && cc >= 0 && cc < size) hWall[r0][cc] = true;
                        }
                    } else if (cmd === 'v') {
                        for (let k = 0; k < cnt; k++) {
                            let rr = dir > 0 ? r0 + k : r0 - 1 - k;
                            if (rr >= 0 && rr < size && c0 >= 0 && c0 <= size) vWall[rr][c0] = true;
                        }
                    }
                });
                let regionId = 0;
                for (let r = 0; r < size; r++) {
                    for (let c = 0; c < size; c++) {
                        if (regions[r][c] !== -1) continue;
                        let queue = [[r, c]];
                        regions[r][c] = regionId;
                        while (queue.length > 0) {
                            let [cr, cc] = queue.shift();
                            if (cr + 1 < size && regions[cr + 1][cc] === -1 && !hWall[cr + 1][cc]) {
                                regions[cr + 1][cc] = regionId; queue.push([cr + 1, cc]);
                            }
                            if (cr - 1 >= 0 && regions[cr - 1][cc] === -1 && !hWall[cr][cc]) {
                                regions[cr - 1][cc] = regionId; queue.push([cr - 1, cc]);
                            }
                            if (cc + 1 < size && regions[cr][cc + 1] === -1 && !vWall[cr][cc + 1]) {
                                regions[cr][cc + 1] = regionId; queue.push([cr, cc + 1]);
                            }
                            if (cc - 1 >= 0 && regions[cr][cc - 1] === -1 && !vWall[cr][cc]) {
                                regions[cr][cc - 1] = regionId; queue.push([cr, cc - 1]);
                            }
                        }
                        regionId++;
                    }
                }
            }

            let grid = Array.from({length: size}, () => Array(size).fill(0));
            let row_task = Array(size).fill(null);
            let col_task = Array(size).fill(null);
            let maxX = originX + size * step, maxY = originY + size * step;

            textEls.forEach(t => {
                let txt = t.textContent.trim();
                let num = /^\\d+$/.test(txt) ? parseInt(txt, 10) : (/^[A-Za-z]$/.test(txt) ? txt.toUpperCase().charCodeAt(0) - 55 : NaN);
                if (isNaN(num)) return;

                let x = parseFloat(t.getAttribute('x')), y = parseFloat(t.getAttribute('y'));
                if (x >= originX && x <= maxX && y >= originY && y <= maxY) {
                    let c = Math.floor((x - originX) / step), r = Math.floor((y - originY) / step);
                    if (r >= 0 && r < size && c >= 0 && c < size) grid[r][c] = num;
                } else if (x > maxX || x < originX) {
                    let r = Math.floor((y - originY) / step);
                    if (r >= 0 && r < size) row_task[r] = num;
                } else if (y > maxY || y < originY) {
                    let c = Math.floor((x - originX) / step);
                    if (c >= 0 && c < size) col_task[c] = num;
                }
            });

            return { size, grid, regions, row_task, col_task };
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

#求解器解不出的每日！
size = 9
grid = [[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,8,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,9,0],[0,0,0,0,0,0,0,0,0],[0,8,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,1,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0]]
regions = [[0,1,1,1,1,1,2,2,2],[0,0,1,1,3,1,2,4,2],[0,0,1,3,3,4,4,4,2],[0,0,3,3,3,4,2,2,2],[0,0,3,3,3,4,4,4,4],[5,5,6,6,6,6,6,6,6],[5,7,7,7,6,6,8,8,8],[5,7,7,7,7,7,7,8,8],[5,5,5,5,5,8,8,8,8]]
row_task = [12,14,6,23,30,0,2,18,0]
col_task = [9,30,18,9,14,29,21,0,14]

size,grid,regions,row_task,col_task=fetch_sandwich_sudoku(url="https://www.puzzle-jigsaw-sudoku.com/?size=12")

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