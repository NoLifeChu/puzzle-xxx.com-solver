(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    if (!paperEl || !textEls.length) {
        console.error("未找到新版三明治数独 SVG 图层！");
        return;
    }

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

    // 1. 解析宫界线测算 step（若无异形线则从坐标标签/数字测算）
    let regEdge = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*([hvHV])\s*([\d.-]+)/g;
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
    if (!isFinite(step) || step <= 0) {
        let xs = Array.from(new Set(textEls.map(t => Math.round(parseFloat(t.getAttribute('x')) * 10) / 10))).sort((a, b) => a - b);
        for (let i = 1; i < xs.length; i++) {
            if (xs[i] - xs[i - 1] > 15 && xs[i] - xs[i - 1] < step) step = xs[i] - xs[i - 1];
        }
    }

    let bbox = paperEl.getBBox();
    let size = Math.round(bbox.width / step);
    let originX = bbox.x + (bbox.width - size * step) / 2;
    let originY = bbox.y + (bbox.height - size * step) / 2;

    // 2. 划分 regions（异形 BFS 或标准 3x3 兜底）
    let regions = Array.from({length: size}, () => Array(size).fill(-1));
    if (!segments.length) {
        let box = Math.round(Math.sqrt(size));
        for (let r = 0; r < size; r++) {
            for (let c = 0; c < size; c++) regions[r][c] = Math.floor(r / box) * box + Math.floor(c / box);
        }
    } else {
        let hWall = Array.from({length: size + 1}, () => Array(size).fill(false));
        let vWall = Array.from({length: size}, () => Array(size + 1).fill(false));
        segments.forEach(({ x, y, cmd, len }) => {
            let c0 = Math.round((x - originX) / step), r0 = Math.round((y - originY) / step);
            let cnt = Math.round(Math.abs(len) / step), dir = len >= 0 ? 1 : -1;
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
    }

    // 3. 分离格内初始数字 与 框外三明治和
    let grid = Array.from({length: size}, () => Array(size).fill(0));
    let row_task = Array(size).fill(null);
    let col_task = Array(size).fill(null);
    let maxX = originX + size * step, maxY = originY + size * step;

    textEls.forEach(t => {
        let txt = t.textContent.trim();
        let num = /^\d+$/.test(txt) ? parseInt(txt, 10) : (/^[A-Za-z]$/.test(txt) ? txt.toUpperCase().charCodeAt(0) - 55 : NaN);
        if (isNaN(num)) return;

        let x = parseFloat(t.getAttribute('x')), y = parseFloat(t.getAttribute('y'));
        if (x >= originX && x <= maxX && y >= originY && y <= maxY) {
            let c = Math.floor((x - originX) / step), r = Math.floor((y - originY) / step);
            if (r >= 0 && r < size && c >= 0 && c < size) grid[r][c] = num;
        } else if (x > maxX || x < originX) {
            let r = Math.floor((y - originY) / step);
            if (r >= 0 && r < size) row_task[r] = num;
        } else if (y > maxY || y < originY) {
            let c = Math.floor((x - originX) / step);
            if (c >= 0 && c < size) col_task[c] = num;
        }
    });

    let pyCode = `size = ${size}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `regions = ${JSON.stringify(regions)}\n` +
                 `row_task = ${JSON.stringify(row_task).replace(/null/g, "None")}\n` +
                 `col_task = ${JSON.stringify(col_task).replace(/null/g, "None")}`;

    copy(pyCode);
    console.log(`%c✔ 新版三明治数独提取成功！尺寸: ${size}x${size}`, "color: green; font-weight: bold;");
})();