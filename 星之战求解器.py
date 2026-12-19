from playwright.sync_api import sync_playwright
import tkinter as tk
import math

def fetch_star_battle(url="https://www.puzzle-star-battle.com/"):
    """
    新版星之战无头抓取器（适配 pz-board SVG 引擎）
    返回 (size, stars, regions)
    """
    print(f"正在后台抓取星之战: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)

        # 等待新版 SVG 边界图层渲染完成
        page.wait_for_selector(".pz-l-edge-given path")

        data = page.evaluate("""() => {
            let paperEl = document.querySelector('.pz-l-paper');
            let edgeEl = document.querySelector('.pz-l-edge-given');

            let edgePath = Array.from(edgeEl.querySelectorAll('path')).map(p => p.getAttribute('d') || '').join(' ');
            let regEdge = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*([hvHV])\\s*([\\d.-]+)/g;
            let segments = [];
            let minLen = Infinity;
            let m;

            while ((m = regEdge.exec(edgePath)) !== null) {
                let x = parseFloat(m[1]), y = parseFloat(m[2]), cmd = m[3].toLowerCase(), len = parseFloat(m[4]);
                segments.push({ x, y, cmd, len });
                if (Math.abs(len) > 1 && Math.abs(len) < minLen) {
                    minLen = Math.abs(len);
                }
            }

            let step = minLen;
            if (!isFinite(step) || step <= 0) {
                let xs = Array.from(document.querySelectorAll('.pz-l-labels text'))
                    .map(t => parseFloat(t.getAttribute('x'))).filter(v => !isNaN(v)).sort((a, b) => a - b);
                for (let i = 1; i < xs.length; i++) {
                    if (xs[i] - xs[i - 1] > 10) { step = xs[i] - xs[i - 1]; break; }
                }
            }

            let bbox = paperEl.getBBox();
            let width = Math.round(bbox.width / step);
            let height = Math.round(bbox.height / step);
            let originX = bbox.x + (bbox.width - width * step) / 2;
            let originY = bbox.y + (bbox.height - height * step) / 2;

            let hWall = Array.from({length: height + 1}, () => Array(width).fill(false));
            let vWall = Array.from({length: height}, () => Array(width + 1).fill(false));

            segments.forEach(({ x, y, cmd, len }) => {
                let c0 = Math.round((x - originX) / step);
                let r0 = Math.round((y - originY) / step);
                let cnt = Math.round(Math.abs(len) / step);
                let dir = len >= 0 ? 1 : -1;

                if (cmd === 'h') {
                    for (let k = 0; k < cnt; k++) {
                        let cc = dir > 0 ? c0 + k : c0 - 1 - k;
                        if (r0 >= 0 && r0 <= height && cc >= 0 && cc < width) hWall[r0][cc] = true;
                    }
                } else if (cmd === 'v') {
                    for (let k = 0; k < cnt; k++) {
                        let rr = dir > 0 ? r0 + k : r0 - 1 - k;
                        if (rr >= 0 && rr < height && c0 >= 0 && c0 <= width) vWall[rr][c0] = true;
                    }
                }
            });

            let regions = Array.from({length: height}, () => Array(width).fill(-1));
            let regionId = 0;

            for (let r = 0; r < height; r++) {
                for (let c = 0; c < width; c++) {
                    if (regions[r][c] !== -1) continue;
                    let queue = [[r, c]];
                    regions[r][c] = regionId;

                    while (queue.length > 0) {
                        let [cr, cc] = queue.shift();
                        if (cr + 1 < height && regions[cr + 1][cc] === -1 && !hWall[cr + 1][cc]) {
                            regions[cr + 1][cc] = regionId; queue.push([cr + 1, cc]);
                        }
                        if (cr - 1 >= 0 && regions[cr - 1][cc] === -1 && !hWall[cr][cc]) {
                            regions[cr - 1][cc] = regionId; queue.push([cr - 1, cc]);
                        }
                        if (cc + 1 < width && regions[cr][cc + 1] === -1 && !vWall[cr][cc + 1]) {
                            regions[cr][cc + 1] = regionId; queue.push([cr, cc + 1]);
                        }
                        if (cc - 1 >= 0 && regions[cr][cc - 1] === -1 && !vWall[cr][cc]) {
                            regions[cr][cc - 1] = regionId; queue.push([cr, cc - 1]);
                        }
                    }
                    regionId++;
                }
            }

            let stars = 2;
            let infoEl = document.querySelector('.puzzleInfo');
            if (infoEl) {
                let starMatch = infoEl.innerText.match(/(\\d+)\\s*★|(\\d+)\\s*star/i);
                if (starMatch) stars = parseInt(starMatch[1] || starMatch[2], 10);
            }

            return { size: width, stars: stars, regions: regions };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']} | {data['stars']}★")
        return data["size"], data["stars"], data["regions"]

def show_star_battle(regions, grid):
    """
    星之战高保真可视化窗口:
    - regions: N x N 区域矩阵 (每个格为区域ID)
    - grid: N x N 状态矩阵 (-1 为空, 0 为打叉, 1 为星星)
    """
    size = len(regions)
    root = tk.Tk()
    root.title(f"Star Battle Visualization ({size}x{size})")

    # 根据尺寸自适应格子大小（控制在 750px 左右）
    cell_size = max(24, min(52, 760 // size))
    canvas_w = cell_size * size
    canvas_h = cell_size * size

    canvas = tk.Canvas(root, width=canvas_w, height=canvas_h, bg="#FFFFFF")
    canvas.pack(padx=15, pady=15)

    # 1. 柔和马卡龙区域调色板 (自动循环分配)
    PALETTE = [
        "#FFF2B2",  # 柔黄
        "#D4EBF7",  # 冰蓝
        "#E6D6F5",  # 淡紫
        "#D8F3DC",  # 薄荷绿
        "#FDD7DF",  # 浅樱粉
        "#FFE4C7",  # 杏桃色
        "#D7EEEC",  # 水绿
        "#F0E6D2"   # 浅米色
    ]

    # 绘制基础区域底色与细网格
    for r in range(size):
        for c in range(size):
            x1 = c * cell_size
            y1 = r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            reg_id = regions[r][c]
            bg = PALETTE[reg_id % len(PALETTE)]
            canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline="#000000", width=1)

    # 2. 数学绘制黄金比例五角星 ⭐
    def draw_star(cx, cy, R):
        r_in = R * 0.42  # 黄金比例内凹半径
        points = []
        for i in range(10):
            angle = -math.pi / 2 + i * math.pi / 5
            radius = R if i % 2 == 0 else r_in
            points.extend([
                cx + radius * math.cos(angle),
                cy + radius * math.sin(angle)
            ])
        canvas.create_polygon(points, fill="#FFC800", outline="#B8860B", width=2)

    # 绘制打叉 ❌ (灰色细准星)
    def draw_cross(cx, cy, d):
        canvas.create_line(cx - d, cy - d, cx + d, cy + d, fill="#888888", width=2)
        canvas.create_line(cx - d, cy + d, cx + d, cy - d, fill="#888888", width=2)

    # 绘制盘面符号状态
    for r in range(size):
        for c in range(size):
            val = grid[r][c]
            cx = c * cell_size + cell_size / 2
            cy = r * cell_size + cell_size / 2

            if val == 1:
                draw_star(cx, cy, cell_size * 0.36)
            elif val == 0:
                draw_cross(cx, cy, cell_size * 0.18)

    # 3. 终层绘制：加粗区域黑边界 (置顶图层，保证边缘极其锋利)
    thick_w = 3.5
    for r in range(size):
        for c in range(size):
            x1 = c * cell_size
            y1 = r * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size
            reg = regions[r][c]

            # 上边界
            if r == 0 or regions[r - 1][c] != reg:
                canvas.create_line(x1, y1, x2, y1, fill="#1A1A1A", width=thick_w, capstyle=tk.PROJECTING)
            # 下边界
            if r == size - 1 or regions[r + 1][c] != reg:
                canvas.create_line(x1, y2, x2, y2, fill="#1A1A1A", width=thick_w, capstyle=tk.PROJECTING)
            # 左边界
            if c == 0 or regions[r][c - 1] != reg:
                canvas.create_line(x1, y1, x1, y2, fill="#1A1A1A", width=thick_w, capstyle=tk.PROJECTING)
            # 右边界
            if c == size - 1 or regions[r][c + 1] != reg:
                canvas.create_line(x2, y1, x2, y2, fill="#1A1A1A", width=thick_w, capstyle=tk.PROJECTING)

    root.mainloop()

def find_neigh(left_aim,location,egnar):
    result=[]
    for i in egnar:
        if location[0]+i[0]>=0 and location[0]+i[0]<size and location[1]+i[1]>=0 and location[1]+i[1]<size:
            if (location[0]+i[0],location[1]+i[1]) in left_aim:
                result.append((location[0]+i[0],location[1]+i[1]))
    return result

def divide(aim,parts):
    left_aim=aim[:]
    result=[]
    while True:
        divide_effect=1
        while divide_effect>0:
            divide_effect=0
            for i in left_aim:#先处理最能贪心的一种
                empty=[]
                for j in ([(-1,-1),(0,-1),(1,-1)],[(1,-1),(1,0),(1,1)],[(1,1),(0,1),(-1,1)],[(-1,1),(-1,0),(-1,-1)]):
                    empty.append(find_neigh(left_aim,i,j))
                if not (empty[0] or empty[1]):
                    tian=[(-1,1),(-1,0),(0,1),(0,0)]
                elif not (empty[1] or empty[2]):
                    tian=[(-1,-1),(-1,0),(0,-1),(0,0)]
                elif not (empty[2] or empty[3]):
                    tian=[(1,-1),(1,0),(0,-1),(0,0)]
                elif not (empty[3] or empty[0]):
                    tian=[(1,1),(1,0),(0,1),(0,0)]
                else:
                    continue
                part=[]
                for k in tian:
                    if i[0]+k[0]>=0 and i[0]+k[0]<size and i[1]+k[1]>=0 and i[1]+k[1]<size:
                        if (i[0]+k[0],i[1]+k[1]) in left_aim :
                            part.append((i[0]+k[0],i[1]+k[1]))
                            left_aim.remove((i[0]+k[0],i[1]+k[1]))
                            divide_effect+=1
                result.append(part)
        if not left_aim:
            if len(result)==parts:
                return result
            else:
                return []
        else:
            #处理更不贪心的情况,找出一个就收手去尝试更能贪心的
            for i in left_aim[:]:#先处理最能贪心的一种
                empty=[]
                for j in ([(-1,-1),(0,-1),(1,-1)],[(1,-1),(1,0),(1,1)],[(1,1),(0,1),(-1,1)],[(-1,1),(-1,0),(-1,-1)]):
                    empty.append(find_neigh(left_aim,i,j))
                if not empty[0]:
                    tian=[(-1,1),(-1,0),(0,1),(0,0)]
                elif not empty[1]:
                    tian=[(-1,-1),(-1,0),(0,-1),(0,0)]
                elif not empty[2]:
                    tian=[(1,-1),(1,0),(0,-1),(0,0)]
                elif not empty[3]:
                    tian=[(1,1),(1,0),(0,1),(0,0)]
                else:
                    continue
                part=[]
                for k in tian:
                    if i[0]+k[0]>=0 and i[0]+k[0]<size and i[1]+k[1]>=0 and i[1]+k[1]<size:
                        if (i[0]+k[0],i[1]+k[1]) in left_aim :
                            part.append((i[0]+k[0],i[1]+k[1]))
                            left_aim.remove((i[0]+k[0],i[1]+k[1]))
                            divide_effect+=1
                result.append(part)
                break

def tian_cover(pair,tian):
    tian_location=[]
    delta=0
    for i in tian:
        if pair[0][0]+i[0]>=0 and pair[0][0]+i[0]<size and pair[0][1]+i[1]>=0 and pair[0][1]+i[1]<size:
            tian_location.append((pair[0][0]+i[0],pair[0][1]+i[1]))
    for i in pair:
        if i not in tian_location:
            return delta
    for i in tian_location:
        if i not in pair:
            if grid[i[0]][i[1]]==-1:
                grid[i[0]][i[1]]=0
                delta+=1
    return delta


def pairs_divide(aim,left_stars):
    involved_pairs=[]
    result=[]
    for i in pairs: 
        if set(i) & set(aim) == set(i):
            involved_pairs.append(i)
    real_pairs=[]
    involved_grids=set()
    for i in involved_pairs:
        if not set(i) & involved_grids:
            real_pairs.append(i)
            involved_grids=involved_grids | set(i)
    if len(real_pairs) == left_stars:
        for i in aim:
            if i not in involved_grids:
                result.append(i)
  
    if result:
        for j in result:
            grid[j[0]][j[1]]=0
        return 1
    return 0


#简单的谜题
size = 17
stars = 4
regions = [[0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1],[0,0,0,0,0,0,2,0,3,3,3,3,3,1,1,4,1],[5,5,5,5,5,2,2,2,3,2,3,1,1,1,4,4,1],[5,6,5,2,2,2,2,2,2,2,3,3,3,1,4,4,4],[5,6,2,2,2,2,2,2,2,2,7,7,1,1,4,4,4],[5,6,6,2,2,2,2,2,2,2,7,7,1,1,4,4,4],[8,6,6,6,2,6,2,6,2,7,7,7,1,1,4,4,4],[8,8,8,6,6,6,6,6,2,7,7,7,7,7,4,4,4],[9,9,8,8,8,8,8,10,11,7,7,7,12,7,7,4,4],[9,9,8,10,8,10,10,10,11,11,11,7,12,12,13,13,13],[9,9,9,10,10,10,10,11,11,14,11,14,14,12,12,13,13],[9,9,15,15,10,10,11,11,10,14,14,14,13,12,13,13,13],[9,9,9,15,9,10,10,10,10,10,10,14,13,12,12,12,13],[9,15,15,15,9,10,10,10,10,14,14,14,13,13,13,13,13],[9,9,9,15,9,9,10,16,16,14,16,14,13,13,13,13,13],[9,9,9,15,9,9,16,16,16,16,16,16,16,13,13,13,13],[9,9,9,9,9,9,9,9,16,16,16,16,16,16,13,13,13]]

#中等的谜题
size = 17
stars = 4
regions = [[0,1,1,1,1,1,1,1,1,2,2,2,2,2,3,3,3],[0,1,1,1,1,1,1,1,4,4,4,5,5,2,3,3,3],[0,0,0,1,4,4,4,4,4,4,4,5,5,2,3,3,3],[0,0,0,0,4,4,6,4,4,4,5,5,5,2,3,3,3],[0,0,0,0,4,4,6,4,4,4,4,5,7,7,7,7,3],[0,0,0,0,6,6,6,4,4,5,5,5,7,7,7,7,3],[0,0,8,0,0,0,6,6,6,5,5,5,7,7,7,3,3],[8,0,8,0,0,0,9,9,5,5,5,5,7,7,7,3,3],[8,8,8,8,8,8,9,10,10,5,5,5,5,7,3,3,3],[11,11,9,9,9,9,9,9,10,5,5,5,5,5,12,3,12],[11,9,9,9,9,9,9,10,10,10,10,13,13,13,12,12,12],[11,11,9,9,9,9,9,9,14,14,10,15,13,13,13,12,12],[11,9,9,9,9,9,9,14,14,10,10,15,13,13,13,13,12],[11,11,9,9,9,9,9,14,14,14,15,15,15,13,13,13,12],[11,9,9,9,16,16,16,14,15,15,15,14,13,13,13,13,13],[11,9,16,9,16,14,14,14,14,14,14,14,13,13,13,13,13],[16,16,16,16,16,14,14,14,14,14,14,14,14,13,13,13,13]]

#较难的谜题
size = 17
stars = 4
regions = [[0,0,0,0,0,1,1,1,1,1,2,2,2,3,3,3,3],[0,0,0,0,4,1,1,2,2,2,2,2,2,2,2,3,3],[0,0,0,0,4,1,1,2,1,1,2,2,2,2,2,2,3],[0,0,0,4,4,1,1,1,1,5,5,2,2,2,2,3,3],[0,0,0,4,1,1,1,5,5,5,5,6,6,6,2,2,3],[7,0,7,4,4,4,1,5,5,5,5,6,8,8,2,2,3],[7,7,7,7,7,5,5,5,5,5,5,6,8,8,8,8,8],[7,7,7,7,7,9,9,9,9,5,9,6,10,10,10,8,8],[7,7,7,7,7,9,11,11,9,9,9,6,10,10,10,10,8],[7,7,7,7,7,9,11,12,12,9,9,6,6,6,10,10,8],[7,7,7,7,7,9,11,11,12,12,9,9,6,6,10,10,10],[13,7,11,7,11,9,9,11,14,12,12,12,12,6,10,10,10],[13,7,11,11,11,11,11,11,14,15,15,15,12,10,10,10,10],[13,13,13,11,16,16,11,11,14,15,15,15,12,12,10,10,10],[13,13,16,16,16,16,16,16,14,15,15,15,15,12,12,12,10],[13,13,16,16,16,16,16,14,14,15,15,15,12,12,10,10,10],[13,16,16,16,16,16,14,14,14,15,15,15,15,15,15,15,10]]

#难炸了，根本无法解决的谜题
size = 17
stars = 4
regions = [[0,0,0,1,1,1,1,1,2,2,2,2,2,2,3,3,3],[0,1,1,1,1,1,1,2,2,4,2,4,3,3,3,3,3],[0,1,1,1,1,1,2,2,2,4,4,4,5,5,3,3,3],[0,0,1,6,1,1,2,2,4,4,4,4,4,5,3,3,3],[0,6,6,6,6,1,2,4,4,4,4,4,4,5,5,5,3],[0,6,7,7,2,2,2,7,4,4,4,8,4,5,5,5,9],[0,6,7,7,7,7,7,7,7,8,8,8,8,5,5,5,9],[0,6,6,6,7,7,7,7,7,8,8,8,8,5,9,9,9],[10,10,6,6,6,6,6,7,8,8,8,8,8,9,9,9,9],[10,11,6,11,11,12,12,12,8,8,8,8,13,13,9,9,9],[10,11,11,11,11,12,12,12,12,8,8,8,13,13,13,9,9],[10,10,11,11,11,11,12,12,8,8,14,13,13,13,13,9,9],[10,11,11,11,11,11,12,12,8,12,14,13,13,13,13,15,9],[10,10,16,11,11,11,16,12,12,12,14,13,13,15,15,15,9],[10,10,16,16,11,16,16,16,16,14,14,14,15,15,15,15,15],[10,10,16,16,16,16,16,16,16,14,14,14,15,15,15,15,15],[10,10,16,16,16,16,16,14,14,14,14,14,14,15,15,15,15]]

#目前还无法解决，但可以通过升级做到这一点，等待日后重制版
size = 17
stars = 4
regions = [[0,0,0,1,1,1,1,1,1,2,2,2,2,2,2,2,2],[0,3,0,0,0,1,1,1,1,1,2,2,2,2,2,4,2],[0,3,3,3,3,1,1,1,1,1,2,2,4,4,4,4,4],[0,3,3,3,3,1,1,1,1,1,1,1,1,1,1,5,4],[3,3,3,3,3,6,6,6,1,1,1,7,1,5,1,5,4],[3,3,3,3,3,6,1,1,1,1,8,7,1,5,5,5,4],[3,3,6,6,6,6,1,9,8,8,8,7,7,7,5,10,4],[6,6,6,11,11,9,9,9,8,8,8,8,8,7,5,10,4],[6,11,11,11,12,12,12,9,9,8,8,8,7,7,5,10,10],[6,11,11,11,12,12,12,12,9,8,8,8,7,10,10,10,10],[11,11,11,11,12,12,12,12,9,8,13,13,7,10,10,10,10],[11,11,11,11,12,12,12,8,8,8,13,13,7,10,10,10,10],[11,11,11,12,12,8,8,8,8,8,8,13,7,13,10,10,10],[11,14,11,14,12,15,8,8,8,8,8,13,13,13,16,16,16],[11,14,11,14,12,15,8,15,8,13,13,13,13,13,16,16,16],[14,14,14,14,12,15,8,15,13,13,13,13,13,13,16,16,16],[14,15,15,15,15,15,15,15,13,13,13,13,13,16,16,16,16]]

#另一个可以通过升级解出的题，等待日后重制版
size = 17
stars = 4
regions = [[0,0,0,0,1,1,1,1,1,1,1,1,2,2,2,3,3],[0,0,0,0,1,4,5,1,1,5,1,1,2,2,2,2,3],[0,0,0,1,1,4,5,5,5,5,6,6,2,3,3,2,3],[0,7,0,1,1,4,5,5,5,5,5,6,2,2,3,3,3],[7,7,1,1,4,4,5,5,5,6,5,6,8,2,3,3,8],[7,7,4,4,4,4,5,5,5,6,6,6,8,8,3,8,8],[7,7,7,4,4,4,4,9,8,8,8,6,8,3,3,3,8],[7,7,7,7,4,4,4,9,8,8,8,8,8,8,8,8,8],[7,7,7,7,4,4,4,9,8,8,8,8,10,10,11,11,11],[12,12,7,7,4,9,9,9,9,8,8,10,10,10,13,13,11],[12,12,12,12,9,9,9,8,8,8,8,8,10,10,13,11,11],[12,12,12,14,14,14,9,9,8,8,8,10,10,10,13,11,11],[12,12,12,12,12,14,14,14,8,8,8,10,10,10,13,13,11],[12,12,12,15,12,14,15,14,8,16,10,10,10,10,13,11,11],[12,12,12,15,15,15,15,8,8,16,10,10,10,10,13,13,13],[12,12,12,12,15,8,15,8,16,16,16,10,10,10,10,10,13],[12,12,15,15,15,8,8,8,8,8,16,16,16,10,10,10,13]]

#一个看起来很难的谜题
size = 17
stars = 4
regions = [[0,0,0,0,0,1,1,1,2,2,2,2,3,3,3,3,3],[0,0,0,4,4,4,4,1,1,2,2,2,2,2,3,3,3],[0,0,5,5,5,5,4,1,1,1,2,1,2,2,3,3,3],[0,0,5,4,4,4,4,4,4,1,1,1,1,2,3,3,3],[0,5,5,5,5,4,4,4,4,4,4,1,2,2,2,3,3],[0,5,5,4,4,4,4,4,4,4,4,6,6,2,3,3,3],[0,7,5,7,4,6,6,4,4,6,6,6,8,2,3,3,3],[7,7,7,7,7,9,6,6,6,6,8,8,8,10,10,10,3],[11,11,7,11,7,9,6,9,9,8,8,8,8,8,10,10,10],[11,11,11,11,11,9,9,9,9,8,8,8,8,12,10,12,10],[11,11,11,11,11,11,13,9,9,9,9,9,8,12,12,12,12],[11,11,11,11,11,11,13,9,9,9,9,9,8,14,14,12,12],[11,11,15,15,11,13,13,13,9,9,9,8,8,8,14,12,12],[11,11,15,15,15,15,15,13,13,9,9,8,8,8,14,12,12],[11,15,15,15,15,15,16,16,13,9,9,8,8,14,14,12,12],[15,15,15,15,15,15,16,13,13,9,14,14,14,14,12,12,12],[15,15,15,16,16,16,16,16,16,9,9,9,12,12,12,12,12]]

#又一个解不出的谜题
size = 17
stars = 4
regions = [[0,0,0,0,0,0,0,0,0,0,1,2,2,2,2,2,2],[3,3,3,0,0,0,0,0,0,1,1,4,4,2,2,2,2],[3,5,5,5,5,0,1,1,1,1,4,4,4,4,2,2,2],[3,3,5,5,5,5,3,3,1,6,4,4,4,4,2,7,2],[3,3,5,5,5,5,3,3,1,6,4,4,4,4,2,7,7],[3,5,5,5,3,3,3,3,3,6,6,4,7,7,7,7,7],[3,3,3,3,3,8,3,6,3,6,6,6,6,7,7,7,7],[3,3,3,3,3,8,8,6,6,6,6,9,9,7,7,9,7],[3,10,10,10,3,8,8,6,6,6,6,6,9,9,9,9,7],[3,10,10,10,10,8,8,8,8,8,6,11,11,9,9,9,12],[3,10,10,10,10,13,8,8,8,8,11,11,11,11,12,12,12],[10,10,10,13,13,13,13,8,8,11,11,11,12,12,12,12,12],[10,14,13,13,13,15,15,8,8,15,11,11,12,11,11,12,12],[14,14,13,13,13,14,15,15,15,15,15,11,11,11,12,12,12],[14,14,14,13,13,14,15,15,16,15,15,15,16,11,12,12,12],[14,14,14,14,14,14,15,16,16,16,15,15,16,16,16,16,12],[14,14,14,14,14,14,15,15,16,16,16,16,16,16,12,12,12]]

#一个非常有技巧的题
size = 17
stars = 4
regions = [[0,0,0,0,1,1,1,1,1,1,1,1,1,2,2,2,2],[0,3,3,0,0,1,1,4,4,1,5,1,1,1,2,2,2],[0,3,0,0,1,1,1,4,4,5,5,5,1,2,2,2,6],[3,3,3,0,0,1,1,4,4,5,5,1,1,1,6,2,6],[3,3,3,0,0,4,4,4,4,4,5,5,5,6,6,6,6],[3,3,3,4,4,4,4,7,7,4,5,5,5,6,6,6,6],[3,3,3,8,8,4,4,4,7,4,9,5,5,9,6,6,6],[3,3,8,8,8,8,7,7,7,7,9,9,9,9,6,6,6],[3,8,8,8,8,8,7,10,7,7,11,9,9,9,9,6,6],[3,3,3,8,8,10,10,10,7,11,11,11,11,9,9,9,6],[12,10,10,8,8,10,10,11,11,11,11,9,9,9,9,9,6],[12,10,10,10,10,10,10,11,11,13,11,11,9,9,14,9,6],[12,12,10,10,10,10,13,13,13,13,11,11,9,14,14,14,14],[12,12,10,10,10,13,13,13,13,13,13,11,14,14,14,15,15],[12,16,16,16,10,10,16,13,13,16,13,13,15,14,15,15,15],[12,16,16,16,16,16,16,16,16,16,13,13,15,15,15,15,15],[12,12,12,12,16,16,16,16,16,13,13,13,15,15,15,15,15]]

#改版后的新题
size = 17
stars = 4
regions = [[0,0,0,0,0,0,0,1,2,2,2,2,3,3,3,3,3],[0,0,0,0,4,4,4,1,2,2,2,2,3,3,3,3,3],[0,0,0,4,4,4,4,1,2,2,2,2,5,5,5,3,3],[0,0,0,0,4,4,4,1,2,2,2,2,2,2,5,3,3],[0,4,4,4,4,4,4,1,1,2,2,2,2,5,5,3,3],[0,0,4,4,4,4,1,1,6,6,6,7,5,5,3,3,3],[0,8,8,4,4,4,4,4,6,7,7,7,5,7,7,7,3],[8,8,4,4,4,4,6,6,6,7,7,7,7,7,7,7,7],[9,8,8,8,8,4,6,10,11,7,7,7,7,7,7,7,7],[9,9,9,9,9,10,6,10,11,11,11,7,7,7,7,12,7],[9,9,9,9,9,10,10,10,11,10,10,7,13,12,7,12,7],[9,9,9,10,10,10,11,11,11,10,10,13,13,12,7,12,7],[9,14,10,10,15,10,10,10,10,10,10,13,13,12,12,12,12],[14,14,10,10,15,15,10,10,10,10,10,13,13,13,12,16,12],[14,14,14,14,14,15,10,10,10,10,13,13,13,16,12,16,16],[14,14,14,14,14,15,10,15,13,13,13,13,13,16,16,16,16],[14,14,14,14,14,15,15,15,13,13,13,13,13,16,16,16,16]]

size,stars,regions=fetch_star_battle(url="https://cn.puzzle-star-battle.com/?size=9")

grid = [[-1]*size for _ in range(size)]
divided=set()#(类别,编号)
pairs=[]

#grid[4][14]=0

effect=1
while effect>0:
    effect=0
    for i in range(size):#区域考虑，Starbattle E=?
        if (2,i) not in divided:#还活着
            aim=[]#包含这个宫格所有活着的坐标元组
            left_stars=stars
            for y in range(size):
                for x in range(size):
                    if regions[y][x]==i and grid[y][x]==-1:
                        aim.append((y,x))
                    if regions[y][x]==i and grid[y][x]==1:
                        left_stars-=1
            divide_result=divide(aim,left_stars)
            if divide_result:#成功分割
                divided.add((2,i))
                for j in divide_result:
                    pairs.append(j)
            else:#融入数对
                if pairs_divide(aim,left_stars)>0:
                    effect+=pairs_divide(aim,left_stars)
                else:#弱化版一步假设
                    divide_result=divide(aim,left_stars+1)
                    if divide_result:#只多一个
                        for x in range(size):
                            for y in range(size):
                                if grid[y][x]==-1:
                                    aim1=aim[:]
                                    for j in aim1[:]:
                                        if -1<=j[0]-y<=1 and -1<=j[1]-x<=1:
                                            aim1.remove(j)
                                    if regions[y][x]!=i:#如果不在，只需要扣1；在的话需要扣2
                                        divide_result=divide(aim1,left_stars-1)
                                    else:
                                        divide_result=divide(aim1,left_stars-2)
                                    if divide_result:#减没了！
                                        grid[y][x]=0
                                        effect+=1


    for y in range(size):#单行考虑
        if (0,y) not in divided:#还活着
            aim=[]#包含这个宫格所有活着的坐标元组
            left_stars=stars
            for x in range(size):
                if grid[y][x]==-1:
                    aim.append((y,x))
                if grid[y][x]==1:
                    left_stars-=1
            divide_result=divide(aim,left_stars)
            if divide_result:#成功分割
                divided.add((0,y))
                for j in divide_result:
                    pairs.append(j)
            else:#融入数对
                if pairs_divide(aim,left_stars)>0:
                    effect+=pairs_divide(aim,left_stars)
                else:#弱化版一步假设
                    divide_result=divide(aim,left_stars+1)
                    if divide_result:#只多一个
                        for y1 in (y-1,y+1):
                            if 0<=y1<size:
                                for x in range(size):
                                    if grid[y1][x]==-1:
                                        aim1=aim[:]
                                        for i in aim1[:]:
                                            if -1<=i[0]-y1<=1 and -1<=i[1]-x<=1:
                                                aim1.remove(i)
                                        divide_result=divide(aim1,left_stars-1)
                                        if divide_result:#减没了！
                                            grid[y1][x]=0
                                            effect+=1

    for x in range(size):#单列考虑
        if (1,x) not in divided:#还活着
            aim=[]#包含这个宫格所有活着的坐标元组
            left_stars=stars
            for y in range(size):
                if grid[y][x]==-1:
                    aim.append((y,x))
                if grid[y][x]==1:
                    left_stars-=1
            divide_result=divide(aim,left_stars)
            if divide_result:#成功分割
                divided.add((1,x))
                for j in divide_result:
                    pairs.append(j)
            else:#融入数对
                if pairs_divide(aim,left_stars)>0:
                    effect+=pairs_divide(aim,left_stars)
                else:#弱化版一步假设
                    divide_result=divide(aim,left_stars+1)
                    if divide_result:#只多一个
                        for x1 in (x-1,x+1):
                            if 0<=x1<size:
                                for y in range(size):
                                    if grid[y][x1]==-1:
                                        aim1=aim[:]
                                        for i in aim1[:]:
                                            if -1<=i[0]-y<=1 and -1<=i[1]-x1<=1:
                                                aim1.remove(i)
                                        divide_result=divide(aim1,left_stars-1)
                                        if divide_result:#减没了！
                                            grid[y][x1]=0
                                            effect+=1
    
    for y in range(size-1):#双行考虑
        if (3,y) not in divided:#还活着
            aim=[]#包含这个宫格所有活着的坐标元组
            left_stars=stars*2
            for x in range(size):
                if grid[y][x]==-1:
                    aim.append((y,x))
                if grid[y][x]==1:
                    left_stars-=1
                if grid[y+1][x]==-1:
                    aim.append((y+1,x))
                if grid[y+1][x]==1:
                    left_stars-=1
            divide_result=divide(aim,left_stars)
            if divide_result:#成功分割
                divided.add((3,y))
                for j in divide_result:
                    pairs.append(j)
            else:
                effect+=pairs_divide(aim,left_stars)

    for x in range(size-1):#双列考虑
        if (4,x) not in divided:#还活着
            aim=[]#包含这个宫格所有活着的坐标元组
            left_stars=stars*2
            for y in range(size):
                if grid[y][x]==-1:
                    aim.append((y,x))
                if grid[y][x]==1:
                    left_stars-=1
                if grid[y][x+1]==-1:
                    aim.append((y,x+1))
                if grid[y][x+1]==1:
                    left_stars-=1
            divide_result=divide(aim,left_stars)
            if divide_result:#成功分割
                divided.add((4,x))
                for j in divide_result:
                    pairs.append(j)
            else:
                effect+=pairs_divide(aim,left_stars)

    for i in pairs[:]:#最后处理方格对
        if len(i)==1:
            for y in (-1,0,1):
                for x in (-1,0,1):
                    if i[0][0]+y>=0 and i[0][0]+y<size and i[0][1]+x>=0 and i[0][1]+x<size:
                        grid[i[0][0]+y][i[0][1]+x]=0
            grid[i[0][0]][i[0][1]]=1
            effect+=1
            pairs.remove(i)
        else:
            if len(i)<4:
                effect+=tian_cover(i,[(-1,1),(-1,0),(0,1),(0,0)])
                effect+=tian_cover(i,[(-1,-1),(-1,0),(0,-1),(0,0)])
                effect+=tian_cover(i,[(1,-1),(1,0),(0,-1),(0,0)])
                effect+=tian_cover(i,[(1,1),(1,0),(0,1),(0,0)])
            i_del=0
            for j in i[:]:
                if grid[j[0]][j[1]]==0:
                    i.remove(j)
                    effect+=1
                if grid[j[0]][j[1]]==1:
                    i_del=1
            if i_del==1:
                pairs.remove(i)


show_star_battle(regions, grid)
