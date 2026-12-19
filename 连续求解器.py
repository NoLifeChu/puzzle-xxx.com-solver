import latin_mode
from latin_mode import Square,Grid
from itertools import product
from itertools import combinations
import tkinter as tk
import math
from playwright.sync_api import sync_playwright

def fetch_renzoku(url="https://www.puzzle-renzoku.com/"):
    """
    新版连续数独无头抓取器（适配 pz-board SVG 引擎）
    返回 (size, grid, dots)
    """
    print(f"正在后台抓取连续数独: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-grid path")

        data = page.evaluate("""() => {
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

            let rawX = [], rawY = [];
            let regCell = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*h\\s*([\\d.-]+)\\s*v\\s*([\\d.-]+)/g;
            getPathStrings('.pz-l-grid').forEach(d => {
                let m;
                while ((m = regCell.exec(d)) !== null) {
                    let x = parseFloat(m[1]), y = parseFloat(m[2]), w = parseFloat(m[3]), h = parseFloat(m[4]);
                    if (w > 15) rawX.push(x + w / 2);
                    if (h > 15) rawY.push(y + h / 2);
                }
            });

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

            function getNearest(val, arr) {
                let bestIdx = 0, minDiff = 999999;
                for (let i = 0; i < arr.length; i++) {
                    let diff = Math.abs(val - arr[i]);
                    if (diff < minDiff) { minDiff = diff; bestIdx = i; }
                }
                return bestIdx;
            }

            function getMidNearest(val, arr) {
                let bestIdx = 0, minDiff = 999999;
                for (let i = 0; i < arr.length - 1; i++) {
                    let mid = (arr[i] + arr[i + 1]) / 2;
                    let diff = Math.abs(val - mid);
                    if (diff < minDiff) { minDiff = diff; bestIdx = i; }
                }
                return bestIdx;
            }

            let grid = Array.from({length: size}, () => Array(size).fill(0));
            function parseNum(txt) {
                txt = txt.trim();
                if (/^\\d+$/.test(txt)) return parseInt(txt, 10);
                if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55;
                return 0;
            }

            textEls.forEach(t => {
                let num = parseNum(t.textContent);
                if (!num) return;
                let x = parseFloat(t.getAttribute('x')), y = parseFloat(t.getAttribute('y'));
                grid[getNearest(y, rowCenters)][getNearest(x, colCenters)] = num;
            });

            let dots = [];
            let regDot = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*a\\s*([\\d.-]+)/g;
            getPathStrings('.pz-l-glyph-given .pz-s-dot').forEach(d => {
                let m;
                while ((m = regDot.exec(d)) !== null) {
                    let cx = parseFloat(m[1]) + parseFloat(m[3]);
                    let cy = parseFloat(m[2]);
                    let minDx = Math.min(...colCenters.map(v => Math.abs(cx - v)));
                    let minDy = Math.min(...rowCenters.map(v => Math.abs(cy - v)));

                    if (minDx > minDy) {
                        let r = getNearest(cy, rowCenters), c = getMidNearest(cx, colCenters);
                        dots.push([[r, c], [r, c + 1]]);
                    } else {
                        let r = getMidNearest(cy, rowCenters), c = getNearest(cx, colCenters);
                        dots.push([[r, c], [r + 1, c]]);
                    }
                }
            });

            return { size, grid, dots };
        }""")

        browser.close()
        dots = [(tuple(a), tuple(b)) for a, b in data["dots"]]
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']} | 共 {len(dots)} 个连续圆点")
        return data["size"], data["grid"], dots

