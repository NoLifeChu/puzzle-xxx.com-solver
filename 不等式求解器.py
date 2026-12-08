import latin_mode
from latin_mode import Square,Grid
import tkinter as tk
import math
from playwright.sync_api import sync_playwright

def fetch_futoshiki(url="https://www.puzzle-futoshiki.com/"):
    """
    后台静默抓取不等号数独，返回 (size, grid, inequalities)
    - size: 棋盘尺寸 (如 9, 11)
    - grid: 2D 矩阵 (0: 空格, 1~size: 初始数字，自动转换 A->10, B->11)
    - inequalities: 有向不等关系列表 [((big_r, big_c), (small_r, small_c)), ...]，均表示 big > small
    """
    print(f"正在后台抓取不等号数独: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        page.wait_for_selector(".sudoku-cell-back .cell.selectable")

        data = page.evaluate("""() => {
            let container = document.querySelector('.sudoku-cell-back') || document.querySelector('#game');
            let cells = Array.from(container.querySelectorAll('.cell.selectable'));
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

            function getIndex(val, arr) {
                let bestIdx = 0, minDiff = 999999;
                for (let i = 0; i < arr.length; i++) {
                    let diff = Math.abs(val - arr[i]);
                    if (diff < minDiff) { minDiff = diff; bestIdx = i; }
                }
                return bestIdx;
            }

            function getMidIndex(val, arr) {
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
                if (!txt) return 0;
                if (/^\\d+$/.test(txt)) return parseInt(txt, 10);
                if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55;
                return 0;
            }

            items.forEach(({el, cx, cy}) => {
                if (el.classList.contains('task')) {
                    let r = getIndex(cy, uniqueY);
                    let c = getIndex(cx, uniqueX);
                    let numEl = el.querySelector('.number') || el;
                    grid[r][c] = parseNum(numEl.innerText);
                }
            });

            let inequalities = [];
            Array.from(container.querySelectorAll('.condition')).forEach(el => {
                let rect = el.getBoundingClientRect();
                let cx = rect.left + rect.width / 2;
                let cy = rect.top + rect.height / 2;

                if (el.classList.contains('condition-right')) {
                    let r = getIndex(cy, uniqueY), c = getMidIndex(cx, uniqueX);
                    inequalities.push([[r, c], [r, c + 1]]);
                } else if (el.classList.contains('condition-left')) {
                    let r = getIndex(cy, uniqueY), c = getMidIndex(cx, uniqueX);
                    inequalities.push([[r, c + 1], [r, c]]);
                } else if (el.classList.contains('condition-down')) {
                    let r = getMidIndex(cy, uniqueY), c = getIndex(cx, uniqueX);
                    inequalities.push([[r, c], [r + 1, c]]);
                } else if (el.classList.contains('condition-up')) {
                    let r = getMidIndex(cy, uniqueY), c = getIndex(cx, uniqueX);
                    inequalities.push([[r + 1, c], [r, c]]);
                }
            });

            return { size: size, grid: grid, inequalities: inequalities };
        }""")

        browser.close()
        inequalities = [(tuple(b), tuple(s)) for b, s in data["inequalities"]]
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']} | 共 {len(inequalities)} 条不等关系")
        return data["size"], data["grid"], inequalities

def show_futoshiki(size, grid, inequalities):
    """
    不等号数独 (Futoshiki) 可视化看板 (适配 latin_mode.Square)
    - 接收 ((big_r, big_c), (small_r, small_c)) 格式的不等关系，矢量手绘锐利 > < ^ v 符号
    """
    root = tk.Tk()
    root.title(f"Futoshiki ({size}x{size}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(42, min(64, 660 // size))
    gap = max(14, cell_size // 4)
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

    # 2. 矢量手绘锐利不等号 (big > small)
    s = max(4.5, gap * 0.34)
    for (br, bc), (sr, sc) in inequalities:
        bx = margin + bc * step + cell_size / 2
        by = margin + br * step + cell_size / 2
        sx = margin + sc * step + cell_size / 2
        sy = margin + sr * step + cell_size / 2
        mx, my = (bx + sx) / 2, (by + sy) / 2

        if br == sr:
            if bc < sc:  # > (左大于右)
                pts = (mx - s * 0.6, my - s * 0.85, mx + s * 0.6, my, mx - s * 0.6, my + s * 0.85)
            else:        # < (右大于左)
                pts = (mx + s * 0.6, my - s * 0.85, mx - s * 0.6, my, mx + s * 0.6, my + s * 0.85)
        else:
            if br < sr:  # v (上大于下)
                pts = (mx - s * 0.85, my - s * 0.6, mx, my + s * 0.6, mx + s * 0.85, my - s * 0.6)
            else:        # ^ (下大于上)
                pts = (mx - s * 0.85, my + s * 0.6, mx, my - s * 0.6, mx + s * 0.85, my + s * 0.6)

        canvas.create_line(*pts, fill="#111111", width=2.2, capstyle=tk.ROUND, joinstyle=tk.ROUND)

    root.mainloop()

#每日
size = 11
grid = [[0,0,0,4,0,3,0,0,0,9,0],[0,0,0,7,0,1,0,0,9,0,6],[0,0,0,0,0,9,0,0,0,10,4],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,6,0,0,0,0,0,8],[0,0,0,0,0,0,0,0,0,0,0],[5,0,0,0,0,0,0,0,0,0,0],[0,0,0,9,11,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,5,0],[0,0,0,0,0,8,0,0,6,0,0]]
inequalities = [((0, 1), (1, 1)), ((0, 2), (0, 3)), ((0, 4), (0, 3)), ((0, 6), (0, 7)), ((0, 9), (0, 10)), ((0, 10), (1, 10)), ((1, 2), (1, 3)), ((2, 0), (3, 0)), ((2, 1), (1, 1)), ((2, 2), (1, 2)), ((2, 4), (1, 4)), ((2, 6), (3, 6)), ((2, 8), (2, 7)), ((3, 3), (3, 2)), ((3, 7), (3, 8)), ((3, 8), (3, 9)), ((3, 8), (2, 8)), ((3, 8), (4, 8)), ((4, 0), (3, 0)), ((4, 1), (4, 2)), ((4, 2), (3, 2)), ((4, 3), (3, 3)), ((4, 4), (3, 4)), ((4, 5), (3, 5)), ((4, 6), (4, 7)), ((4, 8), (5, 8)), ((5, 0), (4, 0)), ((5, 3), (5, 2)), ((5, 5), (4, 5)), ((6, 0), (7, 0)), ((6, 1), (6, 0)), ((6, 1), (5, 1)), ((6, 2), (6, 1)), ((6, 3), (7, 3)), ((6, 4), (6, 5)), ((6, 5), (7, 5)), ((6, 6), (7, 6)), ((6, 7), (6, 8)), ((6, 8), (5, 8)), ((6, 9), (6, 8)), ((7, 1), (6, 1)), ((7, 1), (8, 1)), ((7, 2), (8, 2)), ((7, 8), (7, 9)), ((7, 10), (8, 10)), ((8, 1), (8, 2)), ((8, 3), (8, 4)), ((8, 5), (7, 5)), ((8, 8), (7, 8)), ((8, 9), (8, 8)), ((9, 1), (10, 1)), ((9, 2), (8, 2)), ((9, 3), (9, 2)), ((9, 5), (8, 5)), ((9, 6), (10, 6)), ((9, 7), (9, 8)), ((9, 8), (9, 9)), ((9, 9), (9, 10)), ((9, 10), (10, 10)), ((10, 1), (10, 0)), ((10, 2), (10, 3)), ((10, 5), (10, 4))]

#每周
size = 13
grid = [[0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0],[9,0,10,0,0,7,0,0,0,0,0,0,0],[0,11,0,0,0,9,0,0,0,0,0,4,0],[0,8,0,0,0,1,9,12,0,0,0,0,0],[6,1,0,0,0,8,0,0,10,0,0,0,0],[0,0,8,0,0,0,0,0,12,0,4,7,0],[0,0,0,0,0,10,0,3,0,0,0,12,0],[0,0,0,0,0,0,0,0,2,0,0,0,0],[0,0,0,0,0,0,6,9,13,7,2,10,0],[0,0,11,0,0,0,0,0,0,0,7,3,8],[13,0,0,0,0,0,0,0,0,0,0,0,12],[0,0,4,0,0,0,0,0,0,0,0,0,0]]
inequalities = [((0, 2), (0, 3)), ((0, 4), (1, 4)), ((0, 6), (0, 7)), ((0, 7), (1, 7)), ((0, 8), (0, 7)), ((0, 10), (1, 10)), ((0, 11), (0, 10)), ((1, 0), (2, 0)), ((1, 1), (0, 1)), ((1, 2), (1, 1)), ((1, 6), (2, 6)), ((1, 8), (0, 8)), ((1, 12), (1, 11)), ((2, 2), (2, 1)), ((2, 2), (2, 3)), ((2, 2), (1, 2)), ((2, 5), (2, 6)), ((2, 8), (2, 9)), ((2, 8), (3, 8)), ((2, 9), (1, 9)), ((3, 1), (3, 2)), ((3, 5), (3, 4)), ((3, 5), (3, 6)), ((3, 10), (2, 10)), ((3, 11), (3, 10)), ((3, 11), (3, 12)), ((3, 11), (4, 11)), ((4, 0), (3, 0)), ((4, 0), (5, 0)), ((4, 4), (3, 4)), ((4, 6), (5, 6)), ((4, 8), (3, 8)), ((4, 9), (3, 9)), ((5, 2), (5, 3)), ((5, 4), (6, 4)), ((5, 8), (4, 8)), ((6, 0), (5, 0)), ((6, 1), (6, 0)), ((6, 4), (6, 3)), ((6, 6), (6, 7)), ((6, 7), (5, 7)), ((6, 9), (5, 9)), ((6, 11), (6, 12)), ((6, 12), (5, 12)), ((7, 4), (8, 4)), ((7, 5), (8, 5)), ((7, 7), (7, 6)), ((8, 0), (7, 0)), ((9, 4), (9, 3)), ((9, 6), (9, 5)), ((9, 6), (8, 6)), ((10, 1), (9, 1)), ((10, 2), (10, 1)), ((10, 2), (9, 2)), ((10, 4), (10, 3)), ((10, 6), (10, 5)), ((10, 8), (10, 7)), ((10, 10), (11, 10)), ((10, 12), (9, 12)), ((11, 2), (11, 1)), ((11, 4), (12, 4)), ((11, 7), (12, 7)), ((11, 11), (11, 10)), ((12, 0), (12, 1)), ((12, 1), (11, 1)), ((12, 2), (12, 1)), ((12, 10), (12, 9)), ((12, 11), (12, 10))]

#每月
size = 15
grid = [[13,0,8,0,0,0,0,0,0,0,0,0,0,0,0],[7,0,9,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[8,0,11,15,0,0,0,0,0,0,0,0,10,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[9,0,0,7,12,6,0,0,0,0,0,0,14,0,0],[6,0,0,0,0,12,0,0,0,0,0,0,0,0,11],[3,5,0,0,0,0,4,0,11,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,8,10,5],[12,0,0,5,0,0,0,0,0,0,11,0,3,0,6],[0,0,0,0,0,0,0,0,0,0,0,9,5,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,7,0,0,0,0],[0,0,0,0,0,15,0,0,0,0,0,6,0,0,13]]
inequalities = [((0, 1), (0, 2)), ((0, 3), (0, 2)), ((0, 4), (0, 5)), ((0, 5), (0, 6)), ((0, 6), (1, 6)), ((0, 7), (1, 7)), ((0, 8), (1, 8)), ((0, 9), (0, 8)), ((0, 11), (1, 11)), ((0, 13), (1, 13)), ((0, 14), (0, 13)), ((1, 1), (1, 0)), ((1, 2), (1, 1)), ((1, 2), (1, 3)), ((1, 4), (1, 3)), ((1, 7), (1, 8)), ((1, 11), (1, 12)), ((1, 13), (1, 12)), ((1, 14), (0, 14)), ((2, 0), (2, 1)), ((2, 1), (3, 1)), ((2, 4), (2, 5)), ((2, 5), (3, 5)), ((2, 7), (3, 7)), ((2, 8), (2, 7)), ((2, 11), (1, 11)), ((2, 12), (2, 13)), ((2, 14), (3, 14)), ((3, 1), (3, 2)), ((3, 9), (3, 8)), ((3, 10), (3, 9)), ((3, 12), (2, 12)), ((3, 12), (4, 12)), ((3, 13), (3, 14)), ((4, 0), (3, 0)), ((4, 2), (4, 3)), ((4, 4), (3, 4)), ((4, 5), (5, 5)), ((4, 6), (3, 6)), ((4, 7), (4, 8)), ((4, 8), (4, 9)), ((4, 9), (4, 10)), ((4, 9), (5, 9)), ((4, 11), (4, 12)), ((4, 12), (4, 13)), ((4, 13), (4, 14)), ((4, 13), (5, 13)), ((4, 14), (3, 14)), ((5, 1), (5, 2)), ((5, 2), (5, 3)), ((5, 3), (5, 4)), ((5, 4), (5, 5)), ((5, 5), (6, 5)), ((5, 6), (5, 5)), ((5, 11), (6, 11)), ((5, 12), (5, 11)), ((5, 13), (5, 12)), ((5, 14), (6, 14)), ((6, 1), (6, 2)), ((6, 3), (7, 3)), ((6, 7), (5, 7)), ((6, 9), (6, 10)), ((6, 12), (7, 12)), ((7, 1), (6, 1)), ((7, 2), (8, 2)), ((7, 4), (7, 3)), ((7, 5), (7, 6)), ((7, 6), (7, 7)), ((7, 6), (6, 6)), ((7, 7), (6, 7)), ((7, 9), (7, 8)), ((7, 11), (7, 10)), ((7, 12), (7, 11)), ((7, 13), (7, 14)), ((8, 2), (8, 1)), ((8, 3), (9, 3)), ((8, 4), (8, 3)), ((8, 5), (8, 6)), ((8, 6), (9, 6)), ((8, 7), (8, 6)), ((8, 9), (9, 9)), ((8, 11), (8, 12)), ((8, 11), (9, 11)), ((8, 13), (7, 13)), ((9, 0), (9, 1)), ((9, 1), (8, 1)), ((9, 2), (9, 3)), ((9, 3), (10, 3)), ((9, 5), (9, 4)), ((9, 6), (9, 5)), ((9, 7), (10, 7)), ((9, 8), (8, 8)), ((9, 11), (10, 11)), ((10, 0), (10, 1)), ((10, 1), (9, 1)), ((10, 3), (10, 4)), ((10, 4), (11, 4)), ((10, 5), (11, 5)), ((10, 7), (10, 8)), ((10, 11), (10, 12)), ((10, 13), (11, 13)), ((11, 1), (11, 2)), ((11, 2), (10, 2)), ((11, 3), (10, 3)), ((11, 5), (12, 5)), ((11, 6), (10, 6)), ((11, 7), (12, 7)), ((11, 8), (11, 7)), ((11, 9), (11, 8)), ((11, 11), (11, 10)), ((11, 12), (12, 12)), ((11, 13), (11, 12)), ((11, 14), (11, 13)), ((12, 4), (13, 4)), ((12, 11), (13, 11)), ((12, 13), (11, 13)), ((12, 14), (13, 14)), ((13, 1), (14, 1)), ((13, 2), (13, 3)), ((13, 4), (13, 5)), ((13, 5), (12, 5)), ((13, 6), (13, 7)), ((13, 7), (13, 8)), ((13, 8), (14, 8)), ((13, 9), (14, 9)), ((13, 11), (13, 10)), ((13, 12), (13, 11)), ((13, 13), (12, 13)), ((14, 4), (14, 3)), ((14, 13), (14, 14))]

size,grid,inequalities=fetch_futoshiki(url="https://cn.puzzle-futoshiki.com/daily-futoshiki/")


grid=Grid([[Square(size,(r,c),grid[r][c])for c in range(size)] for r in range(size)])

#groups里填这个独有的，万能模板会自动填行列
groups=[]
latin_mode.fill_rc(size,groups)#从这一刻起，has_x和regions都该退休了

@latin_mode.auto_loop
def solve_futoshiki(size, groups, grid:Grid, inequalities: list[tuple[tuple[int, int], tuple[int, int]]]):
    for big,small in inequalities:#不等号处理
        grid[big].candidates=[x for x in grid[big].candidates if x>min(grid[small].candidates)]
        grid[small].candidates=[x for x in grid[small].candidates if x<max(grid[big].candidates)]
    latin_mode.naked_double(size,groups,grid)
    latin_mode.hidden_double(size,groups,grid)
    latin_mode.cheat(size,groups,grid)
    

solve_futoshiki(size, groups, grid, inequalities)
show_futoshiki(size, grid, inequalities)