(function() {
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

    // 1. 解析所有虚线短条 (.pz-s-cage) 并由此确定精准的棋盘起止边界
    let dashes = [];
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    let regRect = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;

    getPathStrings('.pz-l-edge-user .pz-s-cage').forEach(d => {
        let m;
        while ((m = regRect.exec(d)) !== null) {
            let x = parseFloat(m[1]), y = parseFloat(m[2]), w = parseFloat(m[3]), h = parseFloat(m[4]);
            let x1 = Math.min(x, x + w), x2 = Math.max(x, x + w);
            let y1 = Math.min(y, y + h), y2 = Math.max(y, y + h);
            dashes.push({ x1, y1, x2, y2, w: x2 - x1, h: y2 - y1, cx: (x1 + x2) / 2, cy: (y1 + y2) / 2 });
            if (x1 < minX) minX = x1;
            if (x2 > maxX) maxX = x2;
            if (y1 < minY) minY = y1;
            if (y2 > maxY) maxY = y2;
        }
    });

    if (!dashes.length) {
        console.error("未找到新版杀手数独 .pz-s-cage 虚线图层！");
        return;
    }

    // 杀手数独标准为 9x9（也兼容 #game 类名中的尺寸）
    let gameCls = (document.querySelector('#game')?.className || '');
    let sizeMatch = gameCls.match(/killer(\d+)/i);
    let size = sizeMatch ? parseInt(sizeMatch[1], 10) : 9;

    // 虚线内缩约 4px，由此还原精确起止坐标与平均步长
    let originX = minX - 4, originY = minY - 4;
    let stepX = (maxX + 4 - originX) / size;
    let stepY = (maxY + 4 - originY) / size;

    // 2. 检测 X 对角线
    let has_x = document.querySelectorAll('.pz-l-fill-user .pz-s-x').length > 0;

    // 3. 划分 regions（有 .pz-s-region 跑 BFS，无则标准 3x3）
    let regEdge = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*([hvHV])\s*([\d.-]+)/g;
    let regSegs = [];
    getPathStrings('.pz-l-edge-given .pz-s-region').forEach(d => {
        let m;
        while ((m = regEdge.exec(d)) !== null) {
            regSegs.push({ x: parseFloat(m[1]), y: parseFloat(m[2]), cmd: m[3].toLowerCase(), len: parseFloat(m[4]) });
        }
    });

    let regions = Array.from({length: size}, () => Array(size).fill(-1));
    if (!regSegs.length) {
        let box = Math.round(Math.sqrt(size));
        for (let r = 0; r < size; r++) {
            for (let c = 0; c < size; c++) regions[r][c] = Math.floor(r / box) * box + Math.floor(c / box);
        }
    } else {
        let hWall = Array.from({length: size + 1}, () => Array(size).fill(false));
        let vWall = Array.from({length: size}, () => Array(size + 1).fill(false));
        regSegs.forEach(({ x, y, cmd, len }) => {
            let c0 = Math.round((x - originX) / stepX), r0 = Math.round((y - originY) / stepY);
            let cnt = Math.round(Math.abs(len) / (cmd === 'h' ? stepX : stepY)), dir = len >= 0 ? 1 : -1;
            if (cmd === 'h') {
                for (let k = 0; k < cnt; k++) {
                    let cc = dir > 0 ? c0 + k : c0 - 1 - k;
                    if (r0 >= 0 && r0 <= size && cc >= 0 && cc < size) hWall[r0][cc] = true;
                }
            } else {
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
                    if (cr + 1 < size && regions[cr + 1][cc] === -1 && !hWall[cr + 1][cc]) { regions[cr + 1][cc] = regionId; queue.push([cr + 1, cc]); }
                    if (cr - 1 >= 0 && regions[cr - 1][cc] === -1 && !hWall[cr][cc]) { regions[cr - 1][cc] = regionId; queue.push([cr - 1, cc]); }
                    if (cc + 1 < size && regions[cr][cc + 1] === -1 && !vWall[cr][cc + 1]) { regions[cr][cc + 1] = regionId; queue.push([cr, cc + 1]); }
                    if (cc - 1 >= 0 && regions[cr][cc - 1] === -1 && !vWall[cr][cc]) { regions[cr][cc - 1] = regionId; queue.push([cr, cc - 1]); }
                }
                regionId++;
            }
        }
    }

    // 4. 根据虚线墙重建笼子归属 (w > h 标上下墙，h > w 标左右墙)
    let cTop = Array.from({length: size}, () => Array(size).fill(false));
    let cBot = Array.from({length: size}, () => Array(size).fill(false));
    let cLeft = Array.from({length: size}, () => Array(size).fill(false));
    let cRight = Array.from({length: size}, () => Array(size).fill(false));

    dashes.forEach(({ w, h, cx, cy }) => {
        let c = Math.max(0, Math.min(size - 1, Math.floor((cx - originX) / stepX)));
        let r = Math.max(0, Math.min(size - 1, Math.floor((cy - originY) / stepY)));
        let lx = (cx - (originX + c * stepX)) / stepX;
        let ly = (cy - (originY + r * stepY)) / stepY;

        if (w > h && lx >= 0.25 && lx <= 0.75) {
            if (ly < 0.25) cTop[r][c] = true;
            else if (ly > 0.75) cBot[r][c] = true;
        } else if (h > w && ly >= 0.25 && ly <= 0.75) {
            if (lx < 0.25) cLeft[r][c] = true;
            else if (lx > 0.75) cRight[r][c] = true;
        }
    });

    let cageIds = Array.from({length: size}, () => Array(size).fill(-1));
    let cageCoordsList = [];
    for (let r = 0; r < size; r++) {
        for (let c = 0; c < size; c++) {
            if (cageIds[r][c] !== -1) continue;
            let cid = cageCoordsList.length;
            let queue = [[r, c]], coords = [];
            cageIds[r][c] = cid;
            while (queue.length > 0) {
                let [cr, cc] = queue.shift();
                coords.push([cr, cc]);
                if (cr + 1 < size && cageIds[cr + 1][cc] === -1 && !cBot[cr][cc] && !cTop[cr + 1][cc]) {
                    cageIds[cr + 1][cc] = cid; queue.push([cr + 1, cc]);
                }
                if (cr - 1 >= 0 && cageIds[cr - 1][cc] === -1 && !cTop[cr][cc] && !cBot[cr - 1][cc]) {
                    cageIds[cr - 1][cc] = cid; queue.push([cr - 1, cc]);
                }
                if (cc + 1 < size && cageIds[cr][cc + 1] === -1 && !cRight[cr][cc] && !cLeft[cr][cc + 1]) {
                    cageIds[cr][cc + 1] = cid; queue.push([cr, cc + 1]);
                }
                if (cc - 1 >= 0 && cageIds[cr][cc - 1] === -1 && !cLeft[cr][cc] && !cRight[cr][cc - 1]) {
                    cageIds[cr][cc - 1] = cid; queue.push([cr, cc - 1]);
                }
            }
            cageCoordsList.push(coords);
        }
    }

    // 5. 填入笼子目标和
    let cageSums = Array(cageCoordsList.length).fill(0);
    textEls.forEach(t => {
        let num = parseInt(t.textContent.trim(), 10);
        if (isNaN(num)) return;
        let x = parseFloat(t.getAttribute('x')), y = parseFloat(t.getAttribute('y'));
        let c = Math.max(0, Math.min(size - 1, Math.floor((x + stepX * 0.35 - originX) / stepX)));
        let r = Math.max(0, Math.min(size - 1, Math.floor((y + stepY * 0.25 - originY) / stepY)));
        let cid = cageIds[r][c];
        if (cid !== -1) cageSums[cid] = num;
    });

    let pyCages = cageCoordsList.map((coords, i) => `(${cageSums[i]}, [${coords.map(([r, c]) => `(${r}, ${c})`).join(', ')}])`);
    let pyCode = `size = ${size}\n` +
                 `has_x = ${has_x ? "True" : "False"}\n` +
                 `regions = ${JSON.stringify(regions)}\n` +
                 `cages = [\n    ${pyCages.join(',\n    ')}\n]`;

    copy(pyCode);
    console.log(`%c✔ 新版杀手数独提取成功！尺寸: ${size}x${size} | X对角线: ${has_x} | 共 ${cageCoordsList.length} 个笼子`, "color: green; font-weight: bold;");
})();