def show_renzoku(size, grid, dots):
    """
    连续数独 (Renzoku) 可视化看板 (适配 latin_mode.Square)
    - 单元格带间隙，精确在相邻格间隙中央渲染连续黑圆点
    """
    root = tk.Tk()
    root.title(f"Renzoku ({size}x{size}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(42, min(64, 680 // size))
    gap = max(10, cell_size // 5)
    step = cell_size + gap
    margin = 36

    board_px = size * cell_size + (size - 1) * gap
    total_w = margin * 2 + board_px
    total_h = margin * 2 + board_px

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
    canvas.create_rectangle(margin - 12, margin - 12, margin + board_px + 12, margin + board_px + 12,
                            fill="#FAFAFA", outline="#CCCCCC", width=1)

    font_main = ("Arial", max(14, int(cell_size * 0.42)), "bold")
    sub_cols = math.ceil(math.sqrt(size))
    font_cand = ("Arial", max(7, int(cell_size * 0.18)))

    # 1. 绘制带间隙的格子与数字/候选数
    for r in range(size):
        for c in range(size):
            x1 = margin + c * step
            y1 = margin + r * step
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            cell = grid[r][c]
            val = cell if isinstance(cell, int) else cell.value
            cands = [val] if isinstance(cell, int) else cell.candidates

            bg = "#FFCDD2" if len(cands) == 0 else "#FFFFFF"
            canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline="#222222", width=1.5)

            if val != 0:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                   text=str(val), font=font_main, fill="#111111")
            elif len(cands) == 1:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                   text=str(cands[0]), font=font_main, fill="#1565C0")
            elif len(cands) > 1:
                c_step = cell_size / sub_cols
                for cand in cands:
                    sr, sc = divmod(cand - 1, sub_cols)
                    cx = x1 + (sc + 0.5) * c_step
                    cy = y1 + (sr + 0.5) * c_step
                    canvas.create_text(cx, cy, text=str(cand), font=font_cand, fill="#555555")

    # 2. 在相邻格间隙正中绘制连续实心黑圆点
    dot_r = max(3.5, gap * 0.34)
    for (r1, c1), (r2, c2) in dots:
        cx1 = margin + c1 * step + cell_size / 2
        cy1 = margin + r1 * step + cell_size / 2
        cx2 = margin + c2 * step + cell_size / 2
        cy2 = margin + r2 * step + cell_size / 2
        mx, my = (cx1 + cx2) / 2, (cy1 + cy2) / 2
        canvas.create_oval(mx - dot_r, my - dot_r, mx + dot_r, my + dot_r,
                           fill="#111111", outline="")

    root.mainloop()

def ne(S1:Square,S2:Square,isne:bool,rc:int):
    if S1.value!=0 and S2.value!=0:
        S1.n[rc]=None
        return
    alive=[set(),set()]
    for can1 in S1.candidates:
        for can2 in S2.candidates:
            if can1!=can2 and ((abs(can1-can2)==1) == isne):
                alive[0].add(can1)
                alive[1].add(can2)
    S1.candidates=sorted(list(alive[0]))
    S2.candidates=sorted(list(alive[1]))

#每日1
size = 11
grid = [[6,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,7,5,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0],[0,0,1,8,4,11,0,0,0,0,0],[0,0,9,0,0,0,0,0,0,0,0],[0,0,2,9,1,0,0,0,0,0,0],[0,0,0,3,0,7,0,0,0,0,0],[0,0,8,11,0,1,0,3,0,0,0]]
dots = [((0, 5), (1, 5)), ((0, 7), (0, 8)), ((0, 10), (1, 10)), ((1, 0), (1, 1)), ((1, 1), (1, 2)), ((1, 3), (1, 4)), ((1, 3), (2, 3)), ((1, 7), (1, 8)), ((1, 9), (1, 10)), ((2, 4), (2, 5)), ((2, 7), (3, 7)), ((3, 1), (4, 1)), ((3, 4), (4, 4)), ((4, 2), (4, 3)), ((4, 4), (4, 5)), ((4, 5), (5, 5)), ((4, 9), (4, 10)), ((5, 4), (6, 4)), ((5, 5), (5, 6)), ((5, 7), (6, 7)), ((6, 0), (6, 1)), ((6, 4), (7, 4)), ((6, 7), (6, 8)), ((6, 8), (7, 8)), ((6, 10), (7, 10)), ((7, 1), (8, 1)), ((7, 3), (7, 4)), ((7, 4), (7, 5)), ((8, 0), (9, 0)), ((8, 8), (8, 9)), ((8, 9), (8, 10)), ((8, 9), (9, 9)), ((8, 10), (9, 10)), ((9, 0), (9, 1)), ((9, 1), (10, 1)), ((9, 7), (10, 7)), ((9, 8), (10, 8)), ((9, 9), (9, 10)), ((10, 6), (10, 7)), ((10, 9), (10, 10))]

#每日2
size = 11
grid = [[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,10,0,0,0,0,0,0],[0,0,0,11,2,0,0,0,9,0,4],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,2,0,0,0,0,0],[0,0,0,0,5,0,0,0,0,11,3],[0,0,0,0,0,0,0,0,8,0,6],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,4,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,2]]
dots = [((0, 4), (1, 4)), ((0, 9), (0, 10)), ((1, 0), (2, 0)), ((1, 1), (2, 1)), ((1, 5), (1, 6)), ((1, 5), (2, 5)), ((1, 10), (2, 10)), ((2, 6), (2, 7)), ((3, 0), (4, 0)), ((3, 3), (3, 4)), ((3, 3), (4, 3)), ((3, 5), (3, 6)), ((3, 6), (4, 6)), ((4, 2), (4, 3)), ((4, 9), (4, 10)), ((5, 0), (5, 1)), ((5, 1), (6, 1)), ((5, 7), (5, 8)), ((5, 8), (6, 8)), ((5, 9), (5, 10)), ((6, 0), (7, 0)), ((6, 2), (7, 2)), ((6, 3), (7, 3)), ((6, 4), (6, 5)), ((6, 7), (6, 8)), ((6, 7), (7, 7)), ((7, 1), (7, 2)), ((7, 4), (7, 5)), ((7, 4), (8, 4)), ((7, 6), (7, 7)), ((7, 9), (7, 10)), ((8, 0), (8, 1)), ((8, 1), (9, 1)), ((8, 2), (9, 2)), ((8, 3), (9, 3)), ((8, 5), (8, 6)), ((8, 7), (8, 8)), ((8, 8), (9, 8)), ((8, 9), (8, 10)), ((9, 8), (9, 9)), ((10, 1), (10, 2)), ((10, 5), (10, 6)), ((10, 9), (10, 10))]

