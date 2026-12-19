(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    if (!paperEl || !textEls.length) {
        console.error("未找到新版信号旗 SVG 图层！");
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

    let whitePts = parseCircles('.pz-l-glyph-given .pz-s-circle-w');
    let blackPts = parseCircles('.pz-l-glyph-given .pz-s-circle-b');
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

    let sampleX = allPts[0].cx;
    let modX = ((sampleX - bbox.x) % step + step) % step;
    let hasHalfMargin = (modX > step * 0.25 && modX < step * 0.75);

    let size = hasHalfMargin ? Math.round(bbox.width / step) : (Math.round(bbox.width / step) + 1);
    let dot0X = hasHalfMargin
        ? bbox.x + (bbox.width - size * step) / 2 + step / 2
        : bbox.x + (bbox.width - (size - 1) * step) / 2;
    let dot0Y = hasHalfMargin
        ? bbox.y + (bbox.height - size * step) / 2 + step / 2
        : bbox.y + (bbox.height - (size - 1) * step) / 2;

    // 1. 建立 (r, c) -> 数字 映射表
    let numMap = {};
    textEls.forEach(t => {
        let num = parseInt(t.textContent.trim(), 10);
        if (isNaN(num)) return;
        let r = Math.round((parseFloat(t.getAttribute('y')) - dot0Y) / step);
        let c = Math.round((parseFloat(t.getAttribute('x')) - dot0X) / step);
        numMap[`${r},${c}`] = num;
    });

    // 2. 组装 (r, c, num)
    let white_circles = whitePts.map(({cx, cy}) => {
        let r = Math.round((cy - dot0Y) / step), c = Math.round((cx - dot0X) / step);
        return [r, c, numMap[`${r},${c}`] || 0];
    });
    let black_circles = blackPts.map(({cx, cy}) => {
        let r = Math.round((cy - dot0Y) / step), c = Math.round((cx - dot0X) / step);
        return [r, c, numMap[`${r},${c}`] || 0];
    });

    white_circles.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    black_circles.sort((a, b) => a[0] - b[0] || a[1] - b[1]);

    let pyCode = `size = ${size}\n` +
                 `white_circles = [${white_circles.map(p => `(${p[0]}, ${p[1]}, ${p[2]})`).join(', ')}]\n` +
                 `black_circles = [${black_circles.map(p => `(${p[0]}, ${p[1]}, ${p[2]})`).join(', ')}]`;

    copy(pyCode);
    console.log(`%c✔ 新版信号旗提取成功！尺寸: ${size}x${size} | 白圈:${white_circles.length} 黑圈:${black_circles.length}`, "color: green; font-weight: bold;");
})();