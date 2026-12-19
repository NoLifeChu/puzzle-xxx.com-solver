(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    if (!paperEl) {
        console.error("未找到新版阴阳 SVG 图层！");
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

    // 兼容 "M x y h w a r..." 小圆角点 与 "M x y a r..." 纯圆
    function parseDots(selector) {
        let res = [];
        getPathStrings(selector).forEach(d => {
            d.split(/(?=[Mm])/).forEach(sp => {
                let m1 = /^[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*a\s*([\d.-]+)/.exec(sp);
                if (m1) {
                    res.push({ cx: parseFloat(m1[1]) + parseFloat(m1[3]) / 2, cy: parseFloat(m1[2]) + parseFloat(m1[4]) });
                    return;
                }
                let m2 = /^[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*a\s*([\d.-]+)/.exec(sp);
                if (m2) {
                    res.push({ cx: parseFloat(m2[1]) + parseFloat(m2[3]), cy: parseFloat(m2[2]) });
                }
            });
        });
        return res;
    }

    let blackDots = parseDots('.pz-l-marks .pz-s-yy-dot-b');
    let whiteDots = parseDots('.pz-l-marks .pz-s-yy-dot-wg');
    let allDots = blackDots.concat(whiteDots);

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

    let step = calcStep(allDots.map(c => c.cx)) || calcStep(allDots.map(c => c.cy));
    let bbox = paperEl.getBBox();
    let width = Math.round(bbox.width / step);
    let height = Math.round(bbox.height / step);
    let originX = bbox.x + (bbox.width - width * step) / 2;
    let originY = bbox.y + (bbox.height - height * step) / 2;

    let grid = Array.from({length: height}, () => Array(width).fill(-1));
    blackDots.forEach(({cx, cy}) => {
        let c = Math.floor((cx - originX) / step), r = Math.floor((cy - originY) / step);
        if (r >= 0 && r < height && c >= 0 && c < width) grid[r][c] = 1;
    });
    whiteDots.forEach(({cx, cy}) => {
        let c = Math.floor((cx - originX) / step), r = Math.floor((cy - originY) / step);
        if (r >= 0 && r < height && c >= 0 && c < width) grid[r][c] = 0;
    });

    let pyCode = `size = ${width}\ngrid = ${JSON.stringify(grid)}`;
    copy(pyCode);
    console.log(`%c✔ 新版阴阳提取成功！尺寸: ${width}x${height} | 黑:${blackDots.length} 白:${whiteDots.length}`, "color: green; font-weight: bold;");
})();