#每周
size = 13
grid = [[0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0],[0,10,0,0,12,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0],[0,11,0,13,4,6,0,5,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0],[4,0,0,7,11,0,0,0,0,0,0,0,0],[9,2,12,0,1,13,0,10,0,0,0,0,4],[1,8,0,10,13,5,0,4,0,0,0,0,2],[0,0,0,4,10,12,0,1,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,3]]
dots = [((0, 1), (1, 1)), ((0, 3), (1, 3)), ((0, 4), (0, 5)), ((0, 5), (1, 5)), ((0, 6), (1, 6)), ((0, 9), (0, 10)), ((0, 9), (1, 9)), ((0, 11), (1, 11)), ((1, 0), (1, 1)), ((1, 0), (2, 0)), ((1, 3), (1, 4)), ((1, 6), (1, 7)), ((1, 6), (2, 6)), ((1, 8), (1, 9)), ((2, 0), (2, 1)), ((2, 2), (3, 2)), ((2, 5), (2, 6)), ((2, 5), (3, 5)), ((2, 7), (3, 7)), ((2, 9), (2, 10)), ((3, 0), (3, 1)), ((3, 1), (4, 1)), ((3, 7), (3, 8)), ((3, 10), (4, 10)), ((3, 11), (3, 12)), ((3, 11), (4, 11)), ((4, 7), (4, 8)), ((4, 8), (5, 8)), ((4, 9), (4, 10)), ((5, 4), (6, 4)), ((5, 5), (5, 6)), ((5, 8), (6, 8)), ((6, 1), (6, 2)), ((6, 11), (6, 12)), ((6, 12), (7, 12)), ((7, 2), (7, 3)), ((7, 2), (8, 2)), ((7, 3), (7, 4)), ((7, 5), (8, 5)), ((7, 7), (7, 8)), ((7, 8), (8, 8)), ((8, 0), (8, 1)), ((8, 1), (9, 1)), ((8, 5), (8, 6)), ((8, 7), (9, 7)), ((8, 9), (9, 9)), ((9, 6), (9, 7)), ((10, 6), (11, 6)), ((10, 8), (11, 8)), ((11, 8), (11, 9)), ((11, 10), (11, 11)), ((11, 11), (12, 11)), ((12, 1), (12, 2)), ((12, 3), (12, 4))]

