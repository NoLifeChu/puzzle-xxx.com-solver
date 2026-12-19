(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    if (!paperEl) {
        console.error("未找到新版黑白/黑白+ SVG 图层！");
        return;
    }

    // 1. 通用路径读取器：同时兼容 <path class="..."> 与 <g class="..."><path>...</g>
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

    // 2. 通用圆圈中心解析器
    function parseCircles(selector) {
        let res = [];
        getPathStrings(selector).forEach(d => {
            let reg = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*a\s*([\d.-]+)/g;
            let m;
            while ((m = reg.exec(d)) !== null) {
                res.push({ cx: parseFloat(m[1]) + parseFloat(m[3]), cy: parseFloat(m[2]) });
            }
        });
        return res;
    }

    // 同时兼容 黑白+(bp) 与 普通黑白(b) 的初始固定点，兜底读取用户标记层
    let blackCircles = parseCircles('.pz-s-bp-dot-on, .pz-s-b-dot-b');
    let whiteCircles = parseCircles('.pz-s-bp-dot, .pz-s-b-dot-w');
    if (!blackCircles.length && !whiteCircles.length) {
        blackCircles = parseCircles('.pz-s-bp-on, .pz-s-b-black');
        whiteCircles = parseCircles('.pz-s-bp-hole, .pz-s-b-in');
    }

    let allCircles = blackCircles.concat(whiteCircles);
    function calcStep(coords) {
        let sorted = Array.from(new Set(coords.map(v => Math.round(v * 10) / 10))).sort((a, b) => a - b);
        let diffs = [];
        for (let i = 1; i < sorted.length; i++) {
            if (sorted[i] - sorted[i - 1] > 8) diffs.push(sorted[i] - sorted[i - 1]);
        }
        if (!diffs.length) return 0;
        let minD = Math.min(...diffs);
        for (let k = 1; k <= 30; k++) {
            let cand = minD / k;
            if (cand < 15) break;
            if (diffs.every(d => Math.abs(d - Math.round(d / cand) * cand) < 2)) return cand;
        }
        return minD;
    }

    let step = calcStep(allCircles.map(c => c.cx)) || calcStep(allCircles.map(c => c.cy));
    let bbox = paperEl.getBBox();
    let width = Math.round(bbox.width / step);
    let height = Math.round(bbox.height / step);
    let originX = bbox.x + (bbox.width - width * step) / 2;
    let originY = bbox.y + (bbox.height - height * step) / 2;

    // 3. 构建 grid (-1: 空, 0: 白, 1: 黑)
    let grid = Array.from({length: height}, () => Array(width).fill(-1));
    blackCircles.forEach(({cx, cy}) => {
        let c = Math.floor((cx - originX) / step), r = Math.floor((cy - originY) / step);
        if (r >= 0 && r < height && c >= 0 && c < width) grid[r][c] = 1;
    });
    whiteCircles.forEach(({cx, cy}) => {
        let c = Math.floor((cx - originX) / step), r = Math.floor((cy - originY) / step);
        if (r >= 0 && r < height && c >= 0 && c < width) grid[r][c] = 0;
    });

    // 4. 解析黑白+ 符号 (= 和 ×)
    let xPoints = [];
    getPathStrings('.pz-l-text-given .pz-s-bp-clue').forEach(d => {
        d.split(/(?=[Mm])/).forEach(sp => {
            if (sp.includes('q')) {
                let m = /^[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)/.exec(sp);
                if (m) xPoints.push({ x: parseFloat(m[1]), y: parseFloat(m[2]) });
            }
        });
    });

    let same_pairs = [];
    let diff_pairs = [];
    getPathStrings('.pz-l-text-given .pz-s-bp-clue-box').forEach(d => {
        let regBox = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)/g;
        let m;
        while ((m = regBox.exec(d)) !== null) {
            let bx = parseFloat(m[1]), by = parseFloat(m[2]), bw = parseFloat(m[3]);
            let cx = bx + bw / 2 + 1.5;
            let cy = by + bw / 2 + 3.5;

            let fx = (cx - originX) / step;
            let fy = (cy - originY) / step;
            let isDiff = xPoints.some(pt => pt.x >= bx - 5 && pt.x <= bx + bw + 10 && pt.y >= by - 5 && pt.y <= by + bw + 15);

            let pair = null;
            if (Math.abs(fx - Math.round(fx)) < Math.abs(fy - Math.round(fy))) {
                let c = Math.round(fx), r = Math.floor(fy);
                if (r >= 0 && r < height && c >= 1 && c < width) pair = `((${r},${c - 1}),(${r},${c}))`;
            } else {
                let r = Math.round(fy), c = Math.floor(fx);
                if (r >= 1 && r < height && c >= 0 && c < width) pair = `((${r - 1},${c}),(${r},${c}))`;
            }

            if (pair) {
                if (isDiff) diff_pairs.push(pair);
                else same_pairs.push(pair);
            }
        }
    });

    let pyCode = `width = ${width}\nheight = ${height}\ngrid = ${JSON.stringify(grid)}`;
    if (same_pairs.length || diff_pairs.length) {
        pyCode += `\nsame_pairs = (${same_pairs.join(',')}${same_pairs.length === 1 ? ',' : ''})` +
                  `\ndiff_pairs = (${diff_pairs.join(',')}${diff_pairs.length === 1 ? ',' : ''})`;
    }

    copy(pyCode);
    console.log(`%c✔ 提取成功！尺寸: ${width}x${height} | 黑:${blackCircles.length} 白:${whiteCircles.length} | =:${same_pairs.length} ×:${diff_pairs.length}`, "color: green; font-weight: bold;");
})();