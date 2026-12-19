from itertools import permutations
import tkinter as tk
from playwright.sync_api import sync_playwright


def fetch_kakuro(url="https://www.puzzle-kakuro.com/"):
    """
    新版数和无头抓取器（适配 pz-board SVG 引擎）
    返回 (height, width, grid)
    - None: 纯黑死墙
    - 0: 有效可填白格
    - [v, h]: 线索格（v: 竖直向下和, h: 水平向右和）
    """
    print(f"正在后台抓取数和: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-text-given text")

        data = page.evaluate("""() => {
            let paperEl = document.querySelector('.pz-l-paper');
            let fillEl = document.querySelector('.pz-l-fill-given');
            let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

            let fillPath = fillEl ? Array.from(fillEl.querySelectorAll('path')).map(p => p.getAttribute('d') || '').join(' ') : '';
            let regRect = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*h\\s*([\\d.-]+)\\s*v\\s*([\\d.-]+)/g;
            let rects = [];
            let m;

            while ((m = regRect.exec(fillPath)) !== null) {
                let x = parseFloat(m[1]), y = parseFloat(m[2]);
                let w = parseFloat(m[3]), h = parseFloat(m[4]);
                if (w > 15 && h > 15) rects.push({ cx: x + w / 2, cy: y + h / 2 });
            }

            function calcStep(coords) {
                let sorted = Array.from(new Set(coords.map(v => Math.round(v * 10) / 10))).sort((a, b) => a - b);
                let diffs = [];
                for (let i = 1; i < sorted.length; i++) {
                    if (sorted[i] - sorted[i - 1] > 5) diffs.push(sorted[i] - sorted[i - 1]);
                }
                if (!diffs.length) return 0;
                let minD = Math.min(...diffs);
                for (let k = 1; k <= 10; k++) {
                    let cand = minD / k;
                    if (cand < 8) break;
                    if (diffs.every(d => Math.abs(d - Math.round(d / cand) * cand) < 2)) return cand;
                }
                return minD;
            }

            let step = calcStep(rects.map(r => r.cx)) || calcStep(textEls.map(t => parseFloat(t.getAttribute('x'))));
            let bbox = paperEl.getBBox();
            let width = Math.round(bbox.width / step);
            let height = Math.round(bbox.height / step);
            let originX = bbox.x + (bbox.width - width * step) / 2;
            let originY = bbox.y + (bbox.height - height * step) / 2;

            let hasFill = Array.from({length: height}, () => Array(width).fill(false));
            rects.forEach(({cx, cy}) => {
                let c = Math.floor((cx - originX) / step);
                let r = Math.floor((cy - originY) / step);
                if (r >= 0 && r < height && c >= 0 && c < width) hasFill[r][c] = true;
            });

            let clueMap = Array.from({length: height}, () => Array(width).fill(null));
            let sampleClueCoord = null;

            textEls.forEach(t => {
                let num = parseInt(t.textContent.trim(), 10);
                if (isNaN(num)) return;
                let x = parseFloat(t.getAttribute('x'));
                let y = parseFloat(t.getAttribute('y'));
                let c = Math.floor((x - originX) / step);
                let r = Math.floor((y - originY) / step);
                if (r < 0 || r >= height || c < 0 || c >= width) return;

                if (!clueMap[r][c]) clueMap[r][c] = [0, 0];
                sampleClueCoord = [r, c];

                let cellCx = originX + (c + 0.5) * step;
                let cellCy = originY + (r + 0.5) * step;
                if ((x - cellCx) > (y - cellCy)) {
                    clueMap[r][c][1] = num;
                } else {
                    clueMap[r][c][0] = num;
                }
            });

            let fillIsBlack = sampleClueCoord ? hasFill[sampleClueCoord[0]][sampleClueCoord[1]] : true;
            let grid = [];
            for (let r = 0; r < height; r++) {
                let row = [];
                for (let c = 0; c < width; c++) {
                    if (clueMap[r][c] !== null) {
                        row.push(clueMap[r][c]);
                    } else if ((fillIsBlack && hasFill[r][c]) || (!fillIsBlack && !hasFill[r][c])) {
                        row.push(null);
                    } else {
                        row.push(0);
                    }
                }
                grid.push(row);
            }

            return { height: height, width: width, grid: grid };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: 高 {data['height']} x 宽 {data['width']}")
        return data["height"], data["width"], data["grid"]

def show_kakuro(grid):
    """
    数和 (Kakuro) 升级版可视化看板
    - 保留暗黑高对比度线索配色，放大 40x40 大盘可读性
    - 支持屏幕自适应防爆框 + 鼠标任意键拖拽平移 + 滚轮滑动
    """
    height = len(grid)
    width = len(grid[0])

    root = tk.Tk()
    root.title(f"Kakuro Solver ({height}x{width}) - [鼠标按住可拖拽画布]")

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    max_dim = max(height, width)
    cell_size = max(28, min(48, 820 // max_dim))
    margin = 20

    total_w = margin * 2 + cell_size * width
    total_h = margin * 2 + cell_size * height

    view_w = min(total_w + 30, int(screen_w * 0.85))
    view_h = min(total_h + 30, int(screen_h * 0.85))
    root.geometry(f"{view_w}x{view_h}+{(screen_w - view_w)//2}+{(screen_h - view_h)//2}")

    frame = tk.Frame(root)
    frame.pack(fill=tk.BOTH, expand=True)

    canvas = tk.Canvas(frame, bg="#111111", scrollregion=(0, 0, total_w, total_h))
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
    canvas.bind("<Shift-MouseWheel>", lambda e: canvas.xview_scroll(int(-1 * (e.delta / 120)), "units"))

    main_font = ("Consolas", max(10, int(cell_size * 0.54)), "bold")
    clue_font = ("Arial", max(7, int(cell_size * 0.30)), "bold")

    for r in range(height):
        for c in range(width):
            x1 = margin + c * cell_size
            y1 = margin + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            cell = grid[r][c]

            if cell is None:
                canvas.create_rectangle(x1, y1, x2, y2, fill="#181818", outline="#2A2A2A", width=1)
            elif isinstance(cell, (list, tuple)):
                v_clue, h_clue = cell[0], cell[1]
                canvas.create_rectangle(x1, y1, x2, y2, fill="#2B2B36", outline="#3C3C48", width=1)
                canvas.create_line(x1, y1, x2, y2, fill="#555566", width=1)

                if v_clue > 0:
                    canvas.create_text(
                        x1 + cell_size * 0.28, y1 + cell_size * 0.72,
                        text=str(v_clue), fill="#FFAA33", font=clue_font
                    )
                if h_clue > 0:
                    canvas.create_text(
                        x1 + cell_size * 0.72, y1 + cell_size * 0.28,
                        text=str(h_clue), fill="#44DD66", font=clue_font
                    )
            else:
                canvas.create_rectangle(x1, y1, x2, y2, fill="#FFFFFF", outline="#777777", width=1)
                if cell > 0:
                    canvas.create_text(
                        (x1 + x2) / 2, (y1 + y2) / 2,
                        text=str(cell), fill="#0033CC", font=main_font
                    )

    root.mainloop()


#如果是常规尺寸，请仍手动使用抓取器并粘贴到下方，并将下方的自动抓取器注释掉
height = 8
width = 8
grid = [[None,[3,0],[24,0],None,[11,0],[22,0],None,None],[[0,7],0,0,[0,3],0,0,[3,0],None],[[0,4],0,0,[11,14],0,0,0,None],[None,[10,16],0,0,0,0,0,None],[[0,17],0,0,0,0,0,[4,0],None],[[0,8],0,0,0,[0,5],0,0,None],[None,[0,8],0,0,[0,6],0,0,None],[None,None,None,None,None,None,None,None]]

#
#如果是每日/周/月挑战，用这个
height, width, grid = fetch_kakuro("https://cn.puzzle-kakuro.com/?size=17")

#生成超雷霆Plus版四库全书Pro Max
biglist={}#(行/列格子数,和):((所有可能的排列，预计最多9!项，在key为(9,45)时取到))
for n in range(1,10):
    for s in range(int(n*(n+1)/2),int(n*(19-n)/2)+1):
        biglist[(n,s)]=[]
    for p in permutations(range(1, 10), n):
        biglist[(n,sum(p))].append(p)

#把提示降维成谁几个加起来等于几，无论横竖
task=[]
#先横
for i in range(height):
    for j in range(width):
        cell = grid[i][j]
        if isinstance(cell, list) and cell[1] > 0:
            cells=[]
            now_j=j+1
            #向右扫描
            while now_j < width and grid[i][now_j] == 0:
                cells.append((i, now_j))
                now_j += 1
            task.append([cells,cell[1]])
#后竖
for i in range(height):
    for j in range(width):
        cell = grid[i][j]
        if isinstance(cell, list) and cell[0] > 0:
            cells=[]
            now_i=i+1
            #向下扫描
            while now_i < height and grid[now_i][j] == 0:
                cells.append((now_i, j))
                now_i += 1
            task.append([cells,cell[0]])

#依旧候选数，但这次不同
candidates={}
for i in range(height):
    for j in range(width):
        cell = grid[i][j]
        if cell==0:
            candidates[(i,j)]=[1,2,3,4,5,6,7,8,9]

#开始筛选！
effect=1
while effect>0:
    effect=0
    for i in task[:]:#task:[[坐标元组],总和];加[:]防止遍历跳过
        #挂载相应的四库全书
        possibility=biglist[(len(i[0]),i[1])]
        for j in range(len(i[0])):#这一行/列的剩余个数
            possibility = [a for a in possibility if a[j] in candidates[i[0][j]]]
        for j in range(len(i[0])):
            if grid[i[0][j][0]][i[0][j][1]]!=0:
                continue
            values_at_j = {p[j] for p in possibility}
            for n in range(1,10):
                if (n in candidates[i[0][j]]) and (n not in values_at_j):#只需要统计都不出现，因为“只出现”会淘汰其他候选，从而通过唯一候选出数
                    effect+=1
                    candidates[i[0][j]].remove(n)
        dellist=[]
        for j in i[0]:
            if len(candidates[j])==1:
                result=candidates[j][0]
                grid[j[0]][j[1]]=result
                dellist.append(j)
        #重点！直接对task进行删减！
        for j in dellist:
            i[0].remove(j)
            i[1]-=candidates[j][0]
            
            #把有关条带删除
            for rem in i[0]:
                if candidates[j][0] in candidates[rem]:
                    print('你真是粗心')
                    candidates[rem].remove(candidates[j][0])
            
        if not i[0]:#你没用了，再见
            task.remove(i)

# 在你求解结束后直接调用：
show_kakuro(grid)