#每月
size = 15
grid = [[0,0,8,15,3,0,0,4,10,0,5,14,7,0,0],[0,8,0,0,0,0,0,12,14,0,0,5,0,13,9],[0,0,10,0,0,0,0,0,0,0,0,0,0,0,11],[0,0,0,5,0,0,0,0,0,0,0,0,0,9,0],[0,0,0,8,0,0,0,0,0,14,0,0,0,7,13],[0,15,0,14,0,0,4,11,5,1,0,0,0,10,0],[0,0,0,11,0,0,12,0,0,5,0,3,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,11,0,0,0,0,0,0,0,0],[0,0,4,0,0,0,0,0,8,15,0,0,0,0,12],[0,0,0,12,0,0,0,0,15,7,0,11,0,0,2],[0,0,13,0,0,0,0,0,9,0,0,2,0,0,0],[0,0,0,7,0,0,0,0,0,0,0,10,0,1,4],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]]
dots = [((0, 0), (1, 0)), ((0, 4), (1, 4)), ((0, 8), (0, 9)), ((0, 13), (0, 14)), ((1, 13), (2, 13)), ((2, 3), (2, 4)), ((2, 10), (3, 10)), ((2, 12), (2, 13)), ((2, 14), (3, 14)), ((3, 0), (4, 0)), ((3, 1), (4, 1)), ((3, 5), (3, 6)), ((3, 6), (4, 6)), ((3, 9), (3, 10)), ((3, 13), (3, 14)), ((4, 1), (4, 2)), ((4, 2), (5, 2)), ((4, 3), (4, 4)), ((4, 12), (5, 12)), ((5, 4), (6, 4)), ((5, 9), (5, 10)), ((6, 0), (6, 1)), ((6, 5), (7, 5)), ((6, 7), (6, 8)), ((6, 7), (7, 7)), ((6, 8), (7, 8)), ((6, 11), (6, 12)), ((6, 14), (7, 14)), ((7, 0), (7, 1)), ((7, 2), (7, 3)), ((7, 6), (7, 7)), ((7, 7), (7, 8)), ((7, 9), (7, 10)), ((7, 12), (7, 13)), ((8, 0), (8, 1)), ((8, 2), (8, 3)), ((8, 5), (8, 6)), ((8, 5), (9, 5)), ((8, 6), (9, 6)), ((8, 10), (9, 10)), ((9, 2), (9, 3)), ((9, 2), (10, 2)), ((9, 5), (9, 6)), ((9, 7), (10, 7)), ((9, 12), (10, 12)), ((10, 4), (11, 4)), ((10, 5), (10, 6)), ((10, 7), (10, 8)), ((11, 3), (12, 3)), ((11, 6), (12, 6)), ((11, 7), (12, 7)), ((11, 9), (12, 9)), ((11, 14), (12, 14)), ((12, 0), (13, 0)), ((12, 5), (13, 5)), ((12, 8), (13, 8)), ((12, 9), (12, 10)), ((12, 11), (13, 11)), ((13, 1), (13, 2)), ((13, 5), (13, 6)), ((13, 13), (13, 14)), ((13, 13), (14, 13)), ((14, 1), (14, 2)), ((14, 4), (14, 5)), ((14, 9), (14, 10))]

size,grid,dots=fetch_renzoku(url="https://cn.puzzle-futoshiki.com/daily-renzoku/")

grid=Grid([[Square(size,(r,c),grid[r][c])for c in range(size)] for r in range(size)])
for r,c in product(range(size),range(size)):
    grid[r][c].n=[False,False]
    if ((r,c),(r+1,c)) in dots:
        grid[r][c].n[0]=True
    if ((r,c),(r,c+1)) in dots:
        grid[r][c].n[1]=True
    if r==size-1:
        grid[r][c].n[0]=None
    if c==size-1:
        grid[r][c].n[1]=None


#groups里填这个独有的，万能模板会自动填行列
groups=[]
latin_mode.fill_rc(size,groups)

@latin_mode.auto_loop
def solve_renzoku(size, groups, grid:Grid):
    for r,c in product(range(size),range(size)):#基础连续处理，由于连续已经被进阶代替了，这里主要是处理不连续
        S:Square=grid[r][c]
        for rc in (0,1):
            if S.n[rc] is not None:#(r,c)和对应的连续/不连续
                ne(S,grid[r+1-rc][c+rc],S.n[rc],rc)
    #进阶连续处理：同行列连续链
    for r,c in product(range(size),range(size)):#
        S:Square=grid[r][c]
        for rc in (0,1):
            if (r*(1-rc)==0 and c*rc==0) or grid[r-1+rc][c-rc].n[rc]!=True:#从这里开始
                co=0
                while r+co*(1-rc)<size and c+co*rc<size and grid[r+co*(1-rc)][c+co*rc].n[rc]==True:
                    co+=1
                if co>=1:#找到链！此时这个链最多只有第一个格子的候选数数量*2种情况
                    must=set(range(1,size+1))
                    alive=[set() for _ in range(co+1)]
                    for start in S.candidates:
                        for d in (1,-1):
                            for p in range(1,co+1):
                                if start+d*p not in grid[r+p*(1-rc)][c+p*rc].candidates:
                                    break
                            else:
                                noo=set()
                                for p in range(co+1):
                                    alive[p].add(start+d*p)
                                    noo.add(start+d*p)
                                must&=noo
                    for p in range(co+1):
                        grid[r+p*(1-rc)][c+p*rc].candidates=sorted(alive[p])
                    if must!=set():
                        if rc==0:
                            for r1 in range(size):
                                if not (r<=r1<=r+co):
                                    grid[r1][c].candidates=[x for x in grid[r1][c].candidates if x not in must]
                        else:
                            for c1 in range(size):
                                if not (c<=c1<=c+co):
                                    grid[r][c1].candidates=[x for x in grid[r][c1].candidates if x not in must]


    latin_mode.naked_double(size,groups,grid)
    latin_mode.hidden_double(size,groups,grid)
    latin_mode.cheat(size,groups,grid)
    

solve_renzoku(size, groups, grid)#和dot没关系了

show_renzoku(size, grid, dots)