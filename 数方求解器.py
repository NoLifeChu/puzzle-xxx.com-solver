from playwright.sync_api import sync_playwright
from itertools import product
import tkinter as tk

def fetch_shikaku(url="https://www.puzzle-shikaku.com/"):
    """
    新版数方无头抓取器（适配 pz-board SVG 引擎）
    返回 (width, height, grid)
    """
    print(f"正在后台抓取数方: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-text-given text")

        data = page.evaluate("""() => {
            let paperEl = document.querySelector('.pz-l-paper');
            let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

            let items = textEls.map(t => ({
                x: parseFloat(t.getAttribute('x')),
                y: parseFloat(t.getAttribute('y')),
                num: parseInt(t.textContent.trim(), 10)
            })).filter(it => !isNaN(it.x) && !isNaN(it.y) && !isNaN(it.num));

            function calcStep(coords) {
                let sorted = Array.from(new Set(coords.map(v => Math.round(v * 10) / 10))).sort((a, b) => a - b);
                let diffs = [];
                for (let i = 1; i < sorted.length; i++) {
                    if (sorted[i] - sorted[i - 1] > 5) diffs.push(sorted[i] - sorted[i - 1]);
                }
                if (!diffs.length) return 0;
                let minD = Math.min(...diffs);
                for (let k = 1; k <= 20; k++) {
                    let cand = minD / k;
                    if (cand < 8) break;
                    if (diffs.every(d => Math.abs(d - Math.round(d / cand) * cand) < 2)) return cand;
                }
                return minD;
            }

            let step = calcStep(items.map(it => it.x)) || calcStep(items.map(it => it.y));
            let bbox = paperEl.getBBox();
            let width = Math.round(bbox.width / step);
            let height = Math.round(bbox.height / step);
            let originX = bbox.x + (bbox.width - width * step) / 2;
            let originY = bbox.y + (bbox.height - height * step) / 2;

            let grid = Array.from({length: height}, () => Array(width).fill(null));
            items.forEach(({x, y, num}) => {
                let c = Math.floor((x - originX) / step);
                let r = Math.floor((y - originY) / step);
                if (r >= 0 && r < height && c >= 0 && c < width) grid[r][c] = num;
            });

            return { width, height, grid };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: 宽 {data['width']} x 高 {data['height']}")
        return data["width"], data["height"], data["grid"]

def show_shikaku(width, height, grid, number):
    """
    数方 (Shikaku) 面向对象可视化器
    :param width: 棋盘宽度（列数）
    :param height: 棋盘高度（行数）
    :param grid: 2D 矩阵，元素为 None 或 区块类的实例引用
    :param number: 包含所有区块实例的列表 list[Block]，每个实例需具备 .area, .start, .location
    """
    root = tk.Tk()
    root.title(f"Shikaku OOP Solver Visualization ({width}x{height}) - [按住鼠标任意键可自由拖动画布]")

    # 1. 屏幕分辨率防爆屏自适应
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    cell_size = max(22, min(42, 780 // max(width, height)))
    margin_x = 40
    margin_y = 40

    total_w = margin_x * 2 + cell_size * width
    total_h = margin_y * 2 + cell_size * height

    view_w = min(total_w + 30, int(screen_w * 0.85))
    view_h = min(total_h + 30, int(screen_h * 0.85))
    root.geometry(f"{view_w}x{view_h}+{(screen_w - view_w)//2}+{(screen_h - view_h)//2}")

    # 2. 创建带漫游平移能力的画布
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
    canvas.bind("<Shift-MouseWheel>", lambda e: canvas.xview_scroll(int(-1 * (e.delta / 120)), "units"))

    # 先画出棋盘白色底框
    board_x1, board_y1 = margin_x, margin_y
    board_x2, board_y2 = margin_x + width * cell_size, margin_y + height * cell_size
    canvas.create_rectangle(board_x1, board_y1, board_x2, board_y2, fill="#FFFFFF", outline="")

    # 3. 绘制每个格子的进度状态底色
    for r in range(height):
        for c in range(width):
            x1 = margin_x + c * cell_size
            y1 = margin_y + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            block = grid[r][c]
            if block is None:
                bg = "#EAEAEA"  # 未被任何块认领：浅灰
            else:
                cur_area = S(block)
                
                if cur_area < block.area:
                    bg = "#E3F2FD"  # 正在扩张中的半成品块：淡蓝提示
                elif cur_area == block.area:
                    bg = "#FFFFFF"  # 已完全达标：纯净白色
                else:
                    bg = "#FFCDD2"  # 面积超标报错警示：淡红

            canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline="")

    # 4. 绘制内部虚线网眼与交界处的小黑点 (还原截图极简质感)
    for r in range(1, height):
        y = margin_y + r * cell_size
        canvas.create_line(board_x1, y, board_x2, y, fill="#CCCCCC", dash=(2, 3), width=1)
    for c in range(1, width):
        x = margin_x + c * cell_size
        canvas.create_line(x, board_y1, x, board_y2, fill="#CCCCCC", dash=(2, 3), width=1)

    dot_r = max(1, cell_size // 18)
    for r in range(1, height):
        for c in range(1, width):
            px = margin_x + c * cell_size
            py = margin_y + r * cell_size
            canvas.create_rectangle(px - dot_r, py - dot_r, px + dot_r, py + dot_r, fill="#333333", outline="")

    # 5. 核心：通过对象引用对比 (is not)，绘制精确的粗黑区块边界！
    BORDER_W = max(2, cell_size // 12)
    for r in range(height):
        for c in range(width):
            curr = grid[r][c]
            x1 = margin_x + c * cell_size
            y1 = margin_y + r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            # 检查右边边界（如果右边格子属于不同实例，画粗黑竖线）
            if c + 1 < width and (curr is not grid[r][c + 1]):
                canvas.create_line(x2, y1, x2, y2, fill="#000000", width=BORDER_W, capstyle=tk.PROJECTING)

            # 检查下边边界（如果下边格子属于不同实例，画粗黑横线）
            if r + 1 < height and (curr is not grid[r + 1][c]):
                canvas.create_line(x1, y2, x2, y2, fill="#000000", width=BORDER_W, capstyle=tk.PROJECTING)

    # 最外围加粗边框
    canvas.create_rectangle(board_x1, board_y1, board_x2, board_y2, outline="#000000", width=BORDER_W + 1)

    # 6. 遍历所有 Block 实例，在 .start 位置居中打印 .area 数字
    font_num = ("Arial", max(8, int(cell_size * 0.42)), "bold")
    for block in number:
        sr, sc = block.start
        cx = margin_x + sc * cell_size + cell_size / 2
        cy = margin_y + sr * cell_size + cell_size / 2
        canvas.create_text(cx, cy, text=str(block.area), font=font_num, fill="#000000")

    root.mainloop()

class Grid(list):
    """升级版二维网格：支持 grid[a] 直接访问坐标，其中a为元组"""
    def __getitem__(self, key):
        if isinstance(key, tuple):
            return super().__getitem__(key[0])[key[1]]
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if isinstance(key, tuple):
            super().__getitem__(key[0])[key[1]] = value
        else:
            super().__setitem__(key, value)

class UnknownError(Exception):
    pass

class Block:
    def __init__(self,area:int,location:tuple[int,int]):
        self.area=area
        self.start=location
        self.hw=[]
        for i in range(1,area+1):
            if area%i==0:
                self.hw.append((i,area//i))
        self.steps=[]#从最上面到最下面，每行能跑多少列；将在后续每一轮重新计算
        self.box=[location[0],location[0],location[1],location[1]]#最小包围盒
        self.top=0

    def __repr__(self):
        return str(self.area)

    def cal_steps(self,grid):#计算steps，无返回值，直接生成B.steps
        #基准是中间这行，即y
        self.steps=[]#从最上面到最下面，每行能跑多少列；将在后续每一轮重新计算
        y,x=self.start
        ys=y
        xs,xe=x,x
        while 0<=xs<width and grid[ys][xs] in (None,self):
            xs-=1
        xs+=1
        while 0<=xe<width and grid[ys][xe] in (None,self):
            xe+=1
        xe-=1
        xmin,xmax=xs,xe
        self.steps.append((xs,xe))
        #向上扩充
        ys=y
        while True:
            ys-=1
            if ys<0 or ys>=height or grid[ys][x] not in (None,self):
                break
            xs,xe=x,x
            while xmin<=xs<width and grid[ys][xs] in (None,self):
                xs-=1
            xs+=1
            while 0<=xe<=xmax and grid[ys][xe] in (None,self):
                xe+=1
            xe-=1
            xmin,xmax=xs,xe
            self.steps.append((xs,xe))
        self.top=ys+1
        self.steps.reverse()#神来之笔
        xmin,xmax=self.steps[-1]
        ys=y
        while True:
            ys+=1
            if ys<0 or ys>=height or grid[ys][x] not in (None,self):
                break
            xs,xe=x,x
            while xmin<=xs<width and grid[ys][xs] in (None,self):
                xs-=1
            xs+=1
            while 0<=xe<=xmax and grid[ys][xe] in (None,self):
                xe+=1
            xe-=1
            xmin,xmax=xs,xe
            self.steps.append((xs,xe))

    def Sikuquanshu(self,grid,only_grid,open:bool=True):#这个块想要成立，就必须占领哪些格；副作用是修改only_grid
        bigdict=[0,height-1,0,width-1]#怀旧服了属于是，这里代表的是公共矩形的交集的y上下、x左右，本质还是四库全书，但实现上已经和以前的没关系了
        reachable=[(width,-1)]*height#最终的可达范围也一定是凸的
        for h,w in self.hw.copy():#每种形状
            #从最上面一行开始往下遍历，看是否满足
            success=0
            for i in range(0,len(self.steps)-h+1):#第i到i+h-1行
                if self.top+i>self.box[0] or self.top+i+h-1<self.box[1]:
                    continue
                w_min=max([self.steps[i][0],self.steps[i+h-1][0],self.box[3]-w+1])
                w_max=min([self.steps[i][1],self.steps[i+h-1][1],self.box[2]+w-1])
                w_allowed=w_max-w_min+1
                if w<=w_allowed:
                    success+=1
                    bigdict=[max(bigdict[0],self.top+i),min(bigdict[1],self.top+i+h-1),max(bigdict[2],w_min+(w_allowed-w)),min(bigdict[3],w_max-(w_allowed-w))]
                    for c in range(self.top+i,self.top+i+h):
                        reachable[c]=(min(reachable[c][0],w_min),max(reachable[c][1],w_max))
            if success==0:
                self.hw.remove((h,w))
        if bigdict[0]>bigdict[1] or bigdict[2]>bigdict[3]:
            print(f'{bigdict}有问题！')
        elif S(bigdict)>S(self) and open:
            #print(self.box,bigdict)
            self.box=bigdict
            for hyw in range(self.box[0],self.box[1]+1):#更新grid
                grid[hyw][self.box[2]:self.box[3]+1]=[self]*(self.box[3]-self.box[2]+1)
        for r in range(height):
            if reachable[r]!=(width,-1):
                xs,xe=reachable[r]
                for c in range(xs,xe+1):
                    if grid[r][c] is self:
                        only_grid[r][c]=False
                    elif only_grid[r][c]==None:
                        only_grid[r][c]=self
                    else:
                        only_grid[r][c]=False

    def saver(self,grid,r,c):#有落单的方格需要被拯救
        if self.box[0]>r:
            self.box[0]=r
        elif self.box[1]<r:
            self.box[1]=r
        if self.box[2]>c:
            self.box[2]=c
        elif self.box[3]<c:
            self.box[3]=c
        for hyw in range(self.box[0],self.box[1]+1):#更新grid
            grid[hyw][self.box[2]:self.box[3]+1]=[self]*(self.box[3]-self.box[2]+1)


def S(box:list|Block):
    if isinstance(box,list):
        return (box[1]-box[0]+1)*(box[3]-box[2]+1)
    elif isinstance(box,Block):
        return S(box.box)
    else:
        raise TypeError(f'不支持的类型:{type(box)}')

def count_blank(grid:list[list]):
    result=0
    for a in grid:
        result+=a.count(None)
    return result

#数据区

width = 30
height = 30
grid = [[None,None,None,None,None,None,10,None,None,None,None,None,130,None,None,None,None,None,None,None,3,None,None,None,None,2,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,2,None,2,7,None,None,None],[None,None,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,18,None,None],[None,None,None,None,None,None,None,2,None,8,None,None,None,None,None,None,None,None,None,None,9,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None],[None,None,None,None,None,None,49,None,15,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,6,None],[None,None,None,None,7,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,7,3,None,None,None,None,None,None,3],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,30,None,None,None,None,None],[4,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,24,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,16,None,None,None,None,None,None,None,None,None,None,3,None,2,2,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,19,None,None,None,None,None,None,None,2,None,None,None,13,None,None,None,24],[None,None,None,None,None,None,None,None,4,None,2,2,None,None,None,None,None,20,None,None,None,None,None,None,None,None,3,None,2,None],[None,8,None,None,None,2,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,5,None,None,None,None],[None,None,None,9,None,None,6,None,None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,95,None],[None,9,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,2,2,3,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,28,None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,20,None,None,None,None,None,2],[None,None,6,None,None,None,None,None,16,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[2,4,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None,10,2,4,None,None,None,16,None,None],[None,6,None,2,None,None,None,None,None,None,None,None,None,None,None,2,2,None,None,None,None,None,None,None,6,None,None,None,None,None],[None,None,None,2,None,None,None,None,None,None,None,None,36,None,None,None,3,6,None,None,None,None,None,None,2,None,None,None,None,None],[None,None,5,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None],[None,None,None,None,5,None,4,None,None,None,None,5,None,None,None,None,None,None,None,26,None,None,None,None,None,None,None,2,None,None],[None,10,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,19,None,None,3]]

width = 30
height = 30
grid = [[None,None,None,None,None,None,None,None,9,None,None,None,4,2,2,None,None,None,None,None,None,None,None,None,3,None,None,None,3,None],[None,2,None,None,None,None,None,None,7,None,2,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,2,2],[None,None,None,None,None,None,None,None,None,None,None,14,None,None,2,None,8,None,35,None,None,None,8,5,None,8,None,2,None,None],[None,None,15,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,2,None,6,None,None,3],[None,None,None,None,None,None,None,None,None,26,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,6,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None],[None,None,2,None,None,2,None,None,None,None,None,6,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,2,None,None,None,3,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,5,None,2,None,4,None,24,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,50,None,None,None,None,None,None,None,None,None,None,6,None,4,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,8,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,4,None,None,None,None,None,None,None,None,None,None,2,None,2,None,None,None,None,None,None,None,None,None],[18,None,3,6,None,None,4,None,None,None,2,14,10,None,None,None,None,None,9,None,None,None,None,None,None,None,None,None,None,None],[2,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,70,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None],[2,None,None,10,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[2,None,18,None,None,None,None,None,None,None,None,None,14,84,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,104,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,8,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,76],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None],[None,None,None,6,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,2,None],[None,None,6,None,None,None,12,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None],[None,None,3,None,None,None,None,2,2,3,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,2,None,None],[None,None,3,None,None,None,None,None,None,None,8,None,None,None,None,None,None,None,None,None,None,None,None,None,10,None,None,None,None,4],[None,None,None,4,3,None,None,2,None,None,None,None,None,None,None,None,None,2,2,None,None,None,None,11,None,None,None,None,None,None]]

width = 30
height = 40
grid = [[None,None,None,None,None,None,None,None,None,None,3,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,8,None],[None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,None,120,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3],[5,None,None,None,None,None,None,None,None,16,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,5],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,56,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[2,None,None,None,None,None,None,None,None,None,None,2,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,2,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,52,None,None,None,None,None,None,None,None,None],[None,None,None,3,None,None,2,None,3,None,None,4,None,None,None,2,None,3,None,None,8,None,None,None,None,None,None,6,4,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,32,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,15,None,None,None,None,None,None,2,None],[9,None,None,None,None,None,None,None,7,None,2,None,4,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,9,None],[None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,2,2,None,6,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,32,None,None,None,None,None,None],[3,None,None,None,None,None,4,None,None,None,None,None,None,None,60,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,2,None,None,None,None,None,24,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2],[5,None,None,None,None,3,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,7,None,None,None,None,None,None],[None,None,None,None,42,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,2,2,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,65,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,19,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,4,12,None,None,24,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None,None,None,None],[2,None,None,None,None,None,None,None,None,None,3,None,None,5,None,None,6,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,18,None,None,None,None,None,None,None,None],[2,None,None,None,None,None,6,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,6,None,None,2],[None,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[3,None,None,None,None,None,None,None,4,None,None,None,None,None,None,None,None,None,68,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,12,None,None,None],[None,None,None,None,None,None,None,None,2,None,None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[4,35,2,None,None,None,6,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,39,None,None,None,None,None,None],[None,None,None,None,None,None,None,11,None,None,12,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,36,None,None,None],[None,None,4,None,None,None,None,None,None,None,None,None,2,None,4,None,None,None,12,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,2,None,None,None,20,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,10,None,None,None,None],[95,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,6,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,6,None,None,None,None,None,None,None,None]]

width = 40
height = 50
grid = [[None,2,None,None,None,None,None,None,None,None,None,None,None,None,2,None,21,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,19,None,None,None,None,None,None,None,None,None,12,None,None,7],[None,None,8,None,None,None,None,None,None,None,55,None,None,None,None,None,None,16,None,None,None,None,None,None,2,None,12,None,None,None,None,None,None,4,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,5,None,None,None,6,None,None,None,None,7,None,None,None,3,2,None,None,15,None,5,None,None],[18,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,8,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,5,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,116,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,5,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2],[None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,30,None,None,None,None,None,None,4,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,124,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,3,None,4,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,32,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,2,None,None,None],[None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,23,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None],[None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None,None,None,4,2,2,None,3,None,None,None,None,None,None,51,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,20,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,6,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,10,None,None,None,4,None,None,None,None,None,None,None,None,None,36,None,None,None,None,None],[None,18,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,2,None,4,None,18,None,None,None,None,None,None,None,None,None],[None,None,None,8,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,10,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None],[10,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,5,5,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,150,None,None,None,None,None,None,None,None,None,None,None,4,3,None,None,None,None,None,42,None,None,None,None,None,None],[None,None,None,None,3,None,None,2,2,None,None,None,None,None,None,None,None,None,None,3,None,None,28,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,3,3,None,None,None,None,2,None,2,None,None,None,None,None,None,None,16,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,3,None,10,None],[None,None,None,None,None,9,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,10,None,None,None,None,None,None,None,None],[None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,13,None,None,None,None],[None,None,None,28,None,None,None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[12,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,5,None,None],[None,2,None,None,None,None,None,None,9,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,5,None,None,None,None,2],[None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,11,None,None,None,None,None,None,None,None],[5,None,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,57,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,323,None,None,None,None,None,None,None,None,None,8],[None,None,None,3,None,None,None,None,5,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,39,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,7,12,5,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,3,None,None,None,None],[8,None,None,None,32,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,4],[None,None,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,36,None,None,None,None,None,None],[None,None,None,None,8,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,16,None,None,None,None,None,None,4,None,None,None,None,None,None,None,4,None],[2,None,None,None,None,None,None,None,5,None,None,None,None,None,None,5,None,None,None,None,None,None,None,None,None,None,None,22,None,None,None,None,None,None,None,None,None,None,None,3],[None,None,None,None,None,None,None,None,None,18,None,None,None,None,None,None,None,None,None,None,None,None,None,5,None,7,None,None,None,None,None,None,None,None,3,2,None,None,6,None],[2,4,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,4,2,None,None,None,None,None],[None,2,None,None,60,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,5]]

#width,height,grid=fetch_shikaku('https://cn.puzzle-shikaku.com/?size=7')


width = 30
height = 40
grid = [[None,None,3,None,None,None,None,None,None,2,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,16,None,3,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,24,None,None,None,None,6,None,None,None,None,None,None,None,None,None,None,6,16,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,32,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,5,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,3,None,4,None,None,None,None,None,None,None,None,None,None,2,None,2,None,None,None,None,None],[None,24,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None,None],[None,None,None,None,None,None,3,None,None,10,None,None,None,None,None,None,None,12,None,None,None,3,None,None,None,None,None,None,None,None],[9,None,None,None,None,None,None,None,None,None,None,None,None,None,None,5,None,None,6,None,None,None,None,None,None,None,None,None,None,None],[3,None,None,3,None,None,None,None,None,None,None,None,None,3,None,None,5,None,None,3,4,None,None,None,None,None,None,None,None,None],[None,None,4,None,18,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,8,None,None,None,2,2,None,None,10,110,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None],[3,None,18,None,None,None,None,None,None,None,None,None,None,None,None,12,13,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,8,None,None,6,None,None,None,None,None],[2,None,None,None,None,None,None,None,None,None,None,None,None,None,27,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,17,None,None,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,2,14,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[12,2,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,5,None,None],[None,None,2,None,None,None,None,None,None,None,None,None,None,None,None,None,None,52,None,None,None,None,None,None,3,None,None,None,2,None],[None,None,None,None,None,None,None,None,None,136,None,None,None,None,None,None,None,None,None,None,None,None,None,None,6,None,None,None,None,None],[None,None,None,None,None,None,4,None,None,None,None,None,None,None,None,None,None,None,4,None,None,None,None,None,None,None,None,8,None,5],[None,None,None,None,None,3,8,2,None,None,None,None,None,None,None,None,None,None,None,None,2,7,None,None,None,24,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],[None,None,None,7,None,None,None,2,2,None,None,None,None,None,None,None,None,None,12,None,None,None,None,None,None,None,None,None,None,5],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,22,None,None,None,None,None,None],[2,None,None,None,None,None,None,None,None,None,None,None,72,None,None,None,None,None,None,6,None,4,12,None,2,None,None,None,None,None],[None,None,None,None,14,None,None,None,None,None,None,None,None,None,None,None,None,None,3,None,None,None,None,None,None,None,None,None,None,None],[2,18,None,None,None,None,None,8,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,4,None,None,None],[3,None,None,None,None,None,None,None,None,None,None,None,12,None,None,None,None,None,None,2,None,None,None,None,None,None,None,None,None,None],[None,4,None,None,None,None,3,None,None,None,None,None,None,None,14,None,None,None,None,None,None,None,None,None,12,None,None,None,None,None],[5,None,None,None,None,None,None,None,None,None,60,None,None,None,None,None,10,None,None,None,None,2,None,None,None,None,12,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,2,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,6,None,3,None,2,2,None,None,None,None],[None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,2,6,None,None,4,None,None,4,None,None,None],[3,None,None,8,None,None,None,None,None,None,None,5,None,None,None,None,None,6,None,None,None,None,None,None,None,None,None,5,None,None]]

grid=Grid(grid)
number:list[Block]=[]
for i,j in product(range(height),range(width)):
    if isinstance(grid[i][j],int):
        qwe=Block(grid[i][j],(i,j))
        number.append(qwe)
        grid[i][j]=qwe

now=count_blank(grid)
last=now+1
print(now)
while now<last:
    last=now
    only_grid=Grid([[None]*width for _ in range(height)])
    for B in number:#面向块的拓展
        if S(B)==B.area:#满了
            continue
        B.cal_steps(grid)#初始化Block.steps
        B.hw=[i for i in B.hw if i[0]<=len(B.steps)]
        B.Sikuquanshu(grid,only_grid)#四库全书！
    for r,c in product(range(height),range(width)):
        b=only_grid[r][c]
        if isinstance(b,Block):
            b.saver(grid,r,c)

    now=count_blank(grid)
    print(now)

show_shikaku(width, height, grid, number)