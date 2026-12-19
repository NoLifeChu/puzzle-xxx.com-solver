(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    let fillEl = document.querySelector('.pz-l-fill-given');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    if (!paperEl || !textEls.length) {
        console.error("未找到数和 SVG 图层！");
        return;
    }

    // 1. 从 fill-given 或 text-given 中提取精确网格步长 step
    let fillPath = fillEl ? Array.from(fillEl.querySelectorAll('path')).map(p => p.getAttribute('d') || '').join(' ') : '';
    let regRect = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;
    let rects = [];
    let m;

    while ((m = regRect.exec(fillPath)) !== null) {
        let x = parseFloat(m[1]), y = parseFloat(m[2]);
        let w = parseFloat(m[3]), h = parseFloat(m[4]);
        if (w > 15 && h > 15) rects.push({ cx: x + w / 2, cy: y + h / 2, w, h });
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

    // 2. 标记 fill-given 覆盖的所有格
    let hasFill = Array.from({length: height}, () => Array(width).fill(false));
    rects.forEach(({cx, cy}) => {
        let c = Math.floor((cx - originX) / step);
        let r = Math.floor((cy - originY) / step);
        if (r >= 0 && r < height && c >= 0 && c < width) hasFill[r][c] = true;
    });

    // 3. 解析所有线索数字，按斜对角线分入 v (左下) 或 h (右上)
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
            clueMap[r][c][1] = num; // 右上角 -> 水平向右和 h
        } else {
            clueMap[r][c][0] = num; // 左下角 -> 竖直向下和 v
        }
    });

    // 4. 自校准：利用已知线索格判断 fill-given 画的是黑格还是白格
    let fillIsBlack = sampleClueCoord ? hasFill[sampleClueCoord[0]][sampleClueCoord[1]] : true;

    let grid = [];
    for (let r = 0; r < height; r++) {
        let row = [];
        for (let c = 0; c < width; c++) {
            if (clueMap[r][c] !== null) {
                row.push(clueMap[r][c]);
            } else if ((fillIsBlack && hasFill[r][c]) || (!fillIsBlack && !hasFill[r][c])) {
                row.push(null); // 纯黑墙
            } else {
                row.push(0);    // 有效白格
            }
        }
        grid.push(row);
    }

    let pyCode = `height = ${height}\nwidth = ${width}\ngrid = ${JSON.stringify(grid).replace(/null/g, "None")}`;
    copy(pyCode);
    console.log(`%c✔ 新版数和提取成功！尺寸: 高 ${height} x 宽 ${width}`, "color: green; font-weight: bold;");
})();