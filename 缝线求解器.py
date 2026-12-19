from playwright.sync_api import sync_playwright

def fetch_stitches(url="https://www.puzzle-stitches.com/"):
    """
    新版缝线无头抓取器（适配 pz-board SVG 引擎）
    返回 (size, stitches, row_task, col_task, regions)
    """
    print(f"正在后台抓取缝线: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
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
                if (Math.abs(len) > 1 && Math.abs(len) < minLen) minLen = Math.abs(len);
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

            function extractDock(selector, attr) {
                let els = Array.from(document.querySelectorAll(selector)).filter(el =>
                    !Array.from(el.classList).some(cls => cls.endsWith('-cnt'))
                );
                els.sort((a, b) => parseFloat(a.getAttribute(attr)) - parseFloat(b.getAttribute(attr)));
                return els.map(el => parseInt(el.textContent.trim(), 10)).filter(n => !isNaN(n));
            }

            let col_task = extractDock('.pz-l-dock-top text', 'x');
            let row_task = extractDock('.pz-l-dock-side text', 'y');

            let stitches = 1;
            let infoEl = document.querySelector('.puzzleInfo');
            if (infoEl) {
                let mSt = infoEl.innerText.match(/(\\d+)\\s*÷/);
                if (mSt) stitches = parseInt(mSt[1], 10);
            }

            return { size: width, stitches: stitches, row_task: row_task, col_task: col_task, regions: regions };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: {data['size']}x{data['size']} | 每对区域 {data['stitches']} 条缝线")
        return data["size"], data["stitches"], data["row_task"], data["col_task"], data["regions"]

#一个非常简单的题目
size = 10
stitches = 4
row_task = [4,6,9,3,6,8,5,7,4,4]
col_task = [2,9,8,8,8,3,5,3,5,5]
regions = [[0,0,0,1,2,2,2,2,2,3],[0,0,1,1,1,1,1,2,2,3],[0,0,1,2,2,2,2,2,2,3],[0,0,1,1,1,1,1,3,2,3],[1,1,1,1,1,3,3,3,3,3],[3,3,1,1,3,3,4,4,4,3],[3,3,3,3,3,4,4,3,3,3],[5,5,5,5,5,4,4,3,4,4],[5,5,4,5,5,4,3,3,3,4],[5,5,4,4,4,4,4,4,4,4]]

#一个难度未知的题目
size = 10
stitches = 4
row_task = [3,5,5,7,7,7,4,5,9,4]
col_task = [8,6,6,6,7,7,4,5,5,2]
regions = [[0,0,0,0,1,1,1,1,1,1],[2,2,0,0,0,0,1,1,1,1],[2,2,0,0,0,0,1,1,1,1],[2,2,2,2,1,1,1,1,1,1],[3,2,4,2,2,2,1,1,2,2],[3,2,4,4,4,2,2,2,2,2],[3,4,4,3,4,4,4,4,2,2],[3,3,3,3,3,3,4,4,2,2],[5,5,5,5,3,4,4,2,2,2],[5,5,5,5,3,3,3,3,3,3]]

#一个很有技巧的题目
size = 10
stitches = 4
row_task = [4,6,1,5,5,7,6,5,5,4]
col_task = [1,8,8,7,2,6,2,6,6,2]
regions = [[0,0,1,2,3,4,4,4,4,4],[0,0,1,2,3,3,3,3,3,4],[0,0,1,2,3,3,4,4,4,4],[0,0,1,2,2,3,3,3,4,4],[0,0,1,2,2,2,2,3,3,4],[1,1,1,2,2,5,2,3,3,3],[5,5,1,2,2,5,2,2,2,3],[5,1,1,1,2,5,2,2,2,2],[5,1,1,1,2,5,5,5,2,2],[5,5,5,5,5,5,5,5,5,5]]

#一个根本没希望的题目（其实大部分都是这一种）
size = 10
stitches = 4
row_task = [7,5,5,7,3,2,8,5,8,6]
col_task = [5,4,5,8,8,5,5,8,4,4]
regions = [[0,1,1,1,1,1,1,1,2,2],[0,0,0,1,2,2,1,1,2,2],[0,0,1,1,2,2,2,2,2,2],[0,0,1,0,0,0,0,0,0,0],[0,0,0,0,3,0,0,0,0,0],[3,0,0,3,3,3,3,3,0,0],[3,3,3,3,4,3,5,3,0,0],[4,4,4,4,4,3,5,3,0,3],[4,4,4,4,4,3,5,3,3,3],[5,5,5,5,5,5,5,5,3,3]]

#一个较简单的题目
size = 10
stitches = 4
row_task = [5,7,4,5,8,10,8,8,8,1]
col_task = [5,5,7,8,5,4,8,7,6,9]
regions = [[0,0,0,0,0,0,0,0,0,0],[0,1,1,1,0,2,2,0,2,2],[0,1,1,2,2,2,2,2,2,2],[0,1,2,2,2,2,2,2,2,2],[1,1,1,1,1,1,1,1,1,1],[3,3,3,3,3,3,1,4,1,1],[3,5,3,4,4,4,4,4,4,4],[5,5,3,3,3,4,5,5,5,4],[5,5,5,5,3,3,3,5,4,4],[5,5,5,5,5,5,5,5,5,5]]

#每月
size = 20
stitches = 1
row_task = [12,7,10,9,8,3,8,5,5,4,3,5,8,11,6,3,3,2,0,2]
col_task = [4,3,7,3,12,6,7,8,12,4,8,5,7,5,6,4,7,2,0,4]
regions = [[0,0,0,0,0,0,1,1,2,3,3,3,4,4,5,5,5,5,5,5],[0,6,6,0,0,6,1,2,2,3,3,3,7,4,7,7,5,8,8,5],[0,0,6,6,6,6,1,9,9,9,3,3,7,4,7,7,8,8,5,5],[10,10,11,11,11,12,1,1,9,9,9,9,7,7,7,7,8,5,5,5],[10,10,10,11,11,12,12,1,1,9,13,13,13,13,8,8,8,8,8,8],[10,11,11,11,12,12,12,12,9,9,13,14,14,14,14,14,14,8,14,8],[10,11,10,10,12,12,15,12,12,13,13,14,14,13,14,14,14,14,14,8],[10,11,10,10,10,15,15,13,13,13,13,13,13,13,14,14,14,14,8,8],[10,10,10,16,16,16,15,15,15,15,15,13,13,13,13,13,13,13,13,8],[10,10,16,16,15,16,15,17,17,15,17,13,18,18,13,13,13,13,13,13],[10,10,10,16,15,16,15,17,17,17,17,13,17,18,13,13,13,13,13,13],[10,10,10,16,15,15,15,15,19,19,17,13,17,18,18,18,13,18,13,18],[10,16,16,16,20,20,20,15,19,17,17,17,17,17,17,18,18,18,18,18],[10,21,21,21,21,20,15,15,19,22,22,22,22,22,22,18,22,22,22,18],[21,21,21,23,20,20,20,20,19,20,20,20,22,24,22,22,22,24,22,24],[21,23,23,23,20,23,20,20,20,20,20,20,22,24,22,22,24,24,22,24],[21,21,23,20,20,23,20,20,20,20,20,20,22,24,22,22,24,22,22,24],[23,21,23,20,23,23,20,20,20,20,23,22,22,24,24,24,24,24,24,24],[23,21,23,20,23,20,20,20,20,20,23,22,22,22,24,24,24,24,24,24],[23,23,23,23,23,23,23,23,23,23,23,23,23,23,24,24,24,24,24,24]]
