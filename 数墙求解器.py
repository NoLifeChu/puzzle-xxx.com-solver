from playwright.sync_api import sync_playwright

def fetch_nurikabe(url="https://www.puzzle-nurikabe.com/"):
    """
    新版 pz-board SVG 引擎通用数墙抓取器
    完美兼容：普通方阵、长方形、以及带挖空无效格的特殊每日/每周/每月数墙
    返回: (width, height, grid)
    - grid: None(无效挖空格), 0(有效空格), 正整数(岛屿数字)
    """
    print(f"正在后台抓取新版数墙页面: {url} ...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector(".pz-l-paper .pz-s-paper")

        data = page.evaluate("""() => {
            let paperGroup = document.querySelector('.pz-l-paper');
            let textGroup = document.querySelector('.pz-l-text-given');

            function getPathStrings(root, selector) {
                let res = [];
                root.querySelectorAll(selector).forEach(el => {
                    if (el.tagName.toLowerCase() === 'path') {
                        let d = el.getAttribute('d');
                        if (d) res.push(d);
                    } else {
                        el.querySelectorAll('path').forEach(p => {
                            let d = p.getAttribute('d');
                            if (d) res.push(d);
                        });
                    }
                });
                return res.join(' ');
            }

            let paperD = getPathStrings(paperGroup, '.pz-s-paper');
            let regRect = /[Mm]\\s*([\\d.-]+)[,\\s]+([\\d.-]+)\\s*h\\s*([\\d.-]+)\\s*v\\s*([\\d.-]+)/g;
            let validCells = [];
            let m;
            while ((m = regRect.exec(paperD)) !== null) {
                let x = parseFloat(m[1]), y = parseFloat(m[2]);
                let w = parseFloat(m[3]), h = parseFloat(m[4]);
                validCells.push({ cx: x + w / 2, cy: y + h / 2 });
            }

            function cluster(values) {
                values.sort((a, b) => a - b);
                let res = [];
                values.forEach(v => {
                    if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
                });
                return res.sort((a, b) => a - b);
            }

            let uniqueX = cluster(validCells.map(c => c.cx));
            let uniqueY = cluster(validCells.map(c => c.cy));
            let width = uniqueX.length;
            let height = uniqueY.length;

            function getIndex(val, arr) {
                let bestIdx = 0, minDiff = 999999;
                for (let i = 0; i < arr.length; i++) {
                    let diff = Math.abs(val - arr[i]);
                    if (diff < minDiff) { minDiff = diff; bestIdx = i; }
                }
                return bestIdx;
            }

            let grid = Array.from({length: height}, () => Array(width).fill(null));
            validCells.forEach(({ cx, cy }) => {
                grid[getIndex(cy, uniqueY)][getIndex(cx, uniqueX)] = 0;
            });

            textGroup.querySelectorAll('text').forEach(t => {
                let txt = t.textContent.trim();
                if (!/^\\d+$/.test(txt)) return;
                let x = parseFloat(t.getAttribute('x'));
                let y = parseFloat(t.getAttribute('y'));
                grid[getIndex(y, uniqueY)][getIndex(x, uniqueX)] = parseInt(txt, 10);
            });

            return { width: width, height: height, grid: grid };
        }""")

        browser.close()
        print(f"✔ 抓取成功！尺寸: 宽 {data['width']} x 高 {data['height']}")
        return data["width"], data["height"], data["grid"]



width = 15
height = 15
grid = [[0,0,0,0,0,0,None,None,None,0,0,0,0,0,0],[0,0,0,0,0,1,None,None,None,0,0,0,0,0,0],[0,0,0,0,5,0,None,None,None,0,0,4,0,0,0],[0,0,3,0,0,0,0,0,2,0,0,0,0,0,0],[0,0,0,0,2,0,0,0,0,0,4,0,5,0,0],[0,0,0,0,0,0,0,0,3,0,0,0,0,1,0],[None,None,None,3,0,4,0,0,0,0,0,0,None,None,None],[None,None,None,0,0,0,0,0,0,0,0,0,None,None,None],[None,None,None,0,0,0,0,0,0,2,0,3,None,None,None],[0,2,0,0,0,0,3,0,0,0,0,0,0,0,0],[0,0,5,0,1,0,0,0,0,0,1,0,0,0,0],[0,0,0,0,0,0,4,0,0,0,0,0,3,0,0],[0,0,0,3,0,0,None,None,None,0,5,0,0,0,0],[0,0,0,0,0,0,None,None,None,2,0,0,0,0,0],[0,0,0,0,0,0,None,None,None,0,0,0,0,0,0]]

#一个很难的题
width = 15
height = 15
grid = [[1,0,0,0,0,0,None,None,None,0,0,0,0,0,0],[0,5,0,0,0,0,None,None,None,0,0,3,0,0,2],[0,0,0,0,0,0,None,None,None,0,0,0,1,0,0],[0,3,0,0,0,1,0,0,0,0,0,0,0,3,0],[0,0,1,0,0,0,0,0,1,0,8,0,0,0,0],[0,0,0,0,0,0,5,0,0,0,0,0,0,0,0],[None,None,None,0,0,0,0,0,0,0,0,0,None,None,None],[None,None,None,0,0,0,0,0,0,0,0,0,None,None,None],[None,None,None,0,0,0,0,2,0,0,0,0,None,None,None],[0,0,0,0,0,0,0,0,2,0,0,0,0,0,0],[0,0,0,0,9,0,1,0,0,0,0,0,4,0,0],[0,2,0,0,0,0,0,0,0,3,0,0,0,3,0],[0,0,1,0,0,0,None,None,None,0,0,0,0,0,0],[2,0,0,4,0,0,None,None,None,0,0,0,0,1,0],[0,0,0,0,0,0,None,None,None,0,0,1,0,0,1]]

#新提取器测试题
width = 15
height = 15
grid = [[None,None,None,0,0,0,0,0,0,0,0,0,None,None,None],[None,None,None,0,0,1,0,1,0,0,5,0,None,None,None],[None,None,None,0,0,0,0,0,0,0,0,0,None,None,None],[0,0,4,0,0,0,0,2,0,2,0,0,0,0,1],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[3,0,0,0,0,None,None,None,None,None,0,0,0,3,0],[0,0,1,0,0,None,None,None,None,None,0,2,0,0,0],[0,0,0,0,8,None,None,None,None,None,3,0,0,0,0],[0,0,0,3,0,None,None,None,None,None,0,0,2,0,0],[0,1,0,0,0,None,None,None,None,None,0,0,0,0,3],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[4,0,0,0,0,1,0,5,0,0,0,0,1,0,0],[None,None,None,0,0,0,0,0,0,0,0,0,None,None,None],[None,None,None,0,1,0,0,2,0,1,0,0,None,None,None],[None,None,None,0,0,0,0,0,0,0,0,1,None,None,None]]