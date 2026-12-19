(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    if (!paperEl) {
        console.error("未找到新版异形数独 SVG 图层！");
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

    // 1. 仅解析 .pz-s-region 宫界线，忽略 .pz-s-frame 外框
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
    let bbox = paperEl.getBBox();
    let size = Math.round(bbox.width / step);
    let originX = bbox.x + (bbox.width - size * step) / 2;
    let originY = bbox.y + (bbox.height - size * step) / 2;

    // 2. 写入区域墙并 BFS 划分 regions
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

    // 3. 提取初始数字 (自动转换 A->10, B->11)
    let grid = Array.from({length: size}, () => Array(size).fill(0));
    function parseNum(txt) {
        txt = txt.trim();
        if (/^\d+$/.test(txt)) return parseInt(txt, 10);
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

    let pyCode = `size = ${size}\ngrid = ${JSON.stringify(grid)}\nregions = ${JSON.stringify(regions)}`;
    copy(pyCode);
    console.log(`%c✔ 新版异形数独提取成功！尺寸: ${size}x${size} | ${regionId} 个区域`, "color: green; font-weight: bold;");
})();