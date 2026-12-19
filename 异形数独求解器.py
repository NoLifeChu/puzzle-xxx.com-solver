import latin_mode
from latin_mode import Square
from itertools import product
import tkinter as tk
import colorsys
import math
from playwright.sync_api import sync_playwright

def fetch_jigsaw_sudoku(url="https://www.puzzle-jigsaw-sudoku.com/"):
    """
    新版异形数独无头抓取器（适配 pz-board SVG 引擎）
    返回 (size, grid, regions)
    """
    print(f"正在后台抓取异形数独: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-edge-given .pz-s-region")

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
            let bbox = paperEl.getBBox();
            let size = Math.round(bbox.width / step);
            let originX = bbox.x + (bbox.width - size * step) / 2;
            let originY = bbox.y + (bbox.height - size * step) / 2;

            let hWall = Array.from({length: size + 1}, () => Array(size).fill(false));
            let vWall = Array.from({length: size}, () => Array(size + 1).fill(false));

            segments.forEach(({ x, y, cmd, len }) => {
                let c0 = Math.round((x - originX) / step);
                let r0 = Math.round((y - originY) / step);
                let cnt = Math.round(Math.abs(len) / step);
                let dir = len >= 0 ? 1 : -1;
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

            let regions = Array.from({length: size}, () => Array(size).fill(-1));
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
                let c = Math.floor((x - originX) / step), r = Math.floor((y - originY) / step);
                if (r >= 0 && r < size && c >= 0 && c < size) grid[r][c] = num;
            });

            return { size, grid, regions };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']}")
        return data["size"], data["grid"], data["regions"]

def show_jigsaw_sudoku(size, grid, regions):
    """
    异形数独可视化看板 (适配 Square 类：读取 .value 与 .candidates)
    - 自动绘制粗黑异形区域边界与柔和分区底色
    - 未确定格自动渲染迷你候选数草稿；候选数为空时标红报错
    """
    root = tk.Tk()
    root.title(f"Jigsaw Sudoku ({size}x{size}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(44, min(68, 720 // size))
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

    # 黄金分割柔和分区底色
    def region_color(reg_id):
        h = (reg_id * 0.618033988749895) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.14, 0.99)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

    font_main = ("Arial", max(14, int(cell_size * 0.42)), "bold")
    sub_cols = math.ceil(math.sqrt(size))
    font_cand = ("Arial", max(7, int(cell_size * 0.19)))

    # 1. 绘制背景与数字 / 候选数
    for r in range(size):
        for c in range(size):
            x1 = margin + c * cell_size
            y1 = margin + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            cell = grid[r][c]
            val = cell if isinstance(cell, int) else cell.value
            cands = [val] if isinstance(cell, int) else cell.candidates

            if len(cands) == 0:
                bg = "#FFCDD2"  # 冲突警报红
            else:
                bg = region_color(regions[r][c])

            canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline="#CCCCCC", width=1)

            if val != 0:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                   text=str(val), font=font_main, fill="#111111")
            elif len(cands) == 1:
                canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                   text=str(cands[0]), font=font_main, fill="#1565C0")
            elif len(cands) > 1:
                # 渲染迷你候选数草稿
                step = cell_size / sub_cols
                for idx, cand in enumerate(cands):
                    sr, sc = divmod(cand - 1, sub_cols)
                    cx = x1 + (sc + 0.5) * step
                    cy = y1 + (sr + 0.5) * step
                    canvas.create_text(cx, cy, text=str(cand), font=font_cand, fill="#555555")

    # 2. 绘制异形区域粗黑边界与外边框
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

#每日异形
size = 10
grid = [[0,0,0,0,0,0,7,0,9,0],[0,0,4,0,0,8,0,0,0,0],[10,0,8,0,0,9,6,1,0,0],[0,0,7,1,8,0,10,0,5,0],[9,0,0,10,0,2,0,0,0,0],[0,0,0,0,4,0,5,0,0,7],[0,8,0,7,0,1,9,4,0,0],[0,0,10,6,1,0,0,3,0,9],[0,0,0,0,3,0,0,5,0,0],[0,10,0,2,0,0,0,0,0,0]]
regions = [[0,0,1,1,1,1,1,1,1,1],[0,0,2,2,2,2,2,3,1,1],[0,0,0,2,2,4,2,3,3,3],[0,0,4,4,4,4,2,3,3,3],[0,5,4,4,4,4,2,6,3,3],[5,5,7,7,7,4,6,6,6,3],[5,8,8,7,6,6,6,6,6,9],[5,5,8,7,7,7,9,9,6,9],[5,5,8,8,8,7,7,9,9,9],[5,5,8,8,8,8,7,9,9,9]]

#每月异形
size = 14
grid = [[0,0,5,0,0,11,0,13,8,0,0,0,0,0],[0,0,0,0,2,0,0,0,10,0,0,7,0,0],[7,6,0,13,0,0,0,5,0,0,12,1,0,2],[0,0,0,0,0,0,0,2,0,1,7,4,5,9],[13,4,0,0,5,0,14,0,0,0,0,11,0,0],[9,0,12,0,0,1,0,0,0,0,2,0,10,0],[5,3,0,14,0,0,8,7,0,13,0,0,0,0],[0,0,0,0,1,0,11,9,0,0,4,0,12,14],[0,5,0,9,0,0,0,0,6,0,0,10,0,11],[0,0,9,0,0,0,0,4,0,7,0,0,3,12],[3,8,7,1,12,0,5,0,0,0,0,0,0,0],[12,0,14,11,0,0,10,0,0,0,9,0,1,8],[0,0,2,0,0,3,0,0,0,11,0,0,0,0],[0,0,0,0,0,6,12,0,3,0,0,2,0,0]]
regions = [[0,0,0,0,0,0,1,1,1,2,2,2,2,2],[0,0,0,3,3,3,1,1,1,2,2,2,2,2],[0,0,4,3,3,3,1,1,5,2,5,2,2,2],[0,4,4,3,3,3,1,1,5,5,5,5,5,5],[0,0,4,4,3,3,1,1,1,6,5,5,5,5],[4,4,4,4,3,3,1,7,6,6,5,6,5,6],[4,4,4,4,3,7,7,7,6,6,6,6,6,6],[8,8,8,4,9,7,7,10,10,6,10,6,6,11],[8,8,9,9,9,9,7,7,10,10,10,10,11,11],[8,8,8,9,9,9,9,7,10,10,10,10,10,11],[8,8,8,8,9,12,7,7,10,10,13,11,11,11],[8,8,9,9,9,12,7,7,13,13,13,11,11,11],[12,12,12,9,12,12,7,13,13,13,13,13,11,11],[12,12,12,12,12,12,12,13,13,13,13,13,11,11]]

size,grid,regions=fetch_jigsaw_sudoku(url="https://cn.puzzle-jigsaw-sudoku.com/?size=9")


grid=[[Square(size,(r,c),grid[r][c])for c in range(size)] for r in range(size)]

#groups里填这个独有的，万能模板会自动填行列
groups=[]
for i in range(size):
    temp=[]
    for r,c in product(range(size),range(size)):
        if regions[r][c]==i:
            temp.append((r,c))
    groups.append(temp)
latin_mode.fill_rc(size,groups)#从这一刻起，has_x和regions都该退休了

#可惜这个网站经典数独以外的拉丁方阵逻辑都太简单了，最基础的就把它秒了
@latin_mode.auto_loop
def solve_jigsaw(size, groups, grid):
    pass  # 底座自动跑完拉丁三板斧，直接成躺赢狗🐶

solve_jigsaw(size, groups, grid)
show_jigsaw_sudoku(size, grid, regions)