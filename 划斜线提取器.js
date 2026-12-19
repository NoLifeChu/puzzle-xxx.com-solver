(function() {
    let paperEl = document.querySelector('.pz-l-paper');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    if (!paperEl || !textEls.length) {
        console.error("未找到新版划斜线 SVG 图层！");
        return;
    }

    let items = textEls.map(t => ({
        x: parseFloat(t.getAttribute('x')),
        y: parseFloat(t.getAttribute('y')),
        num: parseInt(t.textContent.trim(), 10)
    })).filter(it => !isNaN(it.x) && !isNaN(it.y) && !isNaN(it.num));

    function calcStep(coords) {
        let sorted = Array.from(new Set(coords.map(v => Math.round(v * 10) / 10))).sort((a, b) => a - b);
        let diffs = [];
        for (let i = 1; i < sorted.length; i++) {
            if (sorted[i] - sorted[i - 1] > 5) diffs.push(sorted[i] - sorted[i - 1]);
        }
        if (!diffs.length) return 0;
        let minD = Math.min(...diffs);
        for (let k = 1; k <= 20; k++) {
            let cand = minD / k;
            if (cand < 8) break;
            if (diffs.every(d => Math.abs(d - Math.round(d / cand) * cand) < 2)) return cand;
        }
        return minD;
    }

    let step = calcStep(items.map(it => it.x)) || calcStep(items.map(it => it.y));
    let bbox = paperEl.getBBox();
    let size = Math.round(bbox.width / step);
    let originX = bbox.x + (bbox.width - size * step) / 2;
    let originY = bbox.y + (bbox.height - size * step) / 2;

    let cluePairs = items.map(({x, y, num}) => [
        Math.round((y - originY) / step),
        Math.round((x - originX) / step),
        num
    ]);
    cluePairs.sort((a, b) => a[0] - b[0] || a[1] - b[1]);

    let pyClues = cluePairs.map(([r, c, n]) => `(${r}, ${c}): ${n}`).join(', ');
    let pyCode = `size = ${size}\nclues = {${pyClues}}`;

    copy(pyCode);
    console.log(`%c✔ 新版划斜线提取成功！尺寸: ${size}x${size} | 共 ${cluePairs.length} 个顶点线索`, "color: green; font-weight: bold;");
})();