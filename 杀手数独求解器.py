import latin_mode
from latin_mode import Square,Grid
from itertools import product
from itertools import combinations
import tkinter as tk
import colorsys
import math
import copy
from fractions import Fraction
from playwright.sync_api import sync_playwright

def fetch_killer_sudoku(url="https://www.puzzle-killer-sudoku.com/"):
    """
    新版杀手数独无头抓取器（适配 pz-board SVG，全兼容日/周/月）
    返回 (size, has_x, regions, cages)
    """
    print(f"正在后台抓取杀手数独: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-edge-user .pz-s-cage")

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

            let dashes = [];
            let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
            let regRect = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*h\\s*([\\d.-]+)\\s*v\\s*([\\d.-]+)/g;

            getPathStrings('.pz-l-edge-user .pz-s-cage').forEach(d => {
                let m;
                while ((m = regRect.exec(d)) !== null) {
                    let x = parseFloat(m[1]), y = parseFloat(m[2]), w = parseFloat(m[3]), h = parseFloat(m[4]);
                    let x1 = Math.min(x, x + w), x2 = Math.max(x, x + w);
                    let y1 = Math.min(y, y + h), y2 = Math.max(y, y + h);
                    dashes.push({ w: x2 - x1, h: y2 - y1, cx: (x1 + x2) / 2, cy: (y1 + y2) / 2 });
                    if (x1 < minX) minX = x1; if (x2 > maxX) maxX = x2;
                    if (y1 < minY) minY = y1; if (y2 > maxY) maxY = y2;
                }
            });

            let gameCls = (document.querySelector('#game')?.className || '');
            let sizeMatch = gameCls.match(/killer(\\d+)/i);
            let size = sizeMatch ? parseInt(sizeMatch[1], 10) : 9;

            let originX = minX - 4, originY = minY - 4;
            let stepX = (maxX + 4 - originX) / size;
            let stepY = (maxY + 4 - originY) / size;

            let has_x = document.querySelectorAll('.pz-l-fill-user .pz-s-x').length > 0;

            let regEdge = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*([hvHV])\\s*([\\d.-]+)/g;
            let regSegs = [];
            getPathStrings('.pz-l-edge-given .pz-s-region').forEach(d => {
                let m;
                while ((m = regEdge.exec(d)) !== null) {
                    regSegs.push({ x: parseFloat(m[1]), y: parseFloat(m[2]), cmd: m[3].toLowerCase(), len: parseFloat(m[4]) });
                }
            });

            let regions = Array.from({length: size}, () => Array(size).fill(-1));
            if (!regSegs.length) {
                let box = Math.round(Math.sqrt(size));
                for (let r = 0; r < size; r++) {
                    for (let c = 0; c < size; c++) regions[r][c] = Math.floor(r / box) * box + Math.floor(c / box);
                }
            } else {
                let hWall = Array.from({length: size + 1}, () => Array(size).fill(false));
                let vWall = Array.from({length: size}, () => Array(size + 1).fill(false));
                regSegs.forEach(({ x, y, cmd, len }) => {
                    let c0 = Math.round((x - originX) / stepX), r0 = Math.round((y - originY) / stepY);
                    let cnt = Math.round(Math.abs(len) / (cmd === 'h' ? stepX : stepY)), dir = len >= 0 ? 1 : -1;
                    if (cmd === 'h') {
                        for (let k = 0; k < cnt; k++) {
                            let cc = dir > 0 ? c0 + k : c0 - 1 - k;
                            if (r0 >= 0 && r0 <= size && cc >= 0 && cc < size) hWall[r0][cc] = true;
                        }
                    } else {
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
                            if (cr + 1 < size && regions[cr + 1][cc] === -1 && !hWall[cr + 1][cc]) { regions[cr + 1][cc] = regionId; queue.push([cr + 1, cc]); }
                            if (cr - 1 >= 0 && regions[cr - 1][cc] === -1 && !hWall[cr][cc]) { regions[cr - 1][cc] = regionId; queue.push([cr - 1, cc]); }
                            if (cc + 1 < size && regions[cr][cc + 1] === -1 && !vWall[cr][cc + 1]) { regions[cr][cc + 1] = regionId; queue.push([cr, cc + 1]); }
                            if (cc - 1 >= 0 && regions[cr][cc - 1] === -1 && !vWall[cr][cc]) { regions[cr][cc - 1] = regionId; queue.push([cr, cc - 1]); }
                        }
                        regionId++;
                    }
                }
            }

            let cTop = Array.from({length: size}, () => Array(size).fill(false));
            let cBot = Array.from({length: size}, () => Array(size).fill(false));
            let cLeft = Array.from({length: size}, () => Array(size).fill(false));
            let cRight = Array.from({length: size}, () => Array(size).fill(false));

            dashes.forEach(({ w, h, cx, cy }) => {
                    let c = Math.max(0, Math.min(size - 1, Math.floor((cx - originX) / stepX)));
                    let r = Math.max(0, Math.min(size - 1, Math.floor((cy - originY) / stepY)));
                    let lx = (cx - (originX + c * stepX)) / stepX;
                    let ly = (cy - (originY + r * stepY)) / stepY;

                    if (w > h && lx >= 0.25 && lx <= 0.75) {
                        if (ly < 0.25) cTop[r][c] = true;
                        else if (ly > 0.75) cBot[r][c] = true;
                    } else if (h > w && ly >= 0.25 && ly <= 0.75) {
                        if (lx < 0.25) cLeft[r][c] = true;
                        else if (lx > 0.75) cRight[r][c] = true;
                    }
                });

            let cageIds = Array.from({length: size}, () => Array(size).fill(-1));
            let cageCoordsList = [];
            for (let r = 0; r < size; r++) {
                for (let c = 0; c < size; c++) {
                    if (cageIds[r][c] !== -1) continue;
                    let cid = cageCoordsList.length;
                    let queue = [[r, c]], coords = [];
                    cageIds[r][c] = cid;
                    while (queue.length > 0) {
                        let [cr, cc] = queue.shift();
                        coords.push([cr, cc]);
                        if (cr + 1 < size && cageIds[cr + 1][cc] === -1 && !cBot[cr][cc] && !cTop[cr + 1][cc]) { cageIds[cr + 1][cc] = cid; queue.push([cr + 1, cc]); }
                        if (cr - 1 >= 0 && cageIds[cr - 1][cc] === -1 && !cTop[cr][cc] && !cBot[cr - 1][cc]) { cageIds[cr - 1][cc] = cid; queue.push([cr - 1, cc]); }
                        if (cc + 1 < size && cageIds[cr][cc + 1] === -1 && !cRight[cr][cc] && !cLeft[cr][cc + 1]) { cageIds[cr][cc + 1] = cid; queue.push([cr, cc + 1]); }
                        if (cc - 1 >= 0 && cageIds[cr][cc - 1] === -1 && !cLeft[cr][cc] && !cRight[cr][cc - 1]) { cageIds[cr][cc - 1] = cid; queue.push([cr, cc - 1]); }
                    }
                    cageCoordsList.push(coords);
                }
            }

            let cageSums = Array(cageCoordsList.length).fill(0);
            textEls.forEach(t => {
                let num = parseInt(t.textContent.trim(), 10);
                if (isNaN(num)) return;
                let x = parseFloat(t.getAttribute('x')), y = parseFloat(t.getAttribute('y'));
                let c = Math.max(0, Math.min(size - 1, Math.floor((x + stepX * 0.35 - originX) / stepX)));
                let r = Math.max(0, Math.min(size - 1, Math.floor((y + stepY * 0.25 - originY) / stepY)));
                let cid = cageIds[r][c];
                if (cid !== -1) cageSums[cid] = num;
            });

            let cages = cageCoordsList.map((coords, i) => [cageSums[i], coords]);
            return { size, has_x, regions, cages };
        }""")

        browser.close()
        cages = [(s, [tuple(p) for p in coords]) for s, coords in data["cages"]]
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']} | X对角线: {data['has_x']} | 共 {len(cages)} 个笼子")
        return data["size"], data["has_x"], data["regions"], cages

def show_killer_sudoku(size, grid, regions, cages, has_x=False):
    """
    杀手数独终极可视化看板 (全兼容 每日3x3+X / 每周异形 / 每月异形+X)
    - 适配 latin_mode.Square (.value 与 .candidates)
    - 自动绘制内缩虚线笼子框 + 笼子目标和角标 + X对角线底纹 + 粗黑区域边界
    """
    root = tk.Tk()
    mode_tag = "X + 异形" if has_x else "常规/异形"
    root.title(f"Killer Sudoku ({size}x{size} | {mode_tag}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(52, min(74, 740 // size))
    margin = 36
    board_px = size * cell_size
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

    # 建立笼子归属查找表 & 标记每个笼子的最左上角格子
    cage_grid = [[-1] * size for _ in range(size)]
    cage_top_left = {}  # (r, c) -> target_sum
    for idx, (target_sum, coords) in enumerate(cages):
        for r, c in coords:
            cage_grid[r][c] = idx
        tl = min(coords)  # 行优先最小坐标即最左上角
        cage_top_left[tl] = target_sum

    def cell_bg(r, c, is_err):
        if is_err:
            return "#FFCDD2"
        on_diag = has_x and (r == c or r + c == size - 1)
        h = (regions[r][c] * 0.618033988749895) % 1.0
        sat = 0.20 if on_diag else 0.10
        val = 0.90 if on_diag else 0.99
        rr, gg, bb = colorsys.hsv_to_rgb(h, sat, val)
        return f"#{int(rr*255):02x}{int(gg*255):02x}{int(bb*255):02x}"

    font_main = ("Arial", max(15, int(cell_size * 0.40)), "bold")
    font_cage = ("Arial", max(8, int(cell_size * 0.19)), "bold")
    sub_cols = math.ceil(math.sqrt(size))
    font_cand = ("Arial", max(7, int(cell_size * 0.16)))

    pad = 4  # 笼子虚线内缩像素
    dash_cfg = (3, 3)
    dash_col = "#555555"

    # 1. 绘制格子底色、数字/候选数、以及内缩虚线笼子框
    for r in range(size):
        for c in range(size):
            x1 = margin + c * cell_size
            y1 = margin + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            cell = grid[r][c]
            val = cell if isinstance(cell, int) else cell.value
            cands = [val] if isinstance(cell, int) else cell.candidates

            canvas.create_rectangle(x1, y1, x2, y2, fill=cell_bg(r, c, len(cands) == 0),
                                    outline="#D0D0D0", width=1)

            # 绘制内缩虚线笼子边界
            cid = cage_grid[r][c]
            if cid != -1:
                ix1, iy1, ix2, iy2 = x1 + pad, y1 + pad, x2 - pad, y2 - pad
                if r == 0 or cage_grid[r - 1][c] != cid:
                    canvas.create_line(ix1, iy1, ix2, iy1, fill=dash_col, width=1, dash=dash_cfg)
                if r == size - 1 or cage_grid[r + 1][c] != cid:
                    canvas.create_line(ix1, iy2, ix2, iy2, fill=dash_col, width=1, dash=dash_cfg)
                if c == 0 or cage_grid[r][c - 1] != cid:
                    canvas.create_line(ix1, iy1, ix1, iy2, fill=dash_col, width=1, dash=dash_cfg)
                if c == size - 1 or cage_grid[r][c + 1] != cid:
                    canvas.create_line(ix2, iy1, ix2, iy2, fill=dash_col, width=1, dash=dash_cfg)

            # 绘制笼子左上角目标和数字
            if (r, c) in cage_top_left:
                canvas.create_text(x1 + pad + 2, y1 + pad + 1,
                                   text=str(cage_top_left[(r, c)]),
                                   font=font_cage, fill="#111111", anchor="nw")

            # 绘制主数字或候选数（略微向右下避让左上角和值标签）
            if val != 0:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 + 2,
                                   text=str(val), font=font_main, fill="#111111")
            elif len(cands) == 1:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 + 2,
                                   text=str(cands[0]), font=font_main, fill="#1565C0")
            elif len(cands) > 1:
                inner_top = y1 + cell_size * 0.24
                inner_left = x1 + cell_size * 0.14
                step_x = (cell_size * 0.78) / sub_cols
                step_y = (cell_size * 0.70) / sub_cols
                for cand in cands:
                    sr, sc = divmod(cand - 1, sub_cols)
                    cx = inner_left + (sc + 0.5) * step_x
                    cy = inner_top + (sr + 0.5) * step_y
                    canvas.create_text(cx, cy, text=str(cand), font=font_cand, fill="#555555")

    # 2. 最顶层绘制粗黑区域边界
    for r in range(size):
        for c in range(size):
            x1 = margin + c * cell_size
            y1 = margin + r * cell_size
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

    root.mainloop()

def gaussian_killer(size, groups, grid, cages):#由AI生成
    n_vars = size * size
    matrix = []

    # 1. 塞入所有组方程 (和为 45)
    for g in groups:
        row = [Fraction(0)] * (n_vars + 1)
        for r, c in g:
            row[r * size + c] = Fraction(1)
        row[-1] = Fraction(sum(range(1, size + 1)))
        matrix.append(row)

    # 2. 塞入所有笼子方程
    for target, coords in cages:
        row = [Fraction(0)] * (n_vars + 1)
        for r, c in coords:
            row[r * size + c] = Fraction(1)
        row[-1] = Fraction(target)
        matrix.append(row)

    # 3. 塞入已确定数字的格子
    for r in range(size):
        for c in range(size):
            if grid[r][c].value != 0:
                row = [Fraction(0)] * (n_vars + 1)
                row[r * size + c] = Fraction(1)
                row[-1] = Fraction(grid[r][c].value)
                matrix.append(row)

    # 4. 标准高斯-若尔当消元 (化成 RREF)
    pivot_row = 0
    for col in range(n_vars):
        # 找主元
        sel = None
        for r in range(pivot_row, len(matrix)):
            if matrix[r][col] != 0:
                sel = r
                break
        if sel is None:
            continue
        matrix[pivot_row], matrix[sel] = matrix[sel], matrix[pivot_row]
        piv = matrix[pivot_row][col]
        matrix[pivot_row] = [x / piv for x in matrix[pivot_row]]
        for r in range(len(matrix)):
            if r != pivot_row and matrix[r][col] != 0:
                factor = matrix[r][col]
                matrix[r] = [matrix[r][k] - factor * matrix[pivot_row][k] for k in range(n_vars + 1)]
        pivot_row += 1

    # 5. 收割结果：看哪些方程只剩很少几个未知量！
    for row in matrix:
        terms = [(idx, row[idx]) for idx in range(n_vars) if row[idx] != 0]
        rhs = row[-1]
        if len(terms) == 1:
            # 直接解出单格精确值！
            idx, coeff = terms[0]
            val = int(rhs / coeff)
            r, c = divmod(idx, size)
            grid[r][c].candidates = [val]
            grid[r][c].value = val
        elif 2 <= len(terms) <= 4:
            # 区间极值剪枝：任意一项都必须满足其他项极值挤出来的上下界！
            for i, (idx_i, coeff_i) in enumerate(terms):
                other_min = sum(
                    (coeff_j * min(grid[idx_j // size][idx_j % size].candidates) if coeff_j > 0
                     else coeff_j * max(grid[idx_j // size][idx_j % size].candidates))
                    for j, (idx_j, coeff_j) in enumerate(terms) if j != i
                )
                other_max = sum(
                    (coeff_j * max(grid[idx_j // size][idx_j % size].candidates) if coeff_j > 0
                     else coeff_j * min(grid[idx_j // size][idx_j % size].candidates))
                    for j, (idx_j, coeff_j) in enumerate(terms) if j != i
                )
                lo, hi = rhs - other_max, rhs - other_min
                cell = grid[idx_i // size][idx_i % size]
                cell.candidates = [v for v in cell.candidates if lo <= coeff_i * v <= hi]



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

#每月杀手
size = 9
has_x = True
regions = [[0,0,0,0,0,1,1,1,1],[0,0,2,2,2,2,1,1,1],[3,0,0,2,4,2,2,1,1],[3,3,4,2,4,2,5,5,6],[3,3,4,4,4,5,5,6,6],[3,3,3,4,5,5,5,6,6],[3,7,4,4,7,5,5,6,6],[7,7,7,7,7,7,7,6,6],[8,8,8,8,8,8,8,8,8]]
cages = [
    (11, [(0, 0), (1, 0)]),
    (15, [(0, 1), (1, 1)]),
    (13, [(0, 2), (1, 2)]),
    (10, [(0, 3), (1, 3)]),
    (4, [(0, 4), (1, 4)]),
    (10, [(0, 5), (0, 6), (1, 6)]),
    (13, [(0, 7), (0, 8)]),
    (9, [(1, 5), (2, 5)]),
    (12, [(1, 7), (1, 8)]),
    (11, [(2, 0), (2, 1)]),
    (4, [(2, 2), (3, 2)]),
    (13, [(2, 3), (3, 3)]),
    (17, [(2, 4), (3, 4), (3, 5)]),
    (6, [(2, 6), (2, 7), (3, 7)]),
    (12, [(2, 8), (3, 8)]),
    (13, [(3, 0), (3, 1)]),
    (19, [(3, 6), (4, 6), (4, 7)]),
    (11, [(4, 0), (5, 0)]),
    (10, [(4, 1), (4, 2)]),
    (15, [(4, 3), (4, 4)]),
    (8, [(4, 5), (5, 5)]),
    (3, [(4, 8), (5, 8)]),
    (8, [(5, 1), (6, 1)]),
    (11, [(5, 2), (6, 2)]),
    (9, [(5, 3), (5, 4)]),
    (16, [(5, 6), (6, 5), (6, 6)]),
    (13, [(5, 7), (6, 7)]),
    (11, [(6, 0), (7, 0)]),
    (7, [(6, 3), (6, 4)]),
    (15, [(6, 8), (7, 8)]),
    (11, [(7, 1), (7, 2)]),
    (11, [(7, 3), (8, 2), (8, 3)]),
    (9, [(7, 4), (7, 5)]),
    (8, [(7, 6), (7, 7)]),
    (4, [(8, 0), (8, 1)]),
    (16, [(8, 4), (8, 5)]),
    (17, [(8, 6), (8, 7), (8, 8)])
]

#每日杀手
size = 9
has_x = True
regions = [[0,0,0,1,1,1,2,2,2],[0,0,0,1,1,1,2,2,2],[0,0,0,1,1,1,2,2,2],[3,3,3,4,4,4,5,5,5],[3,3,3,4,4,4,5,5,5],[3,3,3,4,4,4,5,5,5],[6,6,6,7,7,7,8,8,8],[6,6,6,7,7,7,8,8,8],[6,6,6,7,7,7,8,8,8]]
cages = [
    (13, [(0, 0), (0, 1)]),
    (15, [(0, 2), (1, 1), (1, 2)]),
    (11, [(0, 3), (1, 3), (1, 4)]),
    (9, [(0, 4), (0, 5)]),
    (16, [(0, 6), (1, 5), (1, 6)]),
    (13, [(0, 7), (1, 7)]),
    (10, [(0, 8), (1, 8)]),
    (11, [(1, 0), (2, 0)]),
    (6, [(2, 1), (2, 2)]),
    (9, [(2, 3), (3, 3)]),
    (11, [(2, 4), (3, 4)]),
    (12, [(2, 5), (2, 6), (2, 7)]),
    (21, [(2, 8), (3, 8), (4, 8)]),
    (10, [(3, 0), (4, 0), (4, 1)]),
    (12, [(3, 1), (3, 2)]),
    (9, [(3, 5), (4, 5)]),
    (11, [(3, 6), (3, 7)]),
    (17, [(4, 2), (4, 3)]),
    (11, [(4, 4), (5, 4)]),
    (6, [(4, 6), (4, 7)]),
    (13, [(5, 0), (6, 0)]),
    (7, [(5, 1), (6, 1)]),
    (7, [(5, 2), (6, 2)]),
    (11, [(5, 3), (6, 3)]),
    (10, [(5, 5), (5, 6)]),
    (5, [(5, 7), (5, 8)]),
    (20, [(6, 4), (7, 4), (8, 4), (8, 5)]),
    (11, [(6, 5), (6, 6)]),
    (11, [(6, 7), (6, 8)]),
    (9, [(7, 0), (7, 1)]),
    (19, [(7, 2), (7, 3), (8, 2), (8, 3)]),
    (10, [(7, 5), (7, 6)]),
    (5, [(7, 7), (7, 8)]),
    (14, [(8, 0), (8, 1)]),
    (20, [(8, 6), (8, 7), (8, 8)])
]

#每周杀手
size = 9
has_x = False
regions = [[0,0,1,2,2,2,2,2,2],[0,1,1,2,3,4,2,4,4],[0,1,1,1,3,4,2,4,4],[0,1,1,3,3,4,4,4,5],[0,1,3,3,3,5,5,5,5],[0,0,6,6,3,3,5,7,7],[0,6,6,6,5,5,5,7,7],[6,6,8,8,8,8,8,7,7],[6,6,8,8,8,8,7,7,7]]
cages = [
    (19, [(0, 0), (0, 1), (1, 1)]),
    (16, [(0, 2), (1, 2), (2, 2)]),
    (10, [(0, 3), (0, 4)]),
    (8, [(0, 5), (0, 6)]),
    (9, [(0, 7), (0, 8), (1, 8)]),
    (9, [(1, 0), (2, 0)]),
    (10, [(1, 3), (2, 3)]),
    (8, [(1, 4), (2, 4), (3, 4)]),
    (9, [(1, 5), (2, 5)]),
    (13, [(1, 6), (1, 7)]),
    (12, [(2, 1), (3, 1)]),
    (20, [(2, 6), (3, 5), (3, 6)]),
    (10, [(2, 7), (3, 7)]),
    (12, [(2, 8), (3, 8)]),
    (11, [(3, 0), (4, 0)]),
    (13, [(3, 2), (3, 3)]),
    (3, [(4, 1), (5, 1)]),
    (12, [(4, 2), (4, 3)]),
    (16, [(4, 4), (4, 5), (5, 5)]),
    (6, [(4, 6), (4, 7)]),
    (20, [(4, 8), (5, 7), (5, 8)]),
    (13, [(5, 0), (6, 0)]),
    (10, [(5, 2), (5, 3)]),
    (15, [(5, 4), (6, 4)]),
    (9, [(5, 6), (6, 5), (6, 6)]),
    (23, [(6, 1), (7, 0), (7, 1), (8, 0), (8, 1)]),
    (12, [(6, 2), (6, 3)]),
    (4, [(6, 7), (6, 8)]),
    (6, [(7, 2), (7, 3)]),
    (11, [(7, 4), (8, 4)]),
    (11, [(7, 5), (8, 5)]),
    (10, [(7, 6), (7, 7)]),
    (26, [(7, 8), (8, 6), (8, 7), (8, 8)]),
    (9, [(8, 2), (8, 3)])
]



size,has_x,regions,cages=fetch_killer_sudoku(url="https://cn.puzzle-killer-sudoku.com/?size=9")

grid=Grid([[Square(size,(r,c),0)for c in range(size)] for r in range(size)])

#groups里填这个独有的，万能模板会自动填行列
groups=[]
if has_x:
    temp=[]
    for i in range(size):
        temp.append((i,i))
    groups.append(temp)
    temp=[]
    for i in range(size):
        temp.append((i,size-1-i))
    groups.append(temp) 
for i in range(size):
    temp=[]
    for r,c in product(range(size),range(size)):
        if regions[r][c]==i:
            temp.append((r,c))
    groups.append(temp)
latin_mode.fill_rc(size,groups)#从这一刻起，has_x和regions都该退休了

@latin_mode.auto_loop
def solve_killer_sudoku(size, groups, grid:Grid, cages:list[tuple[int, list[tuple[int, int]]]]):
    cages=copy.deepcopy(cages)#本来想动态减少cages的，但最后没用上
    #处理每个笼子
    for cage in cages:
        #这里最大的规模也不大，直接上
        number,g=cage
        numbers:list[Square]=[]
        zong=set(range(1,size+1))
        for location in g:
            numbers.append(grid[location])
        if len(numbers)>0:
            poss=[set() for _ in range(len(numbers))]
            normal=digui(numbers,zong,poss,number,0)
            if not normal:
                show_killer_sudoku(size, grid, regions, cages, has_x)
                raise ZeroDivisionError(f'{cage}没有可能，见{poss}')
            for index,S in enumerate(numbers):
                if poss[index]!=set(S.candidates):
                    S.candidates=sorted(list(poss[index]))

    gaussian_killer(size, groups, grid, cages)#我去你的凹凸性
    
    latin_mode.naked_double(size,groups,grid)
    latin_mode.hidden_double(size,groups,grid)
    latin_mode.cheat(size,groups,grid)

solve_killer_sudoku(size, groups, grid, cages)
show_killer_sudoku(size, grid, regions, cages, has_x)