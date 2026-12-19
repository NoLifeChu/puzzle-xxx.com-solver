(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    if (!paperEl) {
        console.error("未找到棋盘图层！");
        return;
    }

    function getPathStrings(selector) {
        let res = [];
        document.querySelectorAll(selector).forEach(el => {
            if (el.tagName.toLowerCase() === 'path') res.push(el.getAttribute('d') || '');
            else el.querySelectorAll('path').forEach(p => res.push(p.getAttribute('d') || ''));
        });
        return res;
    }

    let offRects = [];
    let regRect = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;
    getPathStrings('.pz-l-fill-user .pz-s-sb-off').forEach(d => {
        let m;
        while ((m = regRect.exec(d)) !== null) {
            let w = parseFloat(m[3]), h = parseFloat(m[4]);
            if (w > 15 && h > 15) {
                offRects.push({ cx: parseFloat(m[1]) + w / 2, cy: parseFloat(m[2]) + h / 2, w });
            }
        }
    });

    function calcStep(coords) {
        let sorted = Array.from(new Set(coords.map(v => Math.round(v * 10) / 10))).sort((a, b) => a - b);
        let diffs = [];
        for (let i = 1; i < sorted.length; i++) {
            if (sorted[i] - sorted[i - 1] > 8) diffs.push(sorted[i] - sorted[i - 1]);
        }
        if (!diffs.length) return 0;
        let minD = Math.min(...diffs);
        for (let k = 1; k <= 20; k++) {
            let cand = minD / k;
            if (cand < 15) break;
            if (diffs.every(d => Math.abs(d - Math.round(d / cand) * cand) < 2)) return cand;
        }
        return minD;
    }

    let step = calcStep(offRects.map(r => r.cx)) || calcStep(offRects.map(r => r.cy)) || (offRects.length ? offRects[0].w + 1 : 54);
    let bbox = paperEl.getBBox();
    let size = Math.round(bbox.width / step);
    let originX = bbox.x + (bbox.width - size * step) / 2;
    let originY = bbox.y + (bbox.height - size * step) / 2;

    // 默认全是墙 (0)，被 off 覆盖的才是真正的可填空地 (-1)
    let grid = Array.from({length: size}, () => Array(size).fill(0));
    offRects.forEach(({cx, cy}) => {
        let c = Math.floor((cx - originX) / step), r = Math.floor((cy - originY) / step);
        if (r >= 0 && r < size && c >= 0 && c < size) {
            grid[r][c] = -1;
        }
    });

    // 收集真正的墙 (0) 的坐标
    let walls = [];
    for (let r = 0; r < size; r++) {
        for (let c = 0; c < size; c++) {
            if (grid[r][c] === 0) {
                walls.push([r, c]);
            }
        }
    }

    let pyWalls = `(${walls.map(([r, c]) => `(${r},${c})`).join(',')}${walls.length === 1 ? ',' : ''})`;

    let stars = 1;
    let infoEl = document.querySelector('.puzzleInfo');
    if (infoEl) {
        let starMatch = infoEl.innerText.match(/(\d+)\s*★|(\d+)\s*star/i);
        if (starMatch) stars = parseInt(starMatch[1] || starMatch[2], 10);
    }

    let pyCode = `size = ${size}\n` +
                 `stars = ${stars}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `walls = ${pyWalls}`;

    copy(pyCode);
    console.log(`%c✔ 无形的星之战提取成功！尺寸: ${size}x${size} | ${stars}★ | 真实障碍墙: ${walls.length} 个`, "color: green; font-weight: bold;");
})();