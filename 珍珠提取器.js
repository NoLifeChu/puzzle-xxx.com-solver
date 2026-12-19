(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    if (!paperEl) {
        console.error("未找到新版珍珠 SVG 图层！");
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

    let whitePts = parseCircles('.pz-l-glyph-given .pz-s-pearl-white');
    let blackPts = parseCircles('.pz-l-glyph-given .pz-s-pearl-black');
    let allPts = whitePts.concat(blackPts);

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

    let step = calcStep(allPts.map(p => p.cx)) || calcStep(allPts.map(p => p.cy));
    let bbox = paperEl.getBBox();

    // 自动检测 paper 外框是否包含半格边距，精确对齐晶格交点原点 (dot0X, dot0Y)
    let sampleX = allPts[0].cx, sampleY = allPts[0].cy;
    let modX = ((sampleX - bbox.x) % step + step) % step;
    let hasHalfMargin = (modX > step * 0.25 && modX < step * 0.75);

    let size = hasHalfMargin ? Math.round(bbox.width / step) : (Math.round(bbox.width / step) + 1);
    let dot0X = hasHalfMargin
        ? bbox.x + (bbox.width - size * step) / 2 + step / 2
        : bbox.x + (bbox.width - (size - 1) * step) / 2;
    let dot0Y = hasHalfMargin
        ? bbox.y + (bbox.height - size * step) / 2 + step / 2
        : bbox.y + (bbox.height - (size - 1) * step) / 2;

    let white_pearls = whitePts.map(({cx, cy}) => [Math.round((cy - dot0Y) / step), Math.round((cx - dot0X) / step)]);
    let black_pearls = blackPts.map(({cx, cy}) => [Math.round((cy - dot0Y) / step), Math.round((cx - dot0X) / step)]);

    white_pearls.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    black_pearls.sort((a, b) => a[0] - b[0] || a[1] - b[1]);

    let pyCode = `size = ${size}\n` +
                 `white_pearls = [${white_pearls.map(p => `(${p[0]}, ${p[1]})`).join(', ')}]\n` +
                 `black_pearls = [${black_pearls.map(p => `(${p[0]}, ${p[1]})`).join(', ')}]`;

    copy(pyCode);
    console.log(`%c✔ 新版珍珠提取成功！尺寸: ${size}x${size} | 白:${white_pearls.length} 黑:${black_pearls.length}`, "color: green; font-weight: bold;");
})();