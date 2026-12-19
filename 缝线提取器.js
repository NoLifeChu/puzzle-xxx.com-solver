(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    let edgeEl = document.querySelector('.pz-l-edge-given');

    if (!paperEl || !edgeEl) {
        console.error("未找到新版缝线 SVG 图层！");
        return;
    }

    // 1. 解析 pz-l-edge-given 测出步长 step 并还原区域边界
    let edgePath = Array.from(edgeEl.querySelectorAll('path')).map(p => p.getAttribute('d') || '').join(' ');
    let regEdge = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*([hvHV])\s*([\d.-]+)/g;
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

    // 2. BFS 泛洪划分 regions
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

    // 3. 提取 dock-top (col_task) 与 dock-side (row_task)，自动过滤 *-cnt 计数辅字
    function extractDock(selector, attr) {
        let els = Array.from(document.querySelectorAll(selector)).filter(el =>
            !Array.from(el.classList).some(cls => cls.endsWith('-cnt'))
        );
        els.sort((a, b) => parseFloat(a.getAttribute(attr)) - parseFloat(b.getAttribute(attr)));
        return els.map(el => parseInt(el.textContent.trim(), 10)).filter(n => !isNaN(n));
    }

    let col_task = extractDock('.pz-l-dock-top text', 'x');
    let row_task = extractDock('.pz-l-dock-side text', 'y');

    // 4. 提取每对区域缝线数量 (N÷)
    let stitches = 1;
    let infoEl = document.querySelector('.puzzleInfo');
    if (infoEl) {
        let mSt = infoEl.innerText.match(/(\d+)\s*÷/);
        if (mSt) stitches = parseInt(mSt[1], 10);
    }

    let pyCode = `size = ${width}\n` +
                 `stitches = ${stitches}\n` +
                 `row_task = ${JSON.stringify(row_task)}\n` +
                 `col_task = ${JSON.stringify(col_task)}\n` +
                 `regions = ${JSON.stringify(regions)}`;

    copy(pyCode);
    console.log(`%c✔ 新版缝线提取成功！尺寸: ${width}x${height} | ${regionId} 个区域 | 每对区域 ${stitches} 条缝线`, "color: green; font-weight: bold;");